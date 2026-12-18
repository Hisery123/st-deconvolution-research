"""Descriptive re-computation of all manuscript numbers from the archived raw TSVs.

Inputs (data/): six_methods_metrics.tsv, five_methods_runtimes.tsv,
dev_ablation_and_diagnostics.tsv.  Outputs: data/derived_*.tsv and
data/numbers.json (every number quoted in the manuscript text).
No metric is re-defined; official Spotless metric values are used as-is.
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data"

METHODS = ["A5_A", "NNLS", "RCTD", "SpatialDWLS", "MuSiC", "NLSDeconv_SLS"]
LABEL = {"A5_A": "PR-NNLS", "NNLS": "NNLS", "RCTD": "RCTD",
         "SpatialDWLS": "SpatialDWLS", "MuSiC": "MuSiC",
         "NLSDeconv_SLS": "NLSDeconv"}
SCEN = ["s1_2_rep2", "s2_4_rep2", "s3_7_rep2", "s4_1_rep2",
        "s5_4_rep2", "s6_8_rep2", "s7_9_rep2"]
LOWER_BETTER = {"RMSE", "jsd"}
METRICS = ["corr", "RMSE", "accuracy", "balanced_accuracy", "sensitivity",
           "specificity", "precision", "F1", "F2", "prc", "roc", "jsd"]


def load_metrics():
    m = pd.read_csv(D / "six_methods_metrics.tsv", sep="\t")
    assert len(m) == 42 and not m.duplicated(["dataset", "method"]).any()
    return m


def parse_time(s):
    s = s.strip()
    tot = 0.0
    for val, unit in re.findall(r"([\d.]+)\s*(ms|h|m|s)", s):
        tot += float(val) * {"h": 3600, "m": 60, "s": 1, "ms": 1e-3}[unit]
    return tot


def parse_mem(s):
    val, unit = s.split()
    return float(val) * {"GB": 1.0, "MB": 1 / 1024, "KB": 1 / 1024 ** 2}[unit]


def load_runtime():
    r = pd.read_csv(D / "five_methods_runtimes.tsv", sep="\t")
    r["method"] = r["name"].str.extract(r"run(?:Pilot \()?(\w+)")[0]
    r["method"] = r["method"].replace({"Music": "MuSiC", "SpatialDWLS": "SpatialDWLS",
                                       "RCTD": "RCTD"})
    r.loc[r["name"].str.contains("A5_A"), "method"] = "A5_A"
    r.loc[r["name"].str.contains(r"\(NNLS\)"), "method"] = "NNLS"
    r["realtime_s"] = r["realtime"].map(parse_time)
    r["peak_rss_gb"] = r["peak_rss"].map(parse_mem)
    assert len(r) == 35 and set(r["method"]) == {"A5_A", "NNLS", "RCTD", "SpatialDWLS", "MuSiC"}
    return r[["dataset", "method", "realtime_s", "peak_rss_gb", "%cpu" if "%cpu" in r else "X.cpu"]]


def main():
    out = {}
    m = load_metrics()
    piv = {k: m.pivot(index="dataset", columns="method", values=k).loc[SCEN, METHODS] for k in METRICS}

    # medians (NaN-aware only where documented: corr has 4 NA for SpatialDWLS)
    med = pd.DataFrame({k: piv[k].median(skipna=False) for k in METRICS})
    med_skip = piv["corr"].median(skipna=True)
    med.to_csv(D / "derived_method_medians.tsv", sep="\t")
    out["median"] = {LABEL[x]: {k: (None if pd.isna(med.loc[x, k]) else float(med.loc[x, k])) for k in METRICS} for x in METHODS}
    out["median_corr_available_only"] = {LABEL[x]: float(med_skip[x]) for x in METHODS}
    out["corr_na_count"] = {LABEL[x]: int(piv["corr"][x].isna().sum()) for x in METHODS}

    # per-scenario ranks
    ranks = {}
    for k in ["jsd", "RMSE", "F1"]:
        asc = k in LOWER_BETTER
        rk = piv[k].rank(axis=1, ascending=asc, method="min")
        ranks[k] = rk
        rk.to_csv(D / f"derived_rank_{k}.tsv", sep="\t")
        out[f"rank_{k}_PR-NNLS"] = [int(v) for v in rk["A5_A"]]
        out[f"mean_rank_{k}"] = {LABEL[x]: float(rk[x].mean()) for x in METHODS}

    # pairwise wins of PR-NNLS against every method
    wins = {}
    for k in ["jsd", "RMSE", "F1", "corr", "prc", "roc"]:
        for x in METHODS[1:]:
            a, b = piv[k]["A5_A"], piv[k][x]
            ok = a.notna() & b.notna()
            w = (a[ok] < b[ok]) if k in LOWER_BETTER else (a[ok] > b[ok])
            wins[f"{k}|{LABEL[x]}"] = f"{int(w.sum())}/{int(ok.sum())}"
    out["wins_PR-NNLS_vs"] = wins

    # paired vs NNLS
    rel = {}
    for k in METRICS:
        a, b = piv[k]["A5_A"], piv[k]["NNLS"]
        better = (a < b) if k in LOWER_BETTER else (a > b)
        rel[k] = {"improved": int(better.sum())}
    out["vs_NNLS_improved_counts"] = rel
    jr = (1 - piv["jsd"]["A5_A"] / piv["jsd"]["NNLS"]) * 100
    rr = (1 - piv["RMSE"]["A5_A"] / piv["RMSE"]["NNLS"]) * 100
    fd = piv["F1"]["A5_A"] - piv["F1"]["NNLS"]
    out["vs_NNLS"] = {
        "jsd_rel_reduction_pct_median": float(jr.median()), "jsd_rel_reduction_pct_range": [float(jr.min()), float(jr.max())],
        "rmse_rel_reduction_pct_median": float(rr.median()), "rmse_rel_reduction_pct_range": [float(rr.min()), float(rr.max())],
        "f1_abs_gain_median": float(fd.median()), "f1_abs_gain_range": [float(fd.min()), float(fd.max())],
        "precision_gain_median": float((piv["precision"]["A5_A"] - piv["precision"]["NNLS"]).median()),
        "sensitivity_gain_median": float((piv["sensitivity"]["A5_A"] - piv["sensitivity"]["NNLS"]).median()),
    }
    pd.DataFrame({"jsd_rel_red_pct": jr, "rmse_rel_red_pct": rr, "f1_gain": fd}).to_csv(D / "derived_vs_nnls.tsv", sep="\t")

    # paired differences vs RCTD and SpatialDWLS
    for x in ["RCTD", "SpatialDWLS"]:
        out[f"vs_{x}"] = {
            "jsd_diff_median": float((piv["jsd"]["A5_A"] - piv["jsd"][x]).median()),
            "rmse_diff_median": float((piv["RMSE"]["A5_A"] - piv["RMSE"][x]).median()),
            "f1_diff_median": float((piv["F1"]["A5_A"] - piv["F1"][x]).median()),
            "precision_diff_median": float((piv["precision"]["A5_A"] - piv["precision"][x]).median()),
            "sensitivity_diff_median": float((piv["sensitivity"]["A5_A"] - piv["sensitivity"][x]).median()),
        }
    out["per_scenario"] = {k: {s: {LABEL[x]: (None if pd.isna(piv[k].loc[s, x]) else float(piv[k].loc[s, x])) for x in METHODS} for s in SCEN} for k in ["jsd", "RMSE", "F1", "precision", "sensitivity", "corr"]}

    # runtime
    r = load_runtime()
    rt = r.pivot(index="dataset", columns="method", values="realtime_s").loc[SCEN]
    rss = r.pivot(index="dataset", columns="method", values="peak_rss_gb").loc[SCEN]
    rt.to_csv(D / "derived_realtime_s.tsv", sep="\t"); rss.to_csv(D / "derived_peak_rss_gb.tsv", sep="\t")
    sp = {}
    for x in ["RCTD", "SpatialDWLS", "MuSiC"]:
        ratio = rt[x] / rt["A5_A"]
        sp[LABEL[x]] = {"median": float(ratio.median()), "min": float(ratio.min()), "max": float(ratio.max())}
    nn = rt["A5_A"] / rt["NNLS"]
    sp["NNLS_time_ratio_PR_over_NNLS"] = {"median": float(nn.median()), "min": float(nn.min()), "max": float(nn.max()),
                                          "total_ratio": float(rt["A5_A"].sum() / rt["NNLS"].sum())}
    out["speed"] = sp
    out["realtime_median_s"] = {LABEL[x]: float(rt[x].median()) for x in rt.columns}
    out["realtime_sum_s"] = {LABEL[x]: float(rt[x].sum()) for x in rt.columns}
    out["rss_median_gb"] = {LABEL[x]: float(rss[x].median()) for x in rss.columns}
    out["rss_max_gb"] = {LABEL[x]: float(rss[x].max()) for x in rss.columns}
    out["rss_ratio_vs_PR_median"] = {LABEL[x]: float((rss[x] / rss["A5_A"]).median()) for x in rss.columns}
    out["rss_PR_le_NNLS_count"] = int((rss["A5_A"] <= rss["NNLS"] + 1e-9).sum())
    out["realtime_per_scenario"] = {s: {LABEL[x]: float(rt.loc[s, x]) for x in rt.columns} for s in SCEN}
    out["rss_per_scenario"] = {s: {LABEL[x]: float(rss.loc[s, x]) for x in rss.columns} for s in SCEN}

    # development ablation
    dv = pd.read_csv(D / "dev_ablation_and_diagnostics.tsv", sep="\t")
    ab = dv[dv.table == "ablation"].copy(); ab["value"] = ab["value"].astype(float)
    abp = ab.pivot_table(index=["scenario", "arm"], columns="field", values="value")
    abp.to_csv(D / "derived_ablation.tsv", sep="\t")
    abl = {}
    for s in ["S1-1", "S1-4", "S5-1"]:
        base = abp.loc[(s, "NNLS")]
        abl[s] = {arm: {"jsd_rel_red_pct": float((1 - abp.loc[(s, arm), "JSD"] / base["JSD"]) * 100),
                        "rmse_rel_red_pct": float((1 - abp.loc[(s, arm), "RMSE"] / base["RMSE"]) * 100),
                        "f1_gain": float(abp.loc[(s, arm), "F1"] - base["F1"])}
                  for arm in ["NNLS+Sparsify", "Reweight", "PR-NNLS"]}
        abl[s]["sparsify_gain_after_reweight_f1"] = float(abp.loc[(s, "PR-NNLS"), "F1"] - abp.loc[(s, "Reweight"), "F1"])
        abl[s]["sparsify_gain_on_nnls_f1"] = float(abp.loc[(s, "NNLS+Sparsify"), "F1"] - base["F1"])
    out["ablation"] = abl
    fp = dv[dv.table == "fp_bins"]
    tot_fp_low = tot_tp_low = 0
    fpd = {}
    for s in ["S1-1", "S1-4", "S5-1"]:
        f = [int(v) for v in fp[(fp.scenario == s) & (fp.field == "FP")].value.iloc[0].split(",")]
        t = [int(v) for v in fp[(fp.scenario == s) & (fp.field == "TP")].value.iloc[0].split(",")]
        fpd[s] = {"FP": f, "TP": t, "FP_lt2": f[0] + f[1], "TP_lt2": t[0] + t[1]}
        tot_fp_low += f[0] + f[1]; tot_tp_low += t[0] + t[1]
    out["fp_bins"] = fpd
    out["fp_lt2_total"] = tot_fp_low; out["tp_lt2_total"] = tot_tp_low
    out["fp_share_lt2_pct"] = tot_fp_low / (tot_fp_low + tot_tp_low) * 100

    (D / "numbers.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ["median", "vs_NNLS", "speed", "rank_jsd_PR-NNLS", "rank_RMSE_PR-NNLS", "rank_F1_PR-NNLS",
                                          "wins_PR-NNLS_vs", "vs_RCTD", "vs_SpatialDWLS", "rss_median_gb", "rss_ratio_vs_PR_median",
                                          "rss_PR_le_NNLS_count", "realtime_median_s", "realtime_sum_s", "ablation", "fp_share_lt2_pct",
                                          "vs_NNLS_improved_counts", "mean_rank_jsd", "mean_rank_RMSE", "mean_rank_F1", "median_corr_available_only"]},
                     indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
