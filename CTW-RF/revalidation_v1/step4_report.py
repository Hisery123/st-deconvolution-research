#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""汇总修正版复验的全部结果（只读结果目录，写一份汇总表和一份文本报告）。

  python step4_report.py [--root <修正版实验根目录>]

对每个“场景 × 方法池”，列出 CTW-RF（CTW_SoftOpt）与全局加权、等权平均、最好的单方法在测试伪位点上的
JSD 差值、相对差值，以及对测试伪位点做配对自助抽样得到的 95% 区间（2000 次，种子固定）。
不做任何筛选：能读到的场景、方法池、种子全部列出，正负结果都保留。
“最好的单方法”是事后按测试 JSD 选的，这个对照偏向单方法一侧。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import reval_common as rc

sys.path.insert(0, str(rc.EXPERIMENTS))
import global_stacking_cv as base  # noqa: E402

EPS = base.EPS
HIST_SIX = rc.EXPERIMENTS / "thesis_evidence" / "2026-11-28_full_results" / "originals" / "heldout_metrics_by_scenario_pool.csv"
FUSIONS = ("EqualWeight", "GlobalStacking", "CTW_HardSelect", "CTW_InvRMSE_p2", "CTW_SoftOpt")
OUT = []


def say(*parts):
    text = " ".join(str(x) for x in parts)
    OUT.append(text)
    print(text, flush=True)


def spot_jsd(y, p):
    """与历史 metric_dict 相同的逐伪位点 JSD。"""
    mid = (y + p) / 2
    kl1 = np.sum(np.where(y > 0, y * np.log((y + EPS) / (mid + EPS)), 0), axis=1)
    kl2 = np.sum(np.where(p > 0, p * np.log((p + EPS) / (mid + EPS)), 0), axis=1)
    return 0.5 * (kl1 + kl2)


def paired(y, preds, ours="CTW_SoftOpt", n_boot=2000, seed=20261229):
    rng = np.random.default_rng(seed)
    j = {k: spot_jsd(y, v) for k, v in preds.items()}
    singles = [k for k in preds if k not in FUSIONS]
    best = min(singles, key=lambda k: j[k].mean())
    idx = rng.integers(0, len(y), size=(n_boot, len(y)))
    rows = []
    for versus, name in (("GlobalStacking", "全局加权"), ("EqualWeight", "等权平均"), (best, "最好的单方法 " + best)):
        d = j[ours] - j[versus]
        boot = d[idx].mean(1)
        rows.append({"versus": name, "JSD_CTW": j[ours].mean(), "JSD_versus": j[versus].mean(),
                     "delta": d.mean(), "relative_%": 100 * d.mean() / j[versus].mean(),
                     "ci95_low": np.quantile(boot, 0.025), "ci95_high": np.quantile(boot, 0.975),
                     "n_test_spots": len(y)})
    return rows


