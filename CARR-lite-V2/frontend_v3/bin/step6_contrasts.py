#!/usr/bin/env python3
"""Pre-specified contrasts of PROTOCOL.md stage 2, pooled and per scenario."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

from carrfe.common import read_json
from step5_summarize import KEYS, MAX_RELATIVE_LOSS, MIN_AUROC_GAIN, bootstrap

LOSSES = ("target_RMSE", "matrix_RMSE", "mean_spot_JSD")


def compare(metrics, scores, new, old, repeats):
    """Paired difference on the runs that contain both sides."""
    table = {k: metrics[metrics["arm"] == k].set_index(KEYS) for k in (new, old)}
    runs = table[new].index.intersection(table[old].index)
    if not len(runs):
        return None
    left, right = table[new].loc[runs], table[old].loc[runs]
    part = scores[scores["arm"].isin([new, old])].set_index(KEYS)
    part = part.loc[part.index.isin(runs)].reset_index()
    sample = bootstrap(part, [new, old], repeats, 20261227)
    gain = sample[new]["auroc"] - sample[old]["auroc"]
    by_depth = (left["AUROC_detectable"] - right["AUROC_detectable"]).groupby("depth").mean()
    row = {"n_runs": len(runs), "AUROC_new": left["AUROC_detectable"].mean(),
           "AUROC_old": right["AUROC_detectable"].mean(), "delta_AUROC": gain[0],
           "low": np.percentile(gain[1:], 2.5), "high": np.percentile(gain[1:], 97.5),
           "all_depths_positive": bool((by_depth > 0).all())}
    for name in LOSSES:
        row["relative_" + name] = left[name].mean() / right[name].mean() - 1.0
    row["delta_all_type_AUPRC"] = (left["all_type_macro_AUPRC"] - right["all_type_macro_AUPRC"]).mean()
    row["skill_new"] = left["skill_vs_constant"].mean()
    row["supported"] = bool(row["low"] > 0)
    row["PASS"] = bool(row["delta_AUROC"] >= MIN_AUROC_GAIN and row["low"] > 0
                       and row["all_depths_positive"]
                       and all(row["relative_" + k] <= MAX_RELATIVE_LOSS for k in LOSSES))
    return row


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evaluations", required=True, nargs="+", help="Files or directories of step 4")
    p.add_argument("--contrasts", required=True)
    p.add_argument("--repeats", type=int, default=1000)
    p.add_argument("--out-dir", required=True)
    a = p.parse_args()
    files = []
    for item in map(Path, a.evaluations):
        files += sorted(item.rglob("*.csv*")) if item.is_dir() else [item]
    read = lambda prefix: pd.concat([pd.read_csv(f, dtype={"depth": str})
                                     for f in files if f.name.startswith(prefix)])
    metrics, scores = read("metrics_"), read("scores_")
    if metrics.duplicated(KEYS + ["arm", "output"]).any():
        raise ValueError("The same run was supplied twice")
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    metrics.to_csv(out / "all_metrics.csv", index=False)
    names = [c for c in metrics.columns if c not in KEYS + ["arm", "output"]]
    metrics.groupby(["arm", "output"])[names].mean().to_csv(out / "mean_metrics.csv")
    metrics.groupby(["scenario", "depth", "arm", "output"])[names].mean().to_csv(
        out / "mean_metrics_by_scenario_depth.csv")
    for table in (metrics, scores):
        table["arm"] = table["arm"] + ":" + table["output"]
    rows = []
    for name, item in read_json(a.contrasts).items():
        for scenario in ["ALL"] + sorted(metrics["scenario"].unique()):
            m = metrics if scenario == "ALL" else metrics[metrics["scenario"] == scenario]
            s = scores if scenario == "ALL" else scores[scores["scenario"] == scenario]
            row = compare(m, s, item["new"], item["old"], a.repeats)
            if row:
                rows.append({"contrast": name, "scenario": scenario, "new": item["new"], "old": item["old"], **row})
    table = pd.DataFrame(rows)
    table.to_csv(out / "contrasts.csv", index=False)
    primary = table[(table["contrast"] == "primary") & (table["scenario"] == "ALL")]
    result = {"primary_PASS": bool(primary["PASS"].iloc[0]) if len(primary) else None,
              "rare_quantification_claim_allowed": bool((primary["skill_new"] > 0).all()) if len(primary) else None,
              "supported": table[(table["scenario"] == "ALL") & table["supported"]]["contrast"].tolist()}
    (out / "decision.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    pd.set_option("display.width", 230, "display.max_columns", 30)
    print(table.drop(columns=["new", "old"]).round(4).to_string(index=False))
    print("\nDECISION", json.dumps(result))


if __name__ == "__main__":
    main()
