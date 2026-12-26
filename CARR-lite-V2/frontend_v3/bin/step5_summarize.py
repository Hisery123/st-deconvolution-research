#!/usr/bin/env python3
"""Pool depths and seeds, bootstrap the paired differences, apply PROTOCOL.md."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import pandas as pd

from carrfe.metrics import DETECTABLE

# Frozen thresholds; see PROTOCOL.md section 5.
MIN_AUROC_GAIN = 0.02
MAX_RELATIVE_LOSS = 0.01
TIE = 0.01
REFERENCE = ("A", "CARR")
COMPLEXITY = {"A": 0, "A_topk": 1, "B": 1, "C": 1, "P": 1, "BC": 2, "PC": 2}
KEYS = ["scenario", "depth", "seed"]


def bootstrap(scores, arms, repeats, seed):
    """Paired bootstrap over spots within each target-by-abundance stratum.

    The same resampled spots are used for all arms, depths and seeds, because
    these share the test spots.  Returns replicates of the macro AUROC (over
    detectable levels) and the target RMSE for each arm.
    """
    rng = np.random.default_rng(seed)
    out = {}
    for scenario, block in scores.groupby("scenario"):
        wide = block.pivot_table(index=["target", "abundance", "spot"],
                                 columns=["arm", "depth", "seed"], values="score")
        index = wide.index.to_frame(index=False)
        weight = np.zeros((repeats, len(index)))
        for _, rows in index.groupby(["target", "abundance"]).groups.items():
            rows = np.asarray(rows)
            weight[:, rows] = rng.multinomial(len(rows), np.ones(len(rows)) / len(rows), repeats)
        weight = np.vstack([np.ones(len(index)), weight])
        abundance = index["abundance"].to_numpy()
        detect = np.isclose(abundance[:, None], DETECTABLE).any(axis=1)
        for arm in arms:
            columns = wide[arm]
            auc = np.zeros(repeats + 1)
            error = np.zeros(repeats + 1)
            for column in columns:
                s = columns[column].to_numpy()
                per_target = []
                for target in index["target"].unique():
                    here = (index["target"] == target).to_numpy()
                    pos, neg = np.flatnonzero(here & detect), np.flatnonzero(here & (abundance == 0))
                    gap = s[pos][:, None] - s[neg][None, :]
                    kernel = (gap > 0) + 0.5 * (gap == 0)
                    top = np.einsum("rp,pn,rn->r", weight[:, pos], kernel, weight[:, neg], optimize=True)
                    per_target.append(top / (weight[:, pos].sum(1) * weight[:, neg].sum(1)))
                auc += np.mean(per_target, axis=0) / columns.shape[1]
                error += np.sqrt(weight @ (s - abundance) ** 2 / weight.sum(1)) / columns.shape[1]
            old = out.setdefault(arm, {"auroc": [], "rmse": []})
            old["auroc"].append(auc)
            old["rmse"].append(error)
    return {k: {m: np.mean(v[m], axis=0) for m in v} for k, v in out.items()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evaluations", required=True, nargs="+", help="Files or directories of step 4")
    p.add_argument("--repeats", type=int, default=1000)
    p.add_argument("--out-dir", required=True)
    a = p.parse_args()
    files = []
    for item in map(Path, a.evaluations):
        files += sorted(item.rglob("*.csv*")) if item.is_dir() else [item]
    metrics = pd.concat([pd.read_csv(f, dtype={"depth": str}) for f in files if f.name.startswith("metrics_")])
    scores = pd.concat([pd.read_csv(f, dtype={"depth": str}) for f in files if f.name.startswith("scores_")])
    if metrics.duplicated(KEYS + ["arm", "output"]).any():
        raise ValueError("The same run was supplied twice")
    size = metrics.groupby(["arm", "output"]).size()
    if size.nunique() != 1:
        raise ValueError("Incomplete grid of runs:\n{}".format(size))
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    metrics.to_csv(out / "all_metrics.csv", index=False)
    names = [c for c in metrics.columns if c not in KEYS + ["arm", "output"]]
    mean = metrics.groupby(["arm", "output"])[names].mean()
    mean.to_csv(out / "mean_metrics.csv")
    metrics.groupby(["scenario", "depth", "arm", "output"])[names].mean().to_csv(out / "mean_metrics_by_depth.csv")

    carr = scores[scores["output"] == REFERENCE[1]]
    arms = list(carr["arm"].unique())
    sample = bootstrap(carr, arms, a.repeats, 20261227)
    base = mean.loc[REFERENCE]
    by_depth = metrics[metrics["output"] == "CARR"].groupby(["arm", "scenario", "depth"])["AUROC_detectable"].mean()
    rows = []
    for arm in arms:
        if arm == REFERENCE[0]:
            continue
        gain = sample[arm]["auroc"] - sample["A"]["auroc"]
        loss = sample[arm]["rmse"] - sample["A"]["rmse"]
        row = mean.loc[(arm, "CARR")]
        depth_gain = by_depth.loc[arm] - by_depth.loc["A"]
        relative = {k: row[k] / base[k] - 1.0 for k in ("target_RMSE", "matrix_RMSE", "mean_spot_JSD")}
        checks = {
            "gain": gain[0] >= MIN_AUROC_GAIN and np.percentile(gain[1:], 2.5) > 0,
            "all_depths": bool((depth_gain > 0).all()),
            "target_RMSE": relative["target_RMSE"] <= MAX_RELATIVE_LOSS,
            "matrix_RMSE": relative["matrix_RMSE"] <= MAX_RELATIVE_LOSS,
            "JSD": relative["mean_spot_JSD"] <= MAX_RELATIVE_LOSS,
        }
        rows.append({
            "arm": arm, "delta_AUROC": gain[0],
            "AUROC_low": np.percentile(gain[1:], 2.5), "AUROC_high": np.percentile(gain[1:], 97.5),
            "delta_target_RMSE": loss[0],
            "RMSE_low": np.percentile(loss[1:], 2.5), "RMSE_high": np.percentile(loss[1:], 97.5),
            **{"relative_" + k: v for k, v in relative.items()},
            "delta_all_type_AUPRC": row["all_type_macro_AUPRC"] - base["all_type_macro_AUPRC"],
            "skill_vs_constant": row["skill_vs_constant"],
            **{"ok_" + k: bool(v) for k, v in checks.items()},
            "PASS": bool(all(checks.values())),
        })
    table = pd.DataFrame(rows).sort_values("delta_AUROC", ascending=False)
    table.to_csv(out / "decision_table.csv", index=False)
    eligible = table[table["PASS"] & table["arm"].isin(COMPLEXITY)]
    decision = {"reference": "A + CARR", "passed": eligible["arm"].tolist(), "selected": None}
    if len(eligible):
        close = eligible[eligible["delta_AUROC"] >= eligible["delta_AUROC"].max() - TIE]
        close = close.assign(size=close["arm"].map(COMPLEXITY)).sort_values(
            ["size", "delta_all_type_AUPRC"], ascending=[True, False])
        chosen = close.iloc[0]
        decision["selected"] = chosen["arm"]
        decision["better_than_constant"] = bool(chosen["skill_vs_constant"] > 0)
        decision["rare_quantification_claim_allowed"] = decision["better_than_constant"]
    (out / "decision.json").write_text(json.dumps(decision, indent=2), encoding="utf-8")
    pd.set_option("display.width", 220, "display.max_columns", 30)
    show = ["AUROC_detectable", "target_RMSE", "skill_vs_constant", "rare_balanced_AUPRC",
            "matrix_RMSE", "mean_spot_JSD", "all_type_macro_AUPRC"]
    print(mean[show].round(4).to_string())
    print()
    print(table.drop(columns=[c for c in table if c.startswith("RMSE_")]).round(4).to_string(index=False))
    print("\nDECISION", json.dumps(decision))


if __name__ == "__main__":
    main()
