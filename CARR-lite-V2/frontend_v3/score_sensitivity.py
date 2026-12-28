"""Score PC sensitivity predictions after all 30 tasks finish. Inputs are read-only."""
from pathlib import Path
import numpy as np
import pandas as pd
from carrfe import backend

c = backend.ORIGINAL
measure = ["matrix_RMSE", "mean_spot_JSD", "singleton_RMSE",
           "singleton_vs_zero_AUPRC", "singleton_vs_zero_AUROC", "zero_prediction_mean"]
rows = []
out = Path("/out")
for name, source in [("seqfish", "/seq"), ("merfish", "/mer")]:
    old = pd.read_csv(Path("/runs") / (name + "_v1") / (name + "_all_metrics.csv"))
    for i in range(5):
        d = Path(source) / f"held_out_FOV{i}"
        root = Path("/pred") / f"FOV{i}" / name
        truth = c.read_indexed(d / "pseudo_spot_ground_truth.csv").astype(float)
        def aligned(file):
            x = c.read_indexed(file).astype(float)
            for a,b in [(x.index,truth.index),(x.columns,truth.columns)]:
                if not a.is_unique or not b.is_unique or set(a)!=set(b):
                    raise ValueError(f"IDs mismatch in {file}")
            return x.loc[truth.index,truth.columns]
        counts = aligned(d / "pseudo_spot_ground_truth_counts.csv")
        assert (counts.values >= 0).all() and (counts.sum(axis=1)>0).all()
        np.testing.assert_allclose(counts.values, np.round(counts.values),atol=1e-8,rtol=0)
        np.testing.assert_allclose(counts.div(counts.sum(axis=1),axis=0),truth,atol=1e-6)
        files = [(k,50,root/f"K{k}/calibrated/PC/CARR.csv") for k in (2,4)]
        files += [(5,g,root/f"K5/gates/gate_{g:03d}.csv") for g in (0,25,50,75,100)]
        for k,g,file in files:
            pred = aligned(file)
            c.validate_output(pred,truth)
            r = c.evaluate(dict(fov=i,truth=truth,counts=counts),pred,"PC")
            if k==5 and g in (0,50):
                label = "PC_cf5_CARR" if g==50 else "PC_cf5_AbundanceOnly"
                ref = old.loc[(old.held_out_fov==i)&(old.method==label),measure]
                assert len(ref)==1
                np.testing.assert_allclose([r[x] for x in measure],ref.iloc[0].to_numpy(float),
                                           rtol=1e-6,atol=1e-8,err_msg=f"{name} FOV{i} {label}")
            rows.append(dict(dataset=name,K=k,alpha=g/100,**r))
        print(name, i, "OK")
df = pd.DataFrame(rows)
keys = ["dataset","K","alpha"]
assert len(df)==70 and not df.duplicated(keys+["held_out_fov"]).any()
assert np.isfinite(df[measure].values).all() and df.groupby(keys).size().eq(5).all()
summary = df.groupby(keys)[measure].mean().reset_index()
df.to_csv(out/"sensitivity_all.csv",index=False)
summary.to_csv(out/"sensitivity_summary.csv",index=False)
print(summary.round(6).to_string(index=False))
print("70 SCORES AND 20 REFERENCE CHECKS PASSED")
