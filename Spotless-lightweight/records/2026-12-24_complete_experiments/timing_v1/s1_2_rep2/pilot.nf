nextflow.enable.dsl=2

process runTiming {
    tag "${method}_rep${rep}"
    container "${image}"
    cpus 4
    maxForks 1
    cache false

    publishDir params.out, mode: 'copy', overwrite: false

    input:
    tuple val(method), val(rep), val(image), path(method_r), path(sc), path(sp)

    output:
    path "${method}_rep${rep}.tsv"

    script:
    extra = method == "RCTD" ? "--num_cores ${task.cpus}" : (method == "SpatialDWLS" ? "--rootdir ${params.root}" : "")

    """
    export OMP_NUM_THREADS=1
    export OPENBLAS_NUM_THREADS=1
    export MKL_NUM_THREADS=1
    export BLIS_NUM_THREADS=1

    Rscript "$method_r" \
      --sc_input "$sc" \
      --sp_input "$sp" \
      --annot celltype \
      --output "${method}_rep${rep}.tsv" \
      $extra
    """
}

workflow {
    sc = file("${params.root}/standards/reference/silver_standard_1_brain_cortex.rds", checkIfExists: true)
    sp = file("${params.root}/standards/silver_standard_1-2/brain_cortex_artificial_diverse_distinct_rep2.rds", checkIfExists: true)

    jobs = Channel.fromList((1..3).toList()).flatMap { rep ->
        [
            tuple("NNLS", rep, "csangara/sp_nnls:latest", file("${params.root}/subworkflows/deconvolution/nnls/script_nf.R"), sc, sp),
            tuple("A5_A", rep, "csangara/sp_nnls:latest", file("${params.root}/candidate_experiments/efficiency_pilot_v1/run_A5_A.R"), sc, sp),
            tuple("RCTD", rep, "csangara/sp_rctd:latest", file("${params.root}/subworkflows/deconvolution/rctd/script_nf.R"), sc, sp),
            tuple("SpatialDWLS", rep, "csangara/sp_spatialdwls:latest", file("${params.root}/subworkflows/deconvolution/spatialdwls/script_nf.R"), sc, sp)
        ]
    }

    runTiming(jobs)
}
