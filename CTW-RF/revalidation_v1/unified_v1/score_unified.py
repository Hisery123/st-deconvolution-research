"""统一比较的评分脚本（协议见 PROTOCOL_unified.md）。

读取 run_nnls_prnnls.R 的输出和 2026-12-29 复验已有的预测，按第 3 章相同的指标函数评分，
做配对自助，并估计七方法组合（六方法 + PR-NNLS）的融合权重。融合与指标全部调用历史函数。

用法：python score_unified.py --root D:/ctwrf_reval/S_thesis/results
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
EXPERIMENTS = HERE.parents[1] / "experiments"
sys.path.insert(0, str(EXPERIMENTS))
import ctw_matched_fusion_comparisons_batch as ctw   # noqa: E402
import ctw_six_baselines_cell_disjoint_batch as six  # noqa: E402
import global_stacking_cv as cv                      # noqa: E402

EPS = cv.EPS
SCENARIOS = ("balanced_celltype", "cell_uniform")
SIX = list(six.METHODS)
N_BOOT, SEED = 2000, 20261229


def spot_jsd(y, p):
    mid = (y + p) / 2
    kl1 = np.sum(np.where(y > 0, y * np.log((y + EPS) / (mid + EPS)), 0), axis=1)
    kl2 = np.sum(np.where(p > 0, p * np.log((p + EPS) / (mid + EPS)), 0), axis=1)
    return 0.5 * (kl1 + kl2)


def read(path, truth, label):
    p = cv.read_matrix(Path(path))
    p.index = p.index.astype(str)
    return cv.normalize(p.loc[truth.index, truth.columns].to_numpy(dtype=float), label)


def boot(y, a, b, idx):
    d = spot_jsd(y, a) - spot_jsd(y, b)
    bs = d[idx].mean(1)
    lo, hi = np.quantile(bs, 0.025), np.quantile(bs, 0.975)
    verdict = "较低" if hi < 0 else ("较高" if lo > 0 else "未见差别")
    return {"delta": d.mean(), "relative_%": 100 * d.mean() / spot_jsd(y, b).mean(),
            "ci95_low": lo, "ci95_high": hi, "verdict": verdict}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    a = ap.parse_args()
    three, sixdir, out = a.root / "S_three_method", a.root / "S_six_method", a.root / "S_unified_v1"
    metrics, paired, weights = [], [], []
    for sc in SCENARIOS:
        truth = {}
        for part in ("train", "test"):
            t = pd.read_csv(three / sc / "ground_truth_and_membership" / f"{part}_truth.csv", index_col=0)
            t.index = t.index.astype(str)
            truth[part] = t
        classes = list(truth["test"].columns)
        ytr, yte = truth["train"].to_numpy(float), truth["test"].to_numpy(float)
        new = {part: {m: read(out / sc / part / f"{m}_prediction.csv", truth[part], m) for m in ("NNLS", "PRNNLS")}
               for part in ("train", "test")}
        old = {f.stem.replace("test_", "", 1): read(f, truth["test"], f.stem)
               for f in (sixdir / "fusion_predictions" / sc / "full6").glob("test_*.csv")}
        preds = {**{"NNLS": new["test"]["NNLS"], "PR-NNLS": new["test"]["PRNNLS"]}, **old}
        for name, p in preds.items():
            metrics.append({"scenario": sc, "pool": "single_or_full6", "method": name, **cv.metric_dict(yte, p)})
        idx = np.random.default_rng(SEED).integers(0, len(yte), size=(N_BOOT, len(yte)))
        for versus in ("NNLS", "RCTD", "cell2location", "CTW_SoftOpt", "GlobalStacking"):
            paired.append({"scenario": sc, "ours": "PR-NNLS", "versus": versus + ("(full6)" if versus in ("CTW_SoftOpt", "GlobalStacking") else ""),
                           "JSD_ours": spot_jsd(yte, preds["PR-NNLS"]).mean(), "JSD_versus": spot_jsd(yte, preds[versus]).mean(),
                           **boot(yte, preds["PR-NNLS"], preds[versus], idx)})

        # 扩展分析：七方法组合，计算步骤与 six.compare_pool 相同
        args6_out = sixdir
        ptr6 = np.stack([read(args6_out / "views" / sc / "train" / "predictions" / six.OUTPUTS[m], truth["train"], m) for m in SIX])
        pte6 = np.stack([read(args6_out / "views" / sc / "test" / "predictions" / six.OUTPUTS[m], truth["test"], m) for m in SIX])
        for m_i, m in enumerate(SIX):   # 与已有融合预测文件中的单方法预测核对
            assert np.allclose(pte6[m_i], old[m], atol=1e-9), m
        members = SIX + ["PR-NNLS"]
        ptr = np.concatenate([ptr6, new["train"]["PRNNLS"][None]], axis=0)
        pte = np.concatenate([pte6, new["test"]["PRNNLS"][None]], axis=0)
        tr = np.arange(len(ytr))
        fitted = {"GlobalStacking": cv.fit_global_weights(ptr, ytr),
                  "CTW_HardSelect": ctw.hardselect_weights(ptr, ytr, tr),
                  "CTW_InvRMSE_p2": ctw.invrmse_weights(ptr, ytr, tr)}
        fitted["CTW_SoftOpt"], n_fallback = ctw.softopt_weights(ptr, ytr, tr)
        derived = {"EqualWeight": pte.mean(axis=0),
                   "GlobalStacking": cv.fuse(pte, fitted["GlobalStacking"]),
                   "CTW_HardSelect": ctw.fuse_cellwise(pte, fitted["CTW_HardSelect"], "CTW_HardSelect"),
                   "CTW_InvRMSE_p2": ctw.fuse_cellwise(pte, fitted["CTW_InvRMSE_p2"], "CTW_InvRMSE_p2"),
                   "CTW_SoftOpt": ctw.fuse_cellwise(pte, fitted["CTW_SoftOpt"], "CTW_SoftOpt")}
        dest = out / "fusion_predictions" / sc / "seven_plusPR"
        dest.mkdir(parents=True, exist_ok=True)
        seven = {}
        for label, values in derived.items():
            x = cv.normalize(values, label)
            seven[label] = x
            metrics.append({"scenario": sc, "pool": "seven_plusPR", "method": label,
                            "softopt_fallback_celltypes": n_fallback if label == "CTW_SoftOpt" else 0, **cv.metric_dict(yte, x)})
            pd.DataFrame(x, index=truth["test"].index, columns=classes).to_csv(dest / f"test_{label}.csv")
        for ours, versus, vp in (("CTW_SoftOpt", "CTW_SoftOpt(full6)", old["CTW_SoftOpt"]),
                                 ("GlobalStacking", "GlobalStacking(full6)", old["GlobalStacking"]),
                                 ("CTW_SoftOpt", "GlobalStacking(seven)", seven["GlobalStacking"])):
            paired.append({"scenario": sc, "ours": ours + "(seven)", "versus": versus,
                           "JSD_ours": spot_jsd(yte, seven[ours]).mean(), "JSD_versus": spot_jsd(yte, vp).mean(),
                           **boot(yte, seven[ours], vp, idx)})
        for strategy, w in fitted.items():
            w = np.asarray(w)
            for i, m in enumerate(members):
                for ci, ct in enumerate(["ALL"] if w.ndim == 1 else classes):
                    weights.append({"scenario": sc, "pool": "seven_plusPR", "fusion_method": strategy, "base_method": m,
                                    "cell_type": ct, "weight": float(w[i] if w.ndim == 1 else w[i, ci])})
    pd.DataFrame(metrics).to_csv(out / "unified_metrics.csv", index=False)
    pd.DataFrame(paired).to_csv(out / "unified_paired_bootstrap_JSD.csv", index=False)
    pd.DataFrame(weights).to_csv(out / "seven_plusPR_weights.csv", index=False)
    pd.set_option("display.width", 200)
    print(pd.DataFrame(metrics).round(5).to_string(index=False))
    print(pd.DataFrame(paired).round(5).to_string(index=False))
    w = pd.DataFrame(weights)
    print(w[w.fusion_method.isin(["GlobalStacking", "CTW_SoftOpt"])].groupby(["scenario", "fusion_method", "base_method"]).weight.sum().round(3).to_string())


if __name__ == "__main__":
    main()
