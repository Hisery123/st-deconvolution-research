nextflow.enable.dsl=2

params.data = '/mnt/d/Research/STdeconv_benchmark/data'
params.code = '/mnt/d/Research/st-deconvolution-research/CARR-lite-V2/frontend_v3'
params.dest = '/home/hisery/carr_sensitivity_v1/results'

process KF {
    tag "$fov / $mode / K$k"

    container 'carr/tangram-gpu:v1'
    containerOptions '--gpus all'
    cpus 4
    maxForks 1
    stageInMode 'copy'

    publishDir "${params.dest}/${fov}/${mode}/K${k}", mode: 'copy'

    input:
    tuple val(fov), val(mode), val(nspots), val(ntypes), val(k), val(ntrain),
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
        --folds ${k} \
        --n-train-spots ${ntrain} \
        --out-dir prepared

    python ${code}/bin/step2_map.py \
        --prepared prepared \
        --arms ${code}/configs/arms_confirm.json \
        --only PC \
        --epochs 500 \
        --device cuda \
        --out-dir mapped

    python ${code}/bin/step3_calibrate.py --prepared prepared --mapped mapped --out-dir calibrated
    python - <<'PY'
import pandas as pd, numpy as np
from pathlib import Path
assert sum(len(pd.read_csv(p)) for p in Path("prepared").glob("fold_*/train_truth.csv")) == 2000
x = pd.read_csv("calibrated/PC/CARR.csv",index_col=0)
assert x.shape == (${nspots},${ntypes})
assert np.isfinite(x.values).all() and x.values.min() >= -1e-10
assert np.allclose(x.sum(axis=1),1)
PY
    """
}

process GATES {
    tag "$fov / $mode / K5"
    cpus 4
    maxForks 1
    container 'carr/tangram-gpu:v1'
    stageInMode 'copy'
    publishDir "${params.dest}/${fov}/${mode}/K5", mode: 'copy'

    input:
    tuple val(fov),val(mode),path(prepared),path(mapped),path(baseline)
    path code

    output:
    path 'gates'

    script:
    """
    export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
    export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=${code}
    python - <<'PY'
from pathlib import Path
import numpy as np
import pandas as pd
from carrfe import backend, common
assert common.sha256(backend.VENDOR) == backend.VENDOR_SHA256
prepared, mapped = Path("prepared"), Path("mapped")
arm = "PC"
folds = []
for folder in sorted(prepared.glob("fold_*")):
    z = np.load(folder / "prepared.npz", allow_pickle=False)
    types = list(z["types"])
    folds.append({
        "name": folder.name, "counts": {k: z[k + "_counts"] for k in ("train", "test")},
        "truth": common.read_matrix(folder / "train_truth.csv").loc[:, types],
        "profiles": pd.DataFrame(
            common.type_profiles(z["mapper_counts"], z["mapper_labels"], types),
            index=types, columns=z["genes"])})
    targets, seed = list(z["targets"]), int(z["seed"])
if not folds:
    raise ValueError("No fold_* directory in {}".format(prepared))

assert len(folds)==5 and seed==20261227
assert all(len(f["truth"]) == 400 for f in folds)
training, tests = [], []
for fold in folds:
    base = {}
    for role in ("train", "test"):
        base[role] = common.read_matrix(
            mapped / fold["name"] / arm / "base_{}.csv".format(role)).loc[:, types]
    if list(base["train"].index) != list(fold["truth"].index):
        raise ValueError("Training spots are out of order")
    feature = {}
    for role in ("train", "test"):
        feature[role], definitions = backend.build_features(
            base[role].to_numpy(), fold["counts"][role], fold["profiles"], targets)
    training.append(backend.training_table(feature["train"], fold["truth"]))
    tests.append((base["test"], feature["test"], definitions))
models = backend.fit(pd.concat(training, ignore_index=True), seed)
out=Path("gates")
out.mkdir()
old=common.read_matrix(Path("${baseline}"))
for g in (0,25,50,75,100):
    preds=[]
    for base, feature, definitions in tests:
        assert base.index.equals(old.index) and base.columns.equals(old.columns)
        table=backend.predict(feature,models,gate=g/100)
        preds.append(backend.transfer(base.to_numpy(),definitions,types,table,"Gate"))
    x=np.mean(preds,axis=0)
    assert np.isfinite(x).all() and x.min() >= -1e-10 and np.allclose(x.sum(axis=1),1)
    if g==50:
        np.testing.assert_allclose(x,old.to_numpy(),rtol=1e-6,atol=1e-8)
    pd.DataFrame(x,index=old.index,columns=old.columns).to_csv(out/("gate_%03d.csv"%g))
PY
    """
}

workflow {
    jobs = []
    cachedInputs = []
    for (i in 0..4) {
        for (m in ['seqfish','merfish']) {
            f = "FOV${i}".toString()
            isSeq = m == 'seqfish'
            subdir = isSeq ? 'groundtruth/seqfishplus_cortex_real_spatial_noleak' : 'external/MERFISH_Moffitt_2018/carr_sections_v1'
            n = isSeq ? [15,13,15,14,13][i] : 350
            t = isSeq ? 26 : 15
            d = "${params.data}/${subdir}/held_out_FOV${i}"
            for (k in [2,4]) {
                jobs.add(tuple(f,m,n,t,k,k==2 ? 1000 : 500,
                file("${d}/sc_reference_counts.csv",checkIfExists:true),
                file("${d}/sc_reference_labels.csv",checkIfExists:true),
                file("${d}/pseudo_spot_expression.csv",checkIfExists:true)))
            }
            seq = "/mnt/d/Research/carr_v3_runs/seqfish_v1/${f}/cf5"
            mer = "/home/hisery/carr_merfish_v1/results/${f}/cf5"
            prep = isSeq ? seq : mer
            maps = isSeq ? "/home/hisery/carr_seqfish_mapped/${f}/cf5" : mer
            cal = isSeq ? "/home/hisery/carr_seqfish_calibrated/${f}/cf5" : mer
            cachedInputs.add(tuple(f,m,
                file("${prep}/prepared",checkIfExists:true),
                file("${maps}/mapped",checkIfExists:true),
                file("${cal}/calibrated/PC/CARR.csv",checkIfExists:true)))
        }
    }
    code = Channel.value(file(params.code,checkIfExists:true))
    KF(Channel.fromList(jobs),code)
    GATES(Channel.fromList(cachedInputs),code)
}
