nextflow.enable.dsl=2

process runPilot {
    tag "${fov}_${method}"
    container 'csangara/sp_nnls:latest'
    cpus 4
    maxForks 1
    publishDir params.out, mode: 'copy', overwrite: false

    input:
    tuple val(fov), val(method), path(method_r), path(sc), path(sp)

    output:
    path "${fov}_${method}.tsv"

    script:
    """
    export OMP_NUM_THREADS=1
    export OPENBLAS_NUM_THREADS=1
    export MKL_NUM_THREADS=1
    export BLIS_NUM_THREADS=1

    Rscript "$method_r" \
      --sc_input "$sc" \
      --sp_input "$sp" \
      --annot celltype \
      --output "${fov}_${method}.tsv"
    """
}

workflow {
    sc = file("${params.root}/standards/reference/gold_standard_1.rds")

    jobs = Channel.fromList((1..6).toList()).flatMap { i ->
        sp = file("${params.root}/standards/gold_standard_1/Eng2019_cortex_svz_fov${i}.rds")
        [
            tuple("fov${i}", "NNLS", file("${params.root}/subworkflows/deconvolution/nnls/script_nf.R"), sc, sp),
            tuple("fov${i}", "A5_A", file("${params.root}/candidate_experiments/efficiency_pilot_v1/run_A5_A.R"), sc, sp)
        ]
    }

    runPilot(jobs)
}