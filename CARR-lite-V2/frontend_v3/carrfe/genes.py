"""Training-gene selection and gene weights, all from mapping cells only.

Sources of the borrowed parts
  top_k_markers      ordinary Tangram practice (tutorial)
  kappa_markers      minimum condition number: CIBERSORT 2015, DWLS 2019
  bdc_weight         gwSPADE (NAR 2025), formula re-implemented
  reliability_weight this work's adaptation: signal variance over signal plus
                     profile-estimation variance plus counting noise at the
                     observed sequencing depth (classical reliability ratio)
"""
from __future__ import annotations

import numpy as np

from .common import normalize_rows

FLOOR = 1e-4


class GeneStatistics:
    def __init__(self, counts, labels, cell_types, library_size):
        counts = np.asarray(counts, np.float64)
        labels = np.asarray(labels)
        self.cell_types = list(cell_types)
        self.library_size = float(library_size)
        x = normalize_rows(counts)
        self.n = np.array([(labels == t).sum() for t in self.cell_types])
        if (self.n < 1).any():
            raise ValueError("Every cell type needs at least one mapping cell")
        self.mean = np.stack([x[labels == t].mean(axis=0) for t in self.cell_types])
        variance = np.stack([
            x[labels == t].var(axis=0, ddof=1) if n > 1 else np.full(x.shape[1], np.nan)
            for t, n in zip(self.cell_types, self.n)
        ])
        pooled = np.nanmean(variance, axis=0)
        self.variance = np.where(np.isnan(variance), pooled, variance)
        self.log = np.log1p(x * 1e4)
        self.log_variance = self.log.var(axis=0)
        self.labels = labels

    def profile_error(self):
        """Mean squared standard error of the type means."""
        return (self.variance / self.n[:, None]).mean(axis=0)

    def signal(self):
        """Between-type variance of the means with the error part removed."""
        return np.maximum(self.mean.var(axis=0, ddof=1) - self.profile_error(), 0.0)

    def counting_noise(self):
        """Poisson variance of a normalised count at the observed depth."""
        return self.mean.mean(axis=0) / self.library_size


def top_variance(stat: GeneStatistics, allowed, n_genes=3000):
    score = np.where(allowed, stat.log_variance, -1.0)
    chosen = np.argsort(-score, kind="stable")[:min(n_genes, int(allowed.sum()))]
    mask = np.zeros(len(allowed), bool)
    mask[chosen] = True
    return mask


def _marker_order(stat: GeneStatistics, allowed, min_log2fc=0.5, min_t=2.5):
    """Per type: allowed genes passing both cut-offs, ordered by fold change."""
    order = []
    n = stat.n.astype(float)
    log_mean = np.stack([stat.log[stat.labels == t].mean(axis=0) for t in stat.cell_types])
    log_var = np.stack([stat.log[stat.labels == t].var(axis=0) for t in stat.cell_types])
    for i in range(len(stat.cell_types)):
        rest = np.arange(len(stat.cell_types)) != i
        w = n[rest] / n[rest].sum()
        difference = log_mean[i] - w @ log_mean[rest]
        error = np.sqrt(log_var[i] / n[i] + (w[:, None] ** 2 * log_var[rest]
                                             / n[rest][:, None]).sum(axis=0) + 1e-4)
        fold = np.log2(stat.mean[i] + 1e-6) - np.log2(w @ stat.mean[rest] + 1e-6)
        keep = allowed & (fold > min_log2fc) & (difference / error > min_t)
        genes = np.flatnonzero(keep)
        order.append(genes[np.argsort(-fold[genes], kind="stable")])
    return order


def _union(order, size, n_genes):
    mask = np.zeros(n_genes, bool)
    for genes in order:
        mask[genes[:size]] = True
    return mask


def top_k_markers(stat, allowed, k=100):
    return _union(_marker_order(stat, allowed), k, len(allowed))


def kappa_markers(stat, allowed, sizes=tuple(range(50, 201, 10))):
    """Marker count per type with the smallest condition number (DWLS range)."""
    order = _marker_order(stat, allowed)
    trace = []
    for size in sizes:
        mask = _union(order, size, len(allowed))
        if mask.sum() >= len(stat.cell_types):
            trace.append((float(np.linalg.cond(stat.mean[:, mask].T)), size, int(mask.sum())))
    if not trace:
        raise ValueError("No marker set is large enough")
    best = min(trace)
    return _union(order, best[1], len(allowed)), {"chosen_per_type": best[1], "trace": trace}


def reliability_weight(stat: GeneStatistics, use_depth=True):
    signal = stat.signal()
    total = signal + stat.profile_error()
    if use_depth:
        total = total + stat.counting_noise()
    return np.where(total > 0, signal / np.maximum(total, 1e-300), 0.0) + FLOOR


def bdc_weight(stat: GeneStatistics, allowed):
    p = stat.mean / np.maximum(stat.mean.sum(axis=0), 1e-300)
    raw = 1.0 + (p * np.log(np.maximum(p, 1e-300))).sum(axis=0) / np.log(len(stat.cell_types))
    low, high = raw[allowed].min(), raw[allowed].max()
    return np.clip((raw - low) / max(high - low, 1e-12), 0, 1) + FLOOR


def detection_weight(spot_counts):
    """Detection rate in the spots (public code of the refined Tangram paper)."""
    return (np.asarray(spot_counts) > 0).mean(axis=0) + FLOOR


def build(arm: dict, stat: GeneStatistics, allowed, spot_counts):
    """Gene mask and weights of one arm; weights are returned for all genes."""
    info = {}
    if arm["genes"] == "variance3000":
        mask = top_variance(stat, allowed, 3000)
    elif arm["genes"] == "topk100":
        mask = top_k_markers(stat, allowed, 100)
    elif arm["genes"] == "kappa":
        mask, info = kappa_markers(stat, allowed)
    else:
        raise ValueError("Unknown gene rule: {}".format(arm["genes"]))
    kind = arm["weight"]
    if kind == "none":
        weight = np.ones(len(allowed))
    elif kind == "reliability":
        weight = reliability_weight(stat)
    elif kind == "reliability_nodepth":
        weight = reliability_weight(stat, use_depth=False)
    elif kind == "bdc":
        weight = bdc_weight(stat, allowed)
    elif kind == "detection":
        weight = detection_weight(spot_counts)
    else:
        raise ValueError("Unknown weight: {}".format(kind))
    return mask, weight, info
