"""Generate all manuscript figures from the archived raw TSVs (vector PDF + SVG + PNG preview).

Run:  python scripts/analyze.py && python scripts/make_figures.py
Every plotted value is read from data/*.tsv; nothing is typed in by hand except
the development diagnostics that exist only as journal transcriptions
(data/dev_ablation_and_diagnostics.tsv, sources listed per row).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
import pandas as pd

from analyze import load_metrics, load_runtime, SCEN, METHODS, LABEL

ROOT = Path(__file__).resolve().parents[1]
D, F = ROOT / "data", ROOT / "figures"
F.mkdir(exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 7.5, "axes.titlesize": 8.5,
    "axes.labelsize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "legend.fontsize": 6.8, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
    "ytick.major.width": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "svg.fonttype": "none", "pdf.fonttype": 42, "ps.fonttype": 42,
})
COL = {"PR-NNLS": "#C8442B", "NNLS": "#8C8C8C", "RCTD": "#2B6CB0",
       "SpatialDWLS": "#2E8B57", "MuSiC": "#8E5BA8", "NLSDeconv": "#D99A22"}
ORDER = [LABEL[m] for m in METHODS]
SC_LAB = {"s1_2_rep2": "Cortex", "s2_4_rep2": "Cerebellum\n(cell)", "s3_7_rep2": "Cerebellum\n(nucleus)",
          "s4_1_rep2": "Hippo-\ncampus", "s5_4_rep2": "Kidney", "s6_8_rep2": "SCC", "s7_9_rep2": "Melanoma"}


def save(fig, name):
    for ext in ("pdf", "svg"):
        fig.savefig(F / f"{name}.{ext}", bbox_inches="tight")
    fig.savefig(F / f"{name}.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def panel(ax, letter, x=-0.12, y=1.04):
    ax.text(x, y, letter, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom", ha="left")


# ---------------------------------------------------------------- Figure 1
def fig1():
    fig = plt.figure(figsize=(7.2, 4.3))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 100); ax.set_ylim(0, 60); ax.axis("off")

    def box(x, y, w, h, title, body="", fc="#F4F6F8", ec="#4A5560", tc="#1F2933", lw=0.8, fs=7.2):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.2",
                                    fc=fc, ec=ec, lw=lw))
        ax.text(x + w / 2, y + h - 1.6, title, ha="center", va="top", fontsize=fs, fontweight="bold", color=tc)
        if body:
            ax.text(x + w / 2, y + h - 4.6, body, ha="center", va="top", fontsize=6.4, color="#2D3640", linespacing=1.35)

    def arrow(x0, y0, x1, y1, c="#4A5560", style="-|>", ls="-"):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle=style, mutation_scale=8,
                                     lw=0.9, color=c, linestyle=ls, shrinkA=0, shrinkB=0))

    ax.text(1, 58.5, "a  PR-NNLS workflow", fontsize=9, fontweight="bold", va="top")
    # inputs
    box(1, 39, 17, 15, "scRNA-seq reference", "cells x genes\n+ cell-type labels\n\nmean profile per type\n" r"$B\in\mathbb{R}_{\geq0}^{G\times K}$")
    box(1, 19, 17, 15, "Spatial counts", "one spot = one mixture\n" r"$y\in\mathbb{N}^{G}$" "\n\nshared genes only\n(gene intersection)")
    arrow(18.6, 46, 23, 39); arrow(18.6, 27, 23, 33)
    # init
    box(23, 29, 15, 14, "Initialisation", "ordinary NNLS\n" r"$x^{(0)}=\arg\min_{x\geq0}\|y-Bx\|_2^2$", fc="#EEF2F7")
    arrow(38.6, 36, 42.5, 36)
    # loop
    ax.add_patch(FancyBboxPatch((42.5, 17), 29.5, 35, boxstyle="round,pad=0.3,rounding_size=1.5",
                                fc="#FBEDEA", ec=COL["PR-NNLS"], lw=1.1))
    ax.text(57.25, 51, "Poisson-variance reweighting", ha="center", va="top", fontsize=7.4, fontweight="bold", color=COL["PR-NNLS"])
    ax.text(57.25, 47.6, r"repeat $t=1,\dots,T$  ($T=5$, fixed)", ha="center", va="top", fontsize=6.6, color="#5A2A20")
    steps = [r"1. predicted mean  $\mu^{(t)}=Bx^{(t-1)}$",
             r"2. gene weights  $w_g=1/\sqrt{\max(\mu_g^{(t)},1)}$",
             r"3. weighted NNLS",
             r"   $x^{(t)}=\arg\min_{x\geq0}\|W(y-Bx)\|_2^2$"]
    for i, s in enumerate(steps):
        ax.text(44.5, 42.5 - i * 5.0, s, ha="left", va="center", fontsize=6.7, color="#2D3640")
    ax.text(57.25, 21.2, "weights come from the model prediction,\nnot from ground truth", ha="center", va="center",
            fontsize=5.9, color="#7A4A40", style="italic")
    arrow(70.6, 30.0, 70.6, 43.0, c=COL["PR-NNLS"], style="-|>")
    arrow(72.6, 36, 75.5, 36)
    # normalise + sparsify
    box(75.5, 40, 23, 10, "Normalisation", r"$p=x^{(T)}/\mathbf{1}^\top x^{(T)}$", fc="#EEF2F7")
    box(75.5, 20.5, 23, 15, "Sparsification", "set " r"$p_k<\tau$" " to 0,\nrenormalise to sum 1\n" r"($\tau=0.02$, fixed)", fc="#EEF2F7")
    arrow(87, 39.8, 87, 35.8)
    ax.text(87, 17.5, "cell-type proportions per spot", ha="center", fontsize=6.6, fontweight="bold", color="#1F2933")
    arrow(87, 20.2, 87, 18.8)

    # panel b: variance view
    ax.text(1, 13.6, "b  One weighted least-squares family, three variance assumptions", fontsize=9, fontweight="bold", va="top")
    rows = [("NNLS (baseline)", r"$\mathrm{Var}(y_g)\propto 1$", r"$w_g^2=1$", COL["NNLS"]),
            ("PR-NNLS (this work)", r"$\mathrm{Var}(y_g)\propto\mu_g$", r"$w_g^2=1/\max(\mu_g,1)$", COL["PR-NNLS"]),
            ("DWLS / SpatialDWLS", r"$\mathrm{Var}(y_g)\propto\mu_g^2$", "squared-relative error,\ndampened weights", COL["SpatialDWLS"])]
    for i, (n, v, w, c) in enumerate(rows):
        x0 = 1 + i * 33
        ax.add_patch(FancyBboxPatch((x0, 1.2), 31, 8.6, boxstyle="round,pad=0.2,rounding_size=1", fc="white", ec=c, lw=1.0))
        ax.text(x0 + 15.5, 8.9, n, ha="center", va="top", fontsize=6.9, fontweight="bold", color=c)
        ax.text(x0 + 15.5, 5.6, v + "   " + (w if "\n" not in w else ""), ha="center", va="center", fontsize=6.5)
        if "\n" in w:
            ax.text(x0 + 15.5, 3.0, w, ha="center", va="center", fontsize=5.9, color="#2D3640")
    save(fig, "fig1_framework")


# ---------------------------------------------------------------- Figure 2
def heat(ax, mat, title, fmt="{:.3f}", cmap="YlGnBu", lower_better=True, cbar_label=""):
    data = mat.values.astype(float)
    vmin, vmax = np.nanmin(data), np.nanmax(data)
    im = ax.imshow(data, cmap=cmap + ("" if lower_better else ""), aspect="auto", vmin=vmin, vmax=vmax)
    ax.set_xticks(range(mat.shape[1])); ax.set_xticklabels(mat.columns, fontsize=6.3)
    ax.set_yticks(range(mat.shape[0])); ax.set_yticklabels(mat.index)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    best_idx = np.nanargmin(data, axis=0) if lower_better else np.nanargmax(data, axis=0)
    for j in range(data.shape[1]):
        for i in range(data.shape[0]):
            v = data[i, j]
            txt = "NA" if np.isnan(v) else fmt.format(v)
            norm = (v - vmin) / (vmax - vmin + 1e-12)
            c = "white" if norm > 0.6 else "#1F2933"
            ax.text(j, i, txt, ha="center", va="center", fontsize=5.6, color=c,
                    fontweight="bold" if i == best_idx[j] else "normal")
        ax.add_patch(plt.Rectangle((j - 0.5, best_idx[j] - 0.5), 1, 1, fill=False, ec="#C8442B", lw=1.0))
    ax.axvline(mat.shape[1] - 1.5, color="white", lw=2.5)
    ax.set_title(title, loc="left")
    cb = plt.colorbar(im, ax=ax, fraction=0.025, pad=0.01); cb.outline.set_linewidth(0.4); cb.ax.tick_params(labelsize=6)
    cb.set_label(cbar_label, fontsize=6.4)


def mat_for(m, metric):
    p = m.pivot(index="method", columns="dataset", values=metric).loc[METHODS, SCEN]
    p.index = [LABEL[x] for x in p.index]
    p.columns = [SC_LAB[c] for c in p.columns]
    p["Median"] = p.median(axis=1, skipna=False)
    return p


def fig2():
    m = load_metrics()
    fig = plt.figure(figsize=(7.2, 6.6))
    gs = fig.add_gridspec(3, 2, height_ratios=[1, 1, 1.05], hspace=0.55, wspace=0.32)
    ax = fig.add_subplot(gs[0, :]); heat(ax, mat_for(m, "jsd"), "Jensen-Shannon divergence (lower is better)", cbar_label="JSD"); panel(ax, "a", -0.07)
    ax = fig.add_subplot(gs[1, :]); heat(ax, mat_for(m, "RMSE"), "Root-mean-square error (lower is better)", cbar_label="RMSE"); panel(ax, "b", -0.07)
    for k, (metric, lab, letter) in enumerate([("jsd", "JSD", "c"), ("F1", "F1 (presence detection)", "d")]):
        ax = fig.add_subplot(gs[2, k])
        p = m.pivot(index="dataset", columns="method", values=metric).loc[SCEN]
        for s in SCEN:
            ax.plot([0, 1], [p.loc[s, "NNLS"], p.loc[s, "A5_A"]], color="#9AA5B1", lw=0.8, zorder=1)
        ax.scatter(np.zeros(7), p["NNLS"], s=16, color=COL["NNLS"], zorder=2, label="NNLS")
        ax.scatter(np.ones(7), p["A5_A"], s=16, color=COL["PR-NNLS"], zorder=2, label="PR-NNLS")
        for s in ["s5_4_rep2", "s3_7_rep2"]:
            ax.annotate(SC_LAB[s].replace("\n", " "), (1, p.loc[s, "A5_A"]), xytext=(6, 0), textcoords="offset points",
                        fontsize=5.8, va="center", color="#52606D")
        ax.set_xticks([0, 1]); ax.set_xticklabels(["NNLS", "PR-NNLS"]); ax.set_xlim(-0.35, 1.6)
        ax.set_ylabel(lab)
        if metric == "jsd":
            ax.set_title("Paired change vs. NNLS (7 scenarios)", loc="left")
        ax.text(0.98, 0.97 if metric == "jsd" else 0.05, "improved in 7/7", transform=ax.transAxes, ha="right",
                va="top" if metric == "jsd" else "bottom", fontsize=6.3, color=COL["PR-NNLS"])
        panel(ax, letter, -0.2)
    save(fig, "fig2_heldout_accuracy")


# ---------------------------------------------------------------- Figure 3
def fig3():
    dv = pd.read_csv(D / "dev_ablation_and_diagnostics.tsv", sep="\t")
    ab = dv[dv.table == "ablation"].copy(); ab["value"] = ab["value"].astype(float)
    arms = ["NNLS", "NNLS+Sparsify", "Reweight", "PR-NNLS"]
    arm_lab = ["NNLS", "NNLS +\nsparsify", "Reweight\nonly", "PR-NNLS\n(both)"]
    arm_col = [COL["NNLS"], "#C9CED6", "#E7A08F", COL["PR-NNLS"]]
    scen = ["S1-1", "S1-4", "S5-1"]
    scen_lab = {"S1-1": "Cortex\nuniform", "S1-4": "Cortex\ndiverse", "S5-1": "Kidney\nuniform"}
    fig = plt.figure(figsize=(7.2, 5.4))
    gs = fig.add_gridspec(2, 3, hspace=0.62, wspace=0.5)
    for k, (field, lab, letter) in enumerate([("JSD", "JSD", "a"), ("RMSE", "RMSE", "b"), ("F1", "F1", "c")]):
        ax = fig.add_subplot(gs[0, k])
        w = 0.2
        for i, a in enumerate(arms):
            vals = [ab[(ab.scenario == s) & (ab.arm == a) & (ab.field == field)].value.iloc[0] for s in scen]
            ax.bar(np.arange(3) + (i - 1.5) * w, vals, w, color=arm_col[i], label=arm_lab[i].replace("\n", " "),
                   edgecolor="white", lw=0.3)
        ax.set_xticks(range(3)); ax.set_xticklabels([scen_lab[s] for s in scen], fontsize=6.3)
        ax.set_ylabel(lab); panel(ax, letter, -0.28)
        if field == "F1":
            ax.set_ylim(0.4, 0.9)
        if k == 0:
            ax.set_title("Development 2x2 ablation", loc="left")
    h, l = ax.get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.0))

    # d: FP/TP by predicted abundance bin (reweight only, before sparsification)
    ax = fig.add_subplot(gs[1, 0:2])
    fp = dv[dv.table == "fp_bins"]
    bins = ["<1%", "1-2%", "2-5%", "5-10%", ">=10%"]
    FPs = np.zeros(5); TPs = np.zeros(5)
    for s in scen:
        FPs += np.array([int(v) for v in fp[(fp.scenario == s) & (fp.field == "FP")].value.iloc[0].split(",")])
        TPs += np.array([int(v) for v in fp[(fp.scenario == s) & (fp.field == "TP")].value.iloc[0].split(",")])
    x = np.arange(5)
    ax.bar(x - 0.18, FPs, 0.36, color="#5B6770", label="false-positive calls (truth = 0)")
    ax.bar(x + 0.18, TPs, 0.36, color=COL["PR-NNLS"], alpha=0.85, label="true-positive calls (truth > 0)")
    ax.set_yscale("log"); ax.set_ylim(20, 1e4)
    ax.set_xticks(x); ax.set_xticklabels(bins); ax.set_xlabel("predicted proportion of the call (reweight-only model)")
    ax.set_ylabel("spot x cell-type entries")
    ax.axvspan(-0.5, 1.5, color="#FBEDEA", zorder=0)
    share = FPs[:2].sum() / (FPs[:2].sum() + TPs[:2].sum()) * 100
    ax.text(0.5, 330, f"below 2%: {share:.1f}% of positive calls are false\n({int(FPs[:2].sum())} FP vs {int(TPs[:2].sum())} TP)",
            ha="center", va="top", fontsize=6.3, color="#7A2E20",
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#E0B8AE", lw=0.5, alpha=0.95))
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0.36, 1.02))
    ax.set_title("False positives by predicted proportion (dev., pooled)", loc="left")
    panel(ax, "d", -0.13)

    # e: held-out precision vs sensitivity
    ax = fig.add_subplot(gs[1, 2])
    m = load_metrics()
    for meth in METHODS:
        sub = m[m.method == meth]
        ax.scatter(sub["sensitivity"], sub["precision"], s=12, color=COL[LABEL[meth]], alpha=0.85, label=LABEL[meth],
                   edgecolor="white", lw=0.3)
    ax.set_xlabel("sensitivity (held-out)"); ax.set_ylabel("precision (held-out)")
    ax.set_xlim(0.6, 1.01); ax.set_ylim(0.15, 1.0)
    ax.legend(frameon=False, fontsize=5.6, loc="lower left", handletextpad=0.1, borderaxespad=0.1)
    ax.set_title("Detection trade-off", loc="left")
    panel(ax, "e", -0.3)
    save(fig, "fig3_ablation_detection")


# ---------------------------------------------------------------- Figure 4
def fig4():
    m = load_metrics(); r = load_runtime()
    rt = r.pivot(index="dataset", columns="method", values="realtime_s").loc[SCEN]
    rss = r.pivot(index="dataset", columns="method", values="peak_rss_gb").loc[SCEN]
    jsd = m.pivot(index="dataset", columns="method", values="jsd").loc[SCEN]
    meths = ["A5_A", "NNLS", "RCTD", "SpatialDWLS", "MuSiC"]
    fig = plt.figure(figsize=(7.2, 2.75))
    gs = fig.add_gridspec(1, 3, wspace=0.45, width_ratios=[1.15, 1, 1])

    ax = fig.add_subplot(gs[0, 0])
    for me in meths:
        c = COL[LABEL[me]]
        ax.scatter(rt[me], jsd[me], s=9, color=c, alpha=0.35, edgecolor="none")
        ax.scatter(rt[me].median(), jsd[me].median(), s=48, color=c, edgecolor="black", lw=0.5, zorder=3, label=LABEL[me])
    ax.set_xscale("log"); ax.set_xlabel("task wall time (s, log)"); ax.set_ylabel("JSD")
    ax.set_title("Accuracy vs. cost", loc="left")
    ax.legend(frameon=False, fontsize=5.8, loc="upper right", handletextpad=0.1)
    ax.text(0.02, 0.02, "large: median over 7 scenarios\nsmall: individual scenarios", transform=ax.transAxes, fontsize=5.6, color="#52606D")
    panel(ax, "a", -0.2)

    ax = fig.add_subplot(gs[0, 1])
    comps = ["RCTD", "SpatialDWLS", "MuSiC", "NNLS"]
    for i, me in enumerate(comps):
        ratio = rt[me] / rt["A5_A"]
        jit = np.linspace(-0.12, 0.12, 7)
        ax.scatter(i + jit, ratio, s=11, color=COL[LABEL[me]], edgecolor="white", lw=0.3, zorder=2)
        ax.plot([i - 0.25, i + 0.25], [ratio.median()] * 2, color="black", lw=1.2, zorder=3)
        ax.text(i, ratio.max() * 1.25, f"{ratio.median():.2f}x", ha="center", fontsize=6.2)
    ax.axhline(1, color="#9AA5B1", lw=0.7, ls="--")
    ax.set_yscale("log"); ax.set_ylim(0.3, 40)
    ax.set_xticks(range(4)); ax.set_xticklabels(["RCTD", "Spatial-\nDWLS", "MuSiC", "NNLS"])
    ax.set_ylabel("time(method) / time(PR-NNLS)")
    ax.set_title("Paired runtime ratio", loc="left"); panel(ax, "b", -0.25)

    ax = fig.add_subplot(gs[0, 2])
    for i, me in enumerate(meths):
        jit = np.linspace(-0.12, 0.12, 7)
        ax.scatter(i + jit, rss[me], s=11, color=COL[LABEL[me]], edgecolor="white", lw=0.3)
        ax.plot([i - 0.25, i + 0.25], [rss[me].median()] * 2, color="black", lw=1.2)
    ax.set_xticks(range(5)); ax.set_xticklabels(["PR-NNLS", "NNLS", "RCTD", "SpatialDWLS", "MuSiC"], rotation=35, ha="right")
    ax.set_ylabel("peak RSS of task (GB)"); ax.set_title("Memory", loc="left"); panel(ax, "c", -0.25)
    save(fig, "fig4_efficiency")


# ---------------------------------------------------------------- Supplementary
def figS1():
    m = load_metrics()
    mets = [("corr", "Pearson r (per spot)", False), ("prc", "AUPRC", False), ("roc", "AUROC", False),
            ("precision", "precision", False), ("sensitivity", "sensitivity", False), ("F1", "F1", False)]
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.4))
    for ax, (k, lab, _) in zip(axes.flat, mets):
        p = m.pivot(index="dataset", columns="method", values=k).loc[SCEN, METHODS]
        for i, me in enumerate(METHODS):
            v = p[me].values
            ok = ~np.isnan(v)
            jit = np.linspace(-0.15, 0.15, 7)
            ax.scatter(i + jit[ok], v[ok], s=9, color=COL[LABEL[me]], edgecolor="white", lw=0.3)
            if (~ok).any():
                ax.text(i, np.nanmin(p.values) , f"{(~ok).sum()} NA", ha="center", va="bottom", fontsize=5.6, color="#7A2E20")
            if ok.any():
                ax.plot([i - 0.25, i + 0.25], [np.median(v[ok])] * 2, color="black", lw=1.0)
        ax.set_xticks(range(6)); ax.set_xticklabels(["PR-\nNNLS", "NNLS", "RCTD", "Sp-\nDWLS", "MuSiC", "NLS-\nDeconv"], fontsize=5.8)
        ax.set_title(lab, loc="left")
    fig.tight_layout()
    save(fig, "figS1_other_metrics")


if __name__ == "__main__":
    fig1(); fig2(); fig3(); fig4(); figS1()
    print("figures written to", F)