def read_pred(path, truth):
    p = base.read_matrix(Path(path))
    p.index = p.index.astype(str)
    return base.normalize(p.loc[truth.index, truth.columns].to_numpy(dtype=float), str(path))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=rc.DEFAULT_ROOT)
    a = ap.parse_args()
    res = a.root / "results"
    table = []

    three = res / "S_three_method"
    if (three / "metrics_by_sampling_scenario.csv").is_file():
        say("== S 组 · 三方法（Tangram、NNLS_500、NNLS_marker20），修正数据、严格隔离 ==")
        m = pd.read_csv(three / "metrics_by_sampling_scenario.csv")
        say(m[["scenario", "method", "JSD", "matrix_RMSE", "aggregated_celltype_RMSE"]].to_string(index=False))
        for scenario in m.scenario.unique():
            truth = pd.read_csv(three / scenario / "ground_truth_and_membership" / "test_truth.csv", index_col=0)
            truth.index = truth.index.astype(str)
            preds = {f.stem.replace("test_prediction_", ""): read_pred(f, truth)
                     for f in (three / scenario).glob("test_prediction_*.csv")}
            for r in paired(truth.to_numpy(float), preds):
                table.append({"arm": "S", "pool": "three_method", "scenario": scenario, **r})
    else:
        say("S 组三方法结果尚未生成")

    sixdir = res / "S_six_method"
    if (sixdir / "heldout_metrics_by_scenario_pool.csv").is_file():
        say("\n== S 组 · 原始基线方法池，修正数据、严格隔离 ==")
        m = pd.read_csv(sixdir / "heldout_metrics_by_scenario_pool.csv")
        say(m[["scenario", "pool", "method", "JSD", "matrix_RMSE", "aggregated_celltype_RMSE"]].to_string(index=False))
        for (scenario, pool), g in m.groupby(["scenario", "pool"], sort=False):
            truth = pd.read_csv(three / scenario / "ground_truth_and_membership" / "test_truth.csv", index_col=0)
            truth.index = truth.index.astype(str)
            preds = {f.stem.replace("test_", "", 1): read_pred(f, truth)
                     for f in (sixdir / "fusion_predictions" / scenario / pool).glob("test_*.csv")}
            for r in paired(truth.to_numpy(float), preds):
                table.append({"arm": "S", "pool": pool, "scenario": scenario, **r})
        if HIST_SIX.is_file():
            h = pd.read_csv(HIST_SIX)
            both = m.merge(h, on=["scenario", "pool", "method"], suffixes=("_fixed", "_historical"))
            say("\n-- 与历史（有错数据）六方法结果并列，仅冻结方法池 --")
            say(both[["scenario", "pool", "method", "JSD_historical", "JSD_fixed",
                      "aggregated_celltype_RMSE_historical", "aggregated_celltype_RMSE_fixed"]].to_string(index=False))
    else:
        say("\nS 组基线方法池结果尚未生成")

    fdir = res / "F_conference" / "matched_fusion"
    if (fdir / "summary_metrics_by_seed_pool.csv").is_file():
        say("\n== F 组 · 只修复建库错误，会议稿协议（参考细胞与伪位点来源相同，五折交叉验证）==")
        m = pd.read_csv(fdir / "summary_metrics_by_seed_pool.csv")
        say(m[["seed", "pool", "method", "JSD", "matrix_RMSE", "aggregated_celltype_RMSE"]].to_string(index=False))
        for (seed, pool), g in m.groupby(["seed", "pool"], sort=False):
            g = g.set_index("method")
            singles = [x for x in g.index if x not in FUSIONS]
            best = g.loc[singles, "JSD"].idxmin()
            best_rmse = g.loc[singles, "aggregated_celltype_RMSE"].idxmin()
            for versus, name in (("GlobalStacking", "全局加权"), ("EqualWeight", "等权平均"), (best, "最好的单方法 " + best)):
                d = g.loc["CTW_SoftOpt", "JSD"] - g.loc[versus, "JSD"]
                table.append({"arm": "F", "pool": pool, "scenario": f"seed{seed}", "versus": name,
                              "JSD_CTW": g.loc["CTW_SoftOpt", "JSD"], "JSD_versus": g.loc[versus, "JSD"],
                              "delta": d, "relative_%": 100 * d / g.loc[versus, "JSD"],
                              "n_test_spots": 2000})
            r_ctw, r_best = g.loc["CTW_SoftOpt", "aggregated_celltype_RMSE"], g.loc[best_rmse, "aggregated_celltype_RMSE"]
            say(f"seed {seed} {pool}: 聚合 RMSE CTW {r_ctw:.4f}，最好的单方法 {best_rmse} {r_best:.4f}，"
                f"相对差 {100 * (r_ctw - r_best) / r_best:+.1f}%（会议稿写的是 0.724、−20.1%）")
    else:
        say("\nF 组结果尚未生成")

    if table:
        t = pd.DataFrame(table)
        say("\n== 核心对照汇总：CTW_SoftOpt 减对照的测试 JSD（负值表示 CTW-RF 更好；区间不含 0 才算方向明确）==")
        say(t.round(5).to_string(index=False))
        out = a.root / "results" / "revalidation_summary.csv"
        t.to_csv(out, index=False)
        (a.root / "results" / "revalidation_report.txt").write_text("\n".join(OUT), encoding="utf-8")
        print("\n已保存：", out)


if __name__ == "__main__":
    main()
