nextflow.enable.dsl=2

process runPilot {
    tag "$method"
    container 'csangara/sp_nnls:latest'
    cpus 4
    maxForks 1
    publishDir params.out, mode: 'copy', overwrite: false

    input:
    tuple val(method), path(method_r), path(sc), path(sp)

    output:
    path "${method}.tsv"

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
      --output "${method}.tsv"
    """
}

workflow {
    sc = file("${params.root}/standards/reference/silver_standard_3_cerebellum_nucleus.rds")
    sp = file("${params.root}/standards/silver_standard_3-7/cerebellum_nucleus_artificial_dominant_rare_celltype_diverse_rep2.rds")

    jobs = Channel.of(
        tuple("A0_T", file("${params.root}/candidate_experiments/ablation_v1/run_A0_T.R"), sc, sp),
        tuple("A4_simple", file("${params.root}/candidate_experiments/A4_simple/run_A4_simple.R"), sc, sp)
    )

    runPilot(jobs)
}


