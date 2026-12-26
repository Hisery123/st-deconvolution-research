"""CARR back end: original features and learners, declared-target interface.

``vendor/carr_original_5fold.py`` is the archived Git blob, byte for byte, of the
script.  Its twelve features (none of them is the known depth fraction), its
three gradient-boosting learners and the fixed gate strength of 0.50 are kept.
Only the interface is new: corrections are applied to every spot for a list of
declared target types, so the assigned target of a test spot is never needed.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

from .common import EPS, normalize_rows

VENDOR = Path(__file__).resolve().parent.parent / "vendor" / "carr_original_5fold.py"
VENDOR_SHA256 = "6617483a2c90c0938df15dfd03162f9f67557cd7d58d2978077067a4bbfce43d"
CONFUSION_K = 3
MARKER_K = 40
GATE = 0.50


def load_original():
    spec = importlib.util.spec_from_file_location("carr_original_5fold", str(VENDOR))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ORIGINAL = load_original()
FEATURES = list(ORIGINAL.FEATURE_COLUMNS)


def build_features(prediction, counts, profiles: pd.DataFrame, targets):
    """Vectorised equivalent of the original ``build_candidates``."""
    types = list(profiles.index)
    definitions = ORIGINAL.type_definitions(profiles, CONFUSION_K, MARKER_K)
    pred = np.asarray(prediction, dtype=np.float64)
    counts = np.asarray(counts, dtype=np.float64)
    observed = np.log1p(normalize_rows(counts) * 1e6)
    rebuilt = np.log1p(np.maximum(pred @ profiles.to_numpy(), 0.0) * 1e6)
    residual = observed - rebuilt
    library = np.log1p(counts.sum(axis=1))
    frames = []
    for target in targets:
        d = definitions[types.index(target)]
        ti, ci, mi = d["target_index"], d["confusion_indices"], d["marker_indices"]
        base, conf = pred[:, ti], pred[:, ci]
        marker = observed[:, mi].mean(axis=1)
        direction = d["contrast"]
        frames.append(pd.DataFrame({
            "spot": np.arange(len(pred)),
            "target": target,
            "base_target": base,
            "base_confusion_sum": conf.sum(axis=1),
            "base_confusion_max": conf.max(axis=1),
            "base_target_minus_confmax": base - conf.max(axis=1),
            "base_target_share_local": base / np.maximum(base + conf.sum(axis=1), EPS),
            "observed_marker_score": marker,
            "observed_marker_margin": marker - d["confusion_marker_ref"],
            "marker_fit_target": -np.abs(marker - d["target_marker_ref"]),
            "residual_projection": residual @ direction
            / max(np.linalg.norm(direction), EPS),
            "residual_marker_mean": residual[:, mi].mean(axis=1),
            "library_size_log": library,
            "reference_similarity_max": d["reference_similarity_max"],
        }))
    return pd.concat(frames, ignore_index=True), definitions


def training_table(features: pd.DataFrame, truth: pd.DataFrame):
    """Add the three learning targets of the original script."""
    table = features.copy()
    values = truth.to_numpy()
    column = {t: i for i, t in enumerate(truth.columns)}
    table["truth_abundance"] = values[
        table["spot"].to_numpy(), table["target"].map(column).to_numpy()
    ]
    table["delta"] = table["truth_abundance"] - table["base_target"]
    table["presence"] = (table["truth_abundance"] > 0).astype(int)
    return table


def fit(table: pd.DataFrame, seed: int):
    return ORIGINAL.fit_models(table, seed)


def predict(features: pd.DataFrame, models, gate: float = GATE):
    abundance, positive, classifier = models
    x = features[FEATURES].to_numpy(float)
    quantity = np.clip(features["base_target"].to_numpy() + abundance.predict(x), 0, None)
    probability = classifier.predict_proba(x)[:, 1]
    expected = probability * np.maximum(positive.predict(x), 0.0)
    out = features[["spot", "target"]].copy()
    out["AbundanceOnly"] = quantity
    out["presence_probability"] = probability
    out["Gate"] = (1.0 - gate) * quantity + gate * expected
    return out


def transfer(prediction, definitions, types, table: pd.DataFrame, column: str):
    """Write corrected targets back, moving mass inside each local set only.

    All targets are corrected from the same base matrix and their mass
    transfers are summed, so the result does not depend on target order.
    """
    base = np.asarray(prediction, dtype=np.float64)
    move = np.zeros_like(base)
    for target, part in table.groupby("target", sort=False):
        d = definitions[list(types).index(target)]
        ti, ci = d["target_index"], d["confusion_indices"]
        row = part["spot"].to_numpy()
        local = base[row][:, ci]
        total = local.sum(axis=1)
        delta = np.clip(part[column].to_numpy() - base[row, ti], -base[row, ti], total)
        share = np.where(total[:, None] > EPS, local / np.maximum(total, EPS)[:, None],
                         1.0 / len(ci))
        move[row, ti] += delta
        move[row[:, None], ci] -= delta[:, None] * share
    return normalize_rows(base + move)
