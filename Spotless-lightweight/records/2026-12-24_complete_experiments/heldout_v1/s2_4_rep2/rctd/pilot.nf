nextflow.enable.dsl=2

process runRCTD {
    container 'csangara/sp_rctd:latest'
    cpus 4
    maxForks 1
    publishDir params.out, mode: 'copy', overwrite: false

    input:
    tuple path(method_r), path(sc), path(sp)

    output:
    path "RCTD.tsv"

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
      --num_cores ${task.cpus} \
      --doublet_mode full \
      --output RCTD.tsv
    """
}

workflow {
    runRCTD(Channel.of(tuple(
        file("${params.root}/subworkflows/deconvolution/rctd/script_nf.R"),
        file("${params.root}/standards/reference/silver_standard_2_cerebellum_cell.rds"),
        file("${params.root}/standards/silver_standard_2-4/cerebellum_cell_artificial_diverse_overlap_rep2.rds")
    )))
}

