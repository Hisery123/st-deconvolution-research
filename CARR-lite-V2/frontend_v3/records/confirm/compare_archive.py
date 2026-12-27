"""Archived RCTD/CARD (alone and with the original CARR) next to the V3 confirmation runs.

Only metrics are archived, so the comparison uses the two metrics that both
studies share: target RMSE and balanced AUPRC (rare levels up to 3%).
Usage: python compare_archive.py <summary_dir>
"""
import sys
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent
archive = here.parents[2] / "experiments/thesis_evidence/2026-11-28_full_results/originals"
bases = ["B02_stable_bg5", "B06_medium_ref70", "B09_confusable_bg5", "B12_lowref_ref70"]
rows = []
for name in ("RCTD", "CARD"):
    d = pd.read_csv(archive / "{}_metrics_by_scenario.csv".format(name))
    d = d[d.held_out_base.isin(bases) & d.depth.isin([100, 25])]
    for method, label in (("Original_" + name, name), ("HGBC_a50", name + " + original CARR")):
        k = d[d.method == method]
        assert len(k) == 8, (label, len(k))
        rows.append(k.rename(columns={"held_out_base": "scenario", "balanced_AUPRC": "rare_balanced_AUPRC"})
                    .assign(label=label)[["label", "scenario", "target_RMSE", "rare_balanced_AUPRC"]])
m = pd.read_csv(Path(sys.argv[1]) / "all_metrics.csv")
for arm, output in (("A@single", "Base"), ("A@single", "CARR"), ("NNLS@cf5", "Base"), ("NNLS@cf5", "CARR"),
                    ("A@cf5", "CARR"), ("PC@cf5", "Base"), ("PC@cf5", "CARR")):
    k = m[(m.arm == arm) & (m.output == output)]
    rows.append(k.assign(label=arm + ":" + output)[["label", "scenario", "target_RMSE", "rare_balanced_AUPRC"]])
t = pd.concat(rows)
wide = t.groupby(["label", "scenario"])[["target_RMSE", "rare_balanced_AUPRC"]].mean().unstack("scenario")
for metric in ("target_RMSE", "rare_balanced_AUPRC"):
    wide[(metric, "mean")] = wide[metric][bases].mean(axis=1)
wide = wide.sort_index(axis=1)
wide.columns = ["{}|{}".format(a, b.split("_")[0]) for a, b in wide.columns]
wide.round(4).to_csv(Path(sys.argv[1]) / "archive_comparison.csv")
print(wide.round(4).to_string())
