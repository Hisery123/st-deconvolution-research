"""Evaluation.  The only module that receives ground truth of a target dataset."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .common import EPS, read_json, read_matrix

RARE_MAX = 0.03
DETECTABLE = (0.03, 0.05, 0.10)


def auroc(y, score):
    y, score = np.asarray(y, bool), np.asarray(score, float)
    n1, n0 = int(y.sum()), int((~y).sum())
    if not n1 or not n0:
        return np.nan
    ranks = pd.Series(score).rank(method="average").to_numpy()
    return float((ranks[y].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def average_precision(y, score):
    y, score = np.asarray(y, int), np.asarray(score, float)
    if y.sum() == 0:
        return np.nan
    order = np.argsort(-score, kind="mergesort")
    y, score = y[order], score[order]
    tp, fp = np.cumsum(y), np.cumsum(1 - y)
    ends = np.r_[score[1:] != score[:-1], True]
    precision = tp[ends] / (tp[ends] + fp[ends])
    recall = tp[ends] / y.sum()
    return float(np.sum(np.diff(np.r_[0.0, recall]) * precision))


def balanced_ap(y, score, seed=2026, repeats=200):
    """Historical metric: average precision with equal positives and negatives."""
    y, score = np.asarray(y, int), np.asarray(score, float)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    n = min(len(pos), len(neg))
    if n == 0:
        return np.nan
    rng = np.random.RandomState(seed)
    return float(np.mean([
        average_precision(y[k], score[k])
        for k in (np.r_[rng.choice(pos, n, False), rng.choice(neg, n, False)]
                  for _ in range(repeats))
    ]))


def recall_at_fpr(y, score, max_fpr=0.10):
    y, score = np.asarray(y, int), np.asarray(score, float)
    order = np.argsort(-score, kind="mergesort")
    y, score = y[order], score[order]
    ends = np.r_[score[1:] != score[:-1], True]
    fpr = np.cumsum(1 - y)[ends] / max((1 - y).sum(), 1)
    recall = np.cumsum(y)[ends] / max(y.sum(), 1)
    ok = fpr <= max_fpr + 1e-12
    return float(recall[ok].max()) if ok.any() else 0.0


def jsd_rows(p, q):
    m = 0.5 * (p + q)
    kl = lambda a: np.sum(np.where(a > 0, a * np.log((a + EPS) / (m + EPS)), 0.0), axis=1)
    return 0.5 * (kl(p) + kl(q))


def load_design(truth_path, audit_path=None, metadata_path=None):
    """Truth plus the designed (spot, target, abundance) pairs.

    ``spot_metadata.csv`` is used when present; otherwise the pairs are rebuilt
    from the builder's rotation order in ``build_config_and_audit.json``.  Both
    routes are checked against the truth matrix.
    """
    truth = read_matrix(truth_path).astype(float)
    if metadata_path is not None:
        meta = read_matrix(metadata_path).loc[truth.index]
        target = meta["target_cell_type"].astype(str).to_numpy()
        abundance = meta["target_abundance"].astype(float).to_numpy()
    elif audit_path is not None:
        audit = read_json(audit_path)
        pairs = [(t, a) for t in audit["target_types"] for a in audit["rare_levels"]]
        target = np.array([pairs[i % len(pairs)][0] for i in range(len(truth))])
        abundance = np.array([pairs[i % len(pairs)][1] for i in range(len(truth))], float)
    else:
        raise ValueError("Need spot_metadata.csv or build_config_and_audit.json")
    column = truth.columns.get_indexer(target)
    if (column < 0).any():
        raise ValueError("A target type is absent from the truth matrix")
    if not np.allclose(truth.to_numpy()[np.arange(len(truth)), column], abundance, atol=1e-9):
        raise ValueError("Design pairs disagree with the truth matrix")
    return truth, target, abundance


def pair_scores(prediction: pd.DataFrame, truth: pd.DataFrame, target):
    values = prediction.loc[truth.index, truth.columns].to_numpy(float)
    return values[np.arange(len(truth)), truth.columns.get_indexer(target)]


def macro_auroc(score, target, abundance, levels):
    levels = np.asarray(levels, float)
    out = []
    for t in pd.unique(target):
        keep = (target == t) & (
            (abundance == 0) | np.isclose(abundance[:, None], levels).any(axis=1)
        )
        out.append(auroc(abundance[keep] > 0, score[keep]))
    return float(np.nanmean(out))


def evaluate(prediction: pd.DataFrame, truth: pd.DataFrame, target, abundance) -> dict:
    pred = prediction.loc[truth.index, truth.columns].to_numpy(float)
    if not np.isfinite(pred).all() or pred.min() < -1e-9:
        raise ValueError("Invalid prediction values")
    if not np.allclose(pred.sum(axis=1), 1.0, atol=1e-4):
        raise ValueError("Prediction rows do not sum to one")
    ref = truth.to_numpy(float)
    score = pair_scores(prediction, truth, target)
    error = score - abundance
    rare = abundance <= RARE_MAX
    positive = rare & (abundance > 0)
    mse_constant = float(np.mean((abundance - abundance.mean()) ** 2))
    present = ref > 0
    out = {
        "AUROC_detectable": macro_auroc(score, target, abundance, DETECTABLE),
        "target_RMSE": float(np.sqrt(np.mean(error ** 2))),
        "skill_vs_constant": float(1.0 - np.mean(error ** 2) / mse_constant),
        "target_pearson": float(np.nanmean([
            np.corrcoef(score[target == t], abundance[target == t])[0, 1]
            if np.std(score[target == t]) > 0 else np.nan
            for t in pd.unique(target)
        ])),
        "rare_balanced_AUPRC": balanced_ap(abundance[rare] > 0, score[rare]),
        "rare_recall_at_10pct_FPR": recall_at_fpr(abundance[rare] > 0, score[rare]),
        "rare_positive_RMSE": float(np.sqrt(np.mean(error[positive] ** 2))),
        "zero_mean_prediction": float(score[abundance == 0].mean()),
        "matrix_RMSE": float(np.sqrt(np.mean((pred - ref) ** 2))),
        "mean_spot_JSD": float(np.mean(jsd_rows(ref, pred))),
        "all_type_macro_AUPRC": float(np.nanmean([
            average_precision(present[:, j], pred[:, j]) for j in range(ref.shape[1])
        ])),
    }
    for level in sorted(set(abundance[abundance > 0])):
        out["AUROC_at_{:g}pct".format(100 * level)] = macro_auroc(
            score, target, abundance, (level,)
        )
    return out
