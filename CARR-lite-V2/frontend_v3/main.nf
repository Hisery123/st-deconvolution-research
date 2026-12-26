#!/usr/bin/env nextflow
nextflow.enable.dsl = 2

// CARR V3: prepare -> map (GPU) -> calibrate -> evaluate -> summarise.
// Ground truth is staged into EVALUATE only.  The grid is configs/grid.json.

import groovy.json.JsonSlurper

params.stage     = 'smoke'
params.data_root = '/mnt/d/Research/STdeconv_benchmark/data/groundtruth/rarecell_52scenario_suite'
params.outdir    = 'results'
params.device    = 'cuda'

process PREPARE {
    tag "${job.name}"
    maxForks 2
    cpus 2

    input:
    tuple val(job), path(ref_counts), path(ref_labels), path(expression)
    path code

    output:
    tuple val(job), path('prepared')

    script:
    """
    export OMP_NUM_THREADS=${task.cpus} PYTHONDONTWRITEBYTECODE=1
    python ${code}/bin/step1_prepare.py \
        --ref-counts ${ref_counts} --ref-labels ${ref_labels} --expression ${expression} \
        --targets ${job.targets} --seed ${job.seed} --folds ${job.folds} --out-dir prepared
    """
}

process MAP {
    tag "${job.name}"
    label 'gpu'
    maxForks 1
    cpus 2

    input:
    tuple val(job), path(prepared)
    path code

    output:
    tuple val(job), path('mapped')

    script:
    def only = job.only ? "--only ${job.only}" : ''
    """
    export OMP_NUM_THREADS=${task.cpus} PYTHONDONTWRITEBYTECODE=1
    python ${code}/bin/step2_map.py --prepared ${prepared} \
        --arms ${code}/configs/${job.arms} ${only} \
        --epochs ${job.epochs} --device ${params.device} --out-dir mapped
    """
}

process CALIBRATE {
    tag "${job.name}"
    maxForks 2
    cpus 4
    publishDir "${params.outdir}/predictions", mode: 'copy', saveAs: { "${job.name}" }

    input:
    tuple val(job), path(prepared), path(mapped)
    path code

    output:
    tuple val(job), path('calibrated')

    script:
    """
    export OMP_NUM_THREADS=${task.cpus} PYTHONDONTWRITEBYTECODE=1
    python ${code}/bin/step3_calibrate.py --prepared ${prepared} --mapped ${mapped} --out-dir calibrated
    cp ${prepared}/prepare_audit.json ${mapped}/map_summary.json calibrated/
    """
}

process EVALUATE {
    tag "${job.name}"
    maxForks 2
    cpus 1
    publishDir "${params.outdir}", mode: 'copy'

    input:
    tuple val(job), path(calibrated), path(truth), path(audit)
    path code

    output:
    path 'evaluations/*'

    script:
    def training = job.training ? "--training ${job.training}" : ''
    """
    export PYTHONDONTWRITEBYTECODE=1
    python ${code}/bin/step4_evaluate.py --predictions ${calibrated} \
        --truth ${truth} --audit ${audit} --scenario ${job.scenario} \
        --depth ${job.depth} --seed ${job.seed} ${training} --run-id ${job.run} --out-dir evaluations
    """
}

process SUMMARIZE {
    cpus 2
    publishDir "${params.outdir}", mode: 'copy'

    input:
    path 'evaluations/*'
    val summary
    path code

    output:
    path 'summary/*'

    script:
    if (summary == 'screening')
        """
        set -o pipefail
        export PYTHONDONTWRITEBYTECODE=1
        python ${code}/bin/step5_summarize.py --evaluations evaluations --out-dir summary | tee summary.txt
        mv summary.txt summary/
        """
    else
        """
        set -o pipefail
        export PYTHONDONTWRITEBYTECODE=1
        python ${code}/bin/step6_contrasts.py --evaluations evaluations \
            --contrasts ${code}/configs/contrasts.json --out-dir summary | tee summary.txt
        mv summary.txt summary/
        """
}

workflow {
    def grid  = new JsonSlurper().parse(new File("${projectDir}/configs/grid.json"))
    def stage = grid.stages[params.stage]
    if (stage == null) {
        error "Unknown stage: ${params.stage}"
    }
    def jobs = []
    stage.scenarios.each { scenario ->
        stage.depths.each { depth ->
            stage.runs.each { run ->
                (run.seeds ?: stage.seeds).each { seed ->
                    jobs << [
                        name: "${scenario}_d${depth}_s${seed}_${run.id}".toString(),
                        scenario: scenario, targets: grid.scenarios[scenario], depth: depth,
                        seed: seed, run: run.id, training: run.training, folds: run.folds,
                        arms: run.arms, only: run.only, epochs: stage.epochs
                    ]
                }
            }
        }
    }
    log.info "stage=${params.stage}  jobs=${jobs.size()}  output=${params.outdir}"

    code = Channel.value(file("${projectDir}", checkIfExists: true))
    inputs = Channel.fromList(jobs).map { job ->
        def base = "${params.data_root}/${job.scenario}"
        tuple(job,
              file("${base}/sc_reference_counts.csv", checkIfExists: true),
              file("${base}/sc_reference_labels.csv", checkIfExists: true),
              file("${base}/pseudo_spot_expression_depth_${job.depth}.csv", checkIfExists: true))
    }
    PREPARE(inputs, code)
    MAP(PREPARE.out, code)
    ready = PREPARE.out.map { job, prepared -> tuple(job.name, job, prepared) }
        .join(MAP.out.map { job, mapped -> tuple(job.name, mapped) })
        .map { name, job, prepared, mapped -> tuple(job, prepared, mapped) }
    CALIBRATE(ready, code)
    scored = CALIBRATE.out.map { job, calibrated ->
        def base = "${params.data_root}/${job.scenario}"
        tuple(job, calibrated,
              file("${base}/pseudo_spot_ground_truth.csv", checkIfExists: true),
              file("${base}/build_config_and_audit.json", checkIfExists: true))
    }
    EVALUATE(scored, code)
    SUMMARIZE(EVALUATE.out.flatten().collect(), stage.summary, code)
}
