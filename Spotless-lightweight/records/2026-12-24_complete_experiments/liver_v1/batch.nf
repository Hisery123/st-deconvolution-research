nextflow.enable.dsl=2

process runMethods {
    tag "${fov}_${method}"
    container "${image}"
    cpus 4
    maxForks 1
    publishDir params.out, mode: 'copy', overwrite: false

    input:
    tuple val(fov), val(method), val(image), path(method_r), path(sc), path(sp)

    output:
    path "${fov}_${method}.tsv"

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
      --annot annot_cd45 \
      --output "${fov}_${method}.tsv" \
      $extra
    """
}

workflow {
    sc = file("${params.root}/data/rds/liver_mouseStSt_nuclei_9celltypes_annot_cd45.rds", checkIfExists: true)

    jobs = Channel.fromList((2..4).toList()).flatMap { i ->
        sp = file("${params.root}/data/rds/liver_mouseVisium_JB0${i}.rds")
        [
            tuple("JB0${i}", "NNLS", "csangara/sp_nnls:latest", file("${params.root}/subworkflows/deconvolution/nnls/script_nf.R"), sc, sp),
            tuple("JB0${i}", "A5_A", "csangara/sp_nnls:latest", file("${params.root}/candidate_experiments/efficiency_pilot_v1/run_A5_A.R"), sc, sp),
            tuple("JB0${i}", "RCTD", "csangara/sp_rctd:latest", file("${params.root}/subworkflows/deconvolution/rctd/script_nf.R"), sc, sp),
            tuple("JB0${i}", "SpatialDWLS", "csangara/sp_spatialdwls:latest", file("${params.root}/subworkflows/deconvolution/spatialdwls/script_nf.R"), sc, sp)
        ]
    }

    runMethods(jobs)
}