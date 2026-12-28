nextflow.enable.dsl=2

params.data = '/mnt/d/Research/STdeconv_benchmark/data'
params.code = '/mnt/d/Research/st-deconvolution-research/CARR-lite-V2/frontend_v3'
params.dest = '/home/hisery/carr_matched_v1/results'

process MATCHED {
    tag "$fov / $mode"

    container 'carr/tangram-gpu:v1'
    containerOptions '--gpus all'
    cpus 4
    maxForks 1
    stageInMode 'copy'

    publishDir "${params.dest}/${fov}/${mode}", mode: 'copy'

    input:
    tuple val(fov), val(mode), val(nspots), val(ntypes), val(arms),
          path(ref), path(labels), path(expr)
    path code

    output:
    path 'calibrated'
    path 'mapped'
    path 'prepared'

    script:
    """
    export OMP_NUM_THREADS=4
    export OPENBLAS_NUM_THREADS=1
    export MKL_NUM_THREADS=1
    export PYTHONDONTWRITEBYTECODE=1
    export PYTHONPATH=${code}

    python - <<'PY'
from carrfe.common import read_labels

labels = read_labels("${labels}")
types = sorted(labels.unique()) if ${ntypes} == 15 else ["L"+str(i) for i in range(1,27)]
assert set(types) == set(labels.unique())

assert len(types) == ${ntypes}
assert labels.value_counts().min() >= 5

with open("targets.txt","w") as f:
    f.write(",".join(types))

print("Targets:", types)
PY

    python ${code}/bin/step1_prepare.py \
        --ref-counts ${ref} \
        --ref-labels ${labels} \
        --expression ${expr} \
        --targets "\$(cat targets.txt)" \
        --seed 20261227 \
        --folds 1 \
        --n-train-spots 2000 \
        --out-dir prepared

    python ${code}/bin/step2_map.py \
        --prepared prepared \
        --arms ${code}/configs/arms_confirm.json \
        --only ${arms} \
        --epochs 500 \
        --device cuda \
        --out-dir mapped

    python ${code}/bin/step3_calibrate.py \
        --prepared prepared \
        --mapped mapped \
        --out-dir calibrated

    python - <<'PY'
import json
from pathlib import Path
import numpy as np
import pandas as pd

audit = json.loads(
    Path("prepared/prepare_audit.json").read_text()
)

assert audit["n_train_spots_per_fold"] == 2000
assert not audit["ground_truth_read"]
assert len(audit["folds"]) == 1
assert all(
    x["generator_mapping_overlap"] == 0
    for x in audit["folds"]
)

cal = json.loads(
    Path("calibrated/calibration_audit.json").read_text()
)

assert not cal["ground_truth_read"]

for arm in "${arms}".split(","):
    for variant in ["Base","AbundanceOnly","CARR"]:
        p = Path("calibrated")/arm/(variant+".csv")
        x = pd.read_csv(p,index_col=0)
        assert x.shape == (${nspots},${ntypes}), (p,x.shape)
        assert np.isfinite(x.values).all()
        assert (x.values >= -1e-10).all()
        assert np.allclose(x.sum(axis=1),1,atol=1e-6)

print("PREDICTION AUDIT PASSED")
PY
    """
}


workflow {
    jobs = []
    for (i in 0..4) {
        for (m in ['seqfish','merfish']) {
            f = "FOV${i}".toString()
            isSeq = m == 'seqfish'
            subdir = isSeq ? 'groundtruth/seqfishplus_cortex_real_spatial_noleak' : 'external/MERFISH_Moffitt_2018/carr_sections_v1'
            n = isSeq ? [15,13,15,14,13][i] : 350
            t = isSeq ? 26 : 15
            d = "${params.data}/${subdir}/held_out_FOV${i}"
            jobs.add(tuple(f,m,n,t,'A,PC',
                file("${d}/sc_reference_counts.csv",checkIfExists:true),
                file("${d}/sc_reference_labels.csv",checkIfExists:true),
                file("${d}/pseudo_spot_expression.csv",checkIfExists:true)))
        }
    }
    code = Channel.value(file(params.code,checkIfExists:true))
    MATCHED(Channel.fromList(jobs),code)
}
