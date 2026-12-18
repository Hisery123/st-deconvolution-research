"""Write LaTeX tables directly from the raw TSVs so that no number is retyped by hand."""
from pathlib import Path

import numpy as np
import pandas as pd

from analyze import load_metrics, load_runtime, SCEN, METHODS, LABEL

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "tables"; T.mkdir(exist_ok=True)
SC_NAME = {"s1_2_rep2": "大脑皮层", "s2_4_rep2": "小脑（单细胞）", "s3_7_rep2": "小脑（单核）",
           "s4_1_rep2": "海马", "s5_4_rep2": "肾脏", "s6_8_rep2": "鳞状细胞癌", "s7_9_rep2": "黑色素瘤"}


def f(v, d=3):
    return "NA" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:.{d}f}"


def summary():
    m = load_metrics(); r = load_runtime()
    rt = r.pivot(index="dataset", columns="method", values="realtime_s")
    rss = r.pivot(index="dataset", columns="method", values="peak_rss_gb")
    rows = []
    for me in METHODS:
        s = m[m.method == me]
        corr = s["corr"]
        corr_txt = f(corr.median()) if corr.notna().all() else f"{corr.median():.3f}$^{{a}}$"
        t = f"{rt[me].median():.1f}" if me in rt else "--"
        mem = f"{rss[me].median():.1f}" if me in rss else "--"
        rows.append([LABEL[me], f(s["jsd"].median()), f(s["RMSE"].median()), corr_txt, f(s["F1"].median()),
                     f(s["precision"].median()), f(s["sensitivity"].median()), t, mem])
    best = {1: min, 2: min, 4: max}
    body = []
    for i, row in enumerate(rows):
        cells = []
        for j, c in enumerate(row):
            vals = [float(r_[j]) for r_ in rows] if j in best else None
            if vals and float(c) == best[j](vals):
                c = r"\textbf{" + c + "}"
            cells.append(c)
        body.append(" & ".join(cells) + r" \\")
    tex = r"""\begin{table}[t]
\centering
\caption{六种方法在7个留出模拟场景上的中位数表现。JSD、RMSE越低越好，F1越高越好；加粗为该列最优。运行时间与峰值内存为同一4核预算下Nextflow单任务记录的中位数（NLSDeconv计时口径不同，未列入）。}
\label{tab:summary}
\small
\setlength{\tabcolsep}{4.2pt}
\begin{tabular}{lcccccccc}
\toprule
方法 & JSD & RMSE & Pearson $r$ & F1 & 精确率 & 灵敏度 & 时间/s & 内存/GB \\
\midrule
""" + "\n".join(body) + r"""
\bottomrule
\end{tabular}
\par\smallskip\raggedright\footnotesize $^{a}$SpatialDWLS有4个场景的Pearson $r$为NA（官方评价脚本输出，运行日志提示存在标准差为零的位点），此处为其余3个场景的中位数，不与其他方法直接比较。
\end{table}
"""
    (T / "tab_summary.tex").write_text(tex, encoding="utf-8")


def full_metrics():
    m = load_metrics()
    lines = []
    for s in SCEN:
        for me in METHODS:
            x = m[(m.dataset == s) & (m.method == me)].iloc[0]
            lines.append(" & ".join([SC_NAME[s] if me == METHODS[0] else "", LABEL[me], f(x["jsd"]), f(x["RMSE"]),
                                     f(x["corr"]), f(x["precision"]), f(x["sensitivity"]), f(x["F1"]), f(x["prc"]), f(x["roc"])]) + r" \\")
        lines.append(r"\midrule")
    lines = lines[:-1]
    tex = r"""\footnotesize\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{0.92}
\begin{longtable}{llcccccccc}
\caption{留出场景完整评价指标（官方Spotless评价脚本输出，保留3位小数）。}\label{tab:full}\\
\toprule
场景 & 方法 & JSD & RMSE & $r$ & 精确率 & 灵敏度 & F1 & AUPRC & AUROC \\
\midrule\endfirsthead
\toprule
场景 & 方法 & JSD & RMSE & $r$ & 精确率 & 灵敏度 & F1 & AUPRC & AUROC \\
\midrule\endhead
""" + "\n".join(lines) + "\n\\bottomrule\n\\end{longtable}\\normalsize\n"
    (T / "tabS_full_metrics.tex").write_text(tex, encoding="utf-8")


def runtime():
    r = load_runtime()
    lines = []
    for s in SCEN:
        sub = r[r.dataset == s].set_index("method")
        cells = [SC_NAME[s]]
        for me in ["A5_A", "NNLS", "RCTD", "SpatialDWLS", "MuSiC"]:
            cells.append(f"{sub.loc[me, 'realtime_s']:.1f} / {sub.loc[me, 'peak_rss_gb']:.1f}")
        lines.append(" & ".join(cells) + r" \\")
    tex = r"""\begin{table}[h]
\centering
\caption{各场景单任务运行时间与峰值常驻内存（秒 / GB）。数据来自Nextflow trace的realtime与peak\_rss字段，4 CPU、串行执行、单次测量。}
\label{tab:runtime}
\small
\begin{tabular}{lccccc}
\toprule
场景 & PR-NNLS & NNLS & RCTD & SpatialDWLS & MuSiC \\
\midrule
""" + "\n".join(lines) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n"
    (T / "tabS_runtime.tex").write_text(tex, encoding="utf-8")


if __name__ == "__main__":
    summary(); full_metrics(); runtime(); print("tables written to", T)
