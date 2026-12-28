nextflow.enable.dsl=2
params.panel = 'core'
process BASELINE {
    tag "$method"
    maxForks 1
    cache false
    errorStrategy 'finish'
    input:
    val method
    output:
    path 'task.ok'
    script:
    """
    /mnt/d/ProgramData/miniconda3/python.exe -B -u D:/Research/CTWRF_revalidation_v1/kit/runner.py one $method
    echo '$method' > task.ok
    """
}
workflow {
    core = ['Tangram','CARD','SPOTlight','CellDART','RCTD','cell2location']
    panel = params.panel == 'all' ? core + ['SpaDAMA','SpaJoint'] : core
    BASELINE(channel.fromList(panel))
}
