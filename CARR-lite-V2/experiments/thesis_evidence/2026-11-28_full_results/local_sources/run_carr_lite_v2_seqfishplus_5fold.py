#!/usr/bin/env python
"""Run leakage-safe CARR-lite V2 sensitivity/ablation on seqFISH+ FOVs.

Each outer fold is a completely unseen FOV.  For a training FOV, reference
profiles are built from the intersection of its reference cells and the outer
fold's reference cells, excluding both FOVs.  Candidate records are constructed
for every spot x cell-type pair, rather than assuming one predefined rare type.

The same fitted HGBC models are evaluated with pre-specified gate strengths
a25/a50/a75.  Tangram and abundance-only predictions are retained as ablations.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
)


EPS = 1e-12
DEFAULT_ROOT = (
    r"D:\Research\STdeconv_benchmark\data\groundtruth"
    r"\seqfishplus_cortex_real_spatial_noleak"
)


def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--benchmark_root", default=DEFAULT_ROOT)
    p.add_argument("--confusion_k", type=int, default=3)
    p.add_argument("--marker_k", type=int, default=40)
    p.add_argument(
        "--gate_strengths",
        default="0.25,0.50,0.75",
        help="Comma-separated pre-specified HGBC gate strengths.",
    )
    p.add_argument("--seed", type=int, default=20260724)
    p.add_argument("--force", action="store_true")
    return p.parse_args()


def parse_gate_strengths(spec: str) -> list[float]:
    try:
        values = [float(x.strip()) for x in spec.split(",") if x.strip()]
    except ValueError as exc:
        raise ValueError(
            "--gate_strengths must be comma-separated numbers, e.g. 0.25,0.50,0.75"
        ) from exc
    if not values:
        raise ValueError("--gate_strengths cannot be empty.")
    if any(not 0.0 <= x <= 1.0 for x in values):
        raise ValueError("Every --gate_strengths value must be in [0, 1].")
    if len(set(values)) != len(values):
        raise ValueError("--gate_strengths contains duplicate values.")
    return values


def strength_label(value: float) -> str:
    return f"a{int(round(value * 100)):02d}"


def read_indexed(path: Path) -> pd.DataFrame:
    x = pd.read_csv(path, index_col=0)
    x.index = x.index.astype(str)
    x.columns = x.columns.astype(str)
    return x


def normalize_rows(x) -> np.ndarray:
    x = np.maximum(np.asarray(x, dtype=np.float64), 0.0)
    return x / np.maximum(x.sum(axis=1, keepdims=True), EPS)


def align_prediction(fold: Path, truth: pd.DataFrame) -> pd.DataFrame:
    path = fold / "predictions" / "Tangram_self_benchmark.csv"
    if not path.is_file():
        raise FileNotFoundError(
            f"Missing Tangram prediction: {path}\n"
            "Run run_tangram_seqfishplus_5fold.py first."
        )
    pred = read_indexed(path)
    missing_spots = truth.index.difference(pred.index)
    missing_types = truth.columns.difference(pred.columns)
    if len(missing_spots) or len(missing_types):
        raise ValueError(
            f"{fold.name} prediction mismatch: "
            f"missing_spots={missing_spots.tolist()}, "
            f"missing_types={missing_types.tolist()}"
        )
    pred = pred.loc[truth.index, truth.columns].astype(float)
    if not np.isfinite(pred.to_numpy()).all():
        raise ValueError(f"{fold.name} prediction contains non-finite values.")
    return pd.DataFrame(
        normalize_rows(pred.to_numpy()), index=pred.index, columns=pred.columns
    )


def load_fold(fold: Path) -> dict:
    truth = read_indexed(fold / "pseudo_spot_ground_truth.csv").astype(float)
    counts = read_indexed(
        fold / "pseudo_spot_ground_truth_counts.csv"
    ).loc[truth.index, truth.columns].astype(float)
    expression = read_indexed(
        fold / "pseudo_spot_expression.csv"
    ).loc[truth.index].astype(float)
    locations = read_indexed(
        fold / "pseudo_spot_locations.csv"
    ).loc[truth.index]
    ref_counts = read_indexed(fold / "sc_reference_counts.csv").astype(float)
    labels = pd.read_csv(fold / "sc_reference_labels.csv", index_col=0)
    labels.index = labels.index.astype(str)
    labels.iloc[:, 0] = labels.iloc[:, 0].astype(str)
    label_map = labels.iloc[:, 0]
    common = ref_counts.index.intersection(label_map.index)
    ref_counts = ref_counts.loc[common]
    label_map = label_map.loc[common]
    return {
        "fold": fold,
        "fov": int(fold.name.replace("held_out_FOV", "")),
        "truth": truth,
        "counts": counts,
        "expression": expression,
        "locations": locations,
        "prediction": align_prediction(fold, truth),
        "ref_counts": ref_counts,
        "ref_labels": label_map,
    }


def reference_profiles(
    reference_counts: pd.DataFrame,
    reference_labels: pd.Series,
    genes: pd.Index,
    cell_types: pd.Index,
) -> pd.DataFrame:
    common_cells = reference_counts.index.intersection(reference_labels.index)
    common_genes = genes.intersection(reference_counts.columns)
    if len(common_genes) != len(genes):
        raise ValueError(f"Reference lacks {len(genes) - len(common_genes)} genes.")
    counts = reference_counts.loc[common_cells, genes]
    labels = reference_labels.loc[common_cells]
    libnorm = normalize_rows(counts.to_numpy())
    frame = pd.DataFrame(libnorm, index=counts.index, columns=genes)
    frame["_cell_type"] = labels
    prof = frame.groupby("_cell_type", sort=False).mean()
    missing = cell_types.difference(prof.index)
    if len(missing):
        raise ValueError(f"Reference lacks cell types: {missing.tolist()}")
    return prof.loc[cell_types]


def nested_reference(train: dict, outer_test: dict):
    """Reference excluding both the training FOV and outer held-out FOV."""
    cells = train["ref_counts"].index.intersection(outer_test["ref_counts"].index)
    if not len(cells):
        raise ValueError("Nested reference intersection is empty.")
    counts = train["ref_counts"].loc[cells]
    labels = train["ref_labels"].loc[cells]
    return counts, labels


def type_definitions(profiles: pd.DataFrame, confusion_k: int, marker_k: int):
    z = np.log1p(profiles.to_numpy() * 1e6)
    centered = z - z.mean(axis=1, keepdims=True)
    corr = centered @ centered.T
    corr /= np.maximum(
        np.linalg.norm(centered, axis=1)[:, None]
        * np.linalg.norm(centered, axis=1)[None, :],
        EPS,
    )
    definitions = []
    n_types, n_genes = z.shape
    k_conf = min(confusion_k, n_types - 1)
    k_marker = min(marker_k, n_genes)
    for ti in range(n_types):
        order = np.argsort(-corr[ti])
        ci = np.asarray([j for j in order if j != ti][:k_conf], dtype=int)
        contrast = z[ti] - z[ci].mean(axis=0)
        mi = np.argsort(-contrast)[:k_marker]
        definitions.append(
            {
                "target_index": ti,
                "confusion_indices": ci,
                "confusion_types": profiles.index[ci].tolist(),
                "marker_indices": mi,
                "contrast": contrast,
                "reference_similarity_max": float(corr[ti, ci].max()),
                "target_marker_ref": float(z[ti, mi].mean()),
                "confusion_marker_ref": float(z[ci][:, mi].mean()),
            }
        )
    return definitions


FEATURE_COLUMNS = [
    "base_target",
    "base_confusion_sum",
    "base_confusion_max",
    "base_target_minus_confmax",
    "base_target_share_local",
    "observed_marker_score",
    "observed_marker_margin",
    "marker_fit_target",
    "residual_projection",
    "residual_marker_mean",
    "library_size_log",
    "reference_similarity_max",
]


def build_candidates(
    dataset: dict,
    profiles: pd.DataFrame,
    confusion_k: int,
    marker_k: int,
) -> dict:
    truth = dataset["truth"]
    pred = dataset["prediction"]
    expression = dataset["expression"]
    genes = expression.columns.intersection(profiles.columns)
    expression = expression.loc[:, genes]
    profiles = profiles.loc[truth.columns, genes]
    definitions = type_definitions(profiles, confusion_k, marker_k)

    observed = normalize_rows(expression.to_numpy())
    observed_log = np.log1p(observed * 1e6)
    pred_arr = pred.to_numpy()
    reconstructed = pred_arr @ profiles.to_numpy()
    reconstructed_log = np.log1p(np.maximum(reconstructed, 0.0) * 1e6)
    residual = observed_log - reconstructed_log
    truth_arr = truth.to_numpy()
    count_arr = dataset["counts"].to_numpy()

    rows = []
    for si, spot_id in enumerate(truth.index):
        for ti, cell_type in enumerate(truth.columns):
            d = definitions[ti]
            ci, mi = d["confusion_indices"], d["marker_indices"]
            base_target = float(pred_arr[si, ti])
            conf = pred_arr[si, ci]
            obs_marker = float(observed_log[si, mi].mean())
            direction = d["contrast"]
            row = {
                "spot_id": spot_id,
                "cell_type": cell_type,
                "spot_position": si,
                "type_position": ti,
                "base_target": base_target,
                "base_confusion_sum": float(conf.sum()),
                "base_confusion_max": float(conf.max()),
                "base_target_minus_confmax": float(base_target - conf.max()),
                "base_target_share_local": float(
                    base_target / max(base_target + conf.sum(), EPS)
                ),
                "observed_marker_score": obs_marker,
                "observed_marker_margin": float(
                    obs_marker - d["confusion_marker_ref"]
                ),
                "marker_fit_target": float(
                    -abs(obs_marker - d["target_marker_ref"])
                ),
                "residual_projection": float(
                    residual[si] @ direction / max(np.linalg.norm(direction), EPS)
                ),
                "residual_marker_mean": float(residual[si, mi].mean()),
                "library_size_log": float(np.log1p(expression.iloc[si].sum())),
                "reference_similarity_max": d["reference_similarity_max"],
                "truth_abundance": float(truth_arr[si, ti]),
                "truth_count": float(count_arr[si, ti]),
                "delta": float(truth_arr[si, ti] - base_target),
                "presence": int(count_arr[si, ti] > 0),
                "singleton": int(count_arr[si, ti] == 1),
                "confusion_types": "|".join(d["confusion_types"]),
            }
            rows.append(row)
    candidates = pd.DataFrame(rows)
    return {"dataset": dataset, "candidates": candidates}


def fit_models(train_candidates: pd.DataFrame, seed: int):
    x = train_candidates[FEATURE_COLUMNS].to_numpy(float)
    delta = train_candidates["delta"].to_numpy(float)
    abundance = train_candidates["truth_abundance"].to_numpy(float)
    presence = train_candidates["presence"].to_numpy(int)
    if len(np.unique(presence)) != 2:
        raise ValueError("Presence training labels do not contain both classes.")

    abundance_model = HistGradientBoostingRegressor(
        learning_rate=0.05,
        max_iter=250,
        max_leaf_nodes=15,
        min_samples_leaf=20,
        l2_regularization=1.0,
        random_state=seed,
    ).fit(x, delta)

    positive = presence == 1
    positive_model = HistGradientBoostingRegressor(
        learning_rate=0.04,
        max_iter=200,
        max_leaf_nodes=10,
        min_samples_leaf=10,
        l2_regularization=2.0,
        random_state=seed + 1,
    ).fit(x[positive], abundance[positive])

    n0, n1 = max(int((presence == 0).sum()), 1), max(int(presence.sum()), 1)
    weights = np.where(
        presence == 1, len(presence) / (2.0 * n1), len(presence) / (2.0 * n0)
    )
    classifier = HistGradientBoostingClassifier(
        learning_rate=0.04,
        max_iter=200,
        max_leaf_nodes=10,
        min_samples_leaf=20,
        l2_regularization=2.0,
        random_state=seed + 2,
    ).fit(x, presence, sample_weight=weights)
    return abundance_model, positive_model, classifier


def candidate_values_to_matrix(
    candidates: pd.DataFrame, values, index: pd.Index, columns: pd.Index
) -> pd.DataFrame:
    matrix = np.zeros((len(index), len(columns)), dtype=float)
    matrix[
        candidates["spot_position"].to_numpy(int),
        candidates["type_position"].to_numpy(int),
    ] = np.asarray(values, dtype=float)
    matrix = normalize_rows(np.maximum(matrix, 0.0))
    return pd.DataFrame(matrix, index=index, columns=columns)


def make_predictions(
    test_bundle: dict,
    models,
    gate_strengths: list[float],
) -> tuple[pd.DataFrame, dict[float, pd.DataFrame], pd.DataFrame]:
    candidates = test_bundle["candidates"].copy()
    dataset = test_bundle["dataset"]
    x = candidates[FEATURE_COLUMNS].to_numpy(float)
    abundance_model, positive_model, classifier = models

    quantitative = np.clip(
        candidates["base_target"].to_numpy(float) + abundance_model.predict(x),
        0.0,
        None,
    )
    probability = classifier.predict_proba(x)[:, 1]
    positive_abundance = np.maximum(positive_model.predict(x), 0.0)
    expected_positive = probability * positive_abundance
    q_matrix = candidate_values_to_matrix(
        candidates,
        quantitative,
        dataset["truth"].index,
        dataset["truth"].columns,
    )
    gated_matrices = {}
    for gate_strength in gate_strengths:
        fused = (
            (1.0 - gate_strength) * quantitative
            + gate_strength * expected_positive
        )
        gated_matrices[gate_strength] = candidate_values_to_matrix(
            candidates,
            fused,
            dataset["truth"].index,
            dataset["truth"].columns,
        )
        candidates[f"fused_target_{strength_label(gate_strength)}"] = fused
    candidates["quantitative_target"] = quantitative
    candidates["presence_probability"] = probability
    candidates["positive_abundance_prediction"] = positive_abundance
    return q_matrix, gated_matrices, candidates


def average_precision(y, score):
    y = np.asarray(y, dtype=int)
    score = np.asarray(score, dtype=float)
    if y.sum() == 0:
        return np.nan
    order = np.argsort(-score, kind="mergesort")
    y, score = y[order], score[order]
    tp, fp = np.cumsum(y), np.cumsum(1 - y)
    ends = np.r_[score[1:] != score[:-1], True]
    precision = tp[ends] / (tp[ends] + fp[ends])
    recall = tp[ends] / y.sum()
    return float(np.sum(np.diff(np.r_[0.0, recall]) * precision))


def roc_auc(y, score):
    y = np.asarray(y, dtype=int)
    score = np.asarray(score, dtype=float)
    pos, neg = score[y == 1], score[y == 0]
    if not len(pos) or not len(neg):
        return np.nan
    delta = pos[:, None] - neg[None, :]
    return float(np.mean(delta > 0) + 0.5 * np.mean(delta == 0))


def js_rows(truth, prediction):
    midpoint = 0.5 * (truth + prediction)
    kl_t = np.sum(
        np.where(
            truth > 0, truth * np.log((truth + EPS) / (midpoint + EPS)), 0
        ),
        axis=1,
    )
    kl_p = np.sum(
        np.where(
            prediction > 0,
            prediction * np.log((prediction + EPS) / (midpoint + EPS)),
            0,
        ),
        axis=1,
    )
    return 0.5 * (kl_t + kl_p)


def evaluate(dataset: dict, prediction: pd.DataFrame, method: str) -> dict:
    truth = dataset["truth"].to_numpy(float)
    counts = dataset["counts"].to_numpy(float)
    pred = prediction.loc[
        dataset["truth"].index, dataset["truth"].columns
    ].to_numpy(float)
    error = pred - truth
    singleton = counts == 1
    zero = counts == 0
    mask = singleton | zero
    y = singleton[mask].astype(int)
    score = pred[mask]
    return {
        "held_out_fov": dataset["fov"],
        "method": method,
        "n_spots": int(truth.shape[0]),
        "matrix_RMSE": float(np.sqrt(np.mean(error**2))),
        "matrix_MAE": float(np.mean(np.abs(error))),
        "mean_spot_JSD": float(np.mean(js_rows(truth, pred))),
        "singleton_n": int(singleton.sum()),
        "singleton_RMSE": float(np.sqrt(np.mean(error[singleton] ** 2))),
        "singleton_MAE": float(np.mean(np.abs(error[singleton]))),
        "zero_prediction_mean": float(np.mean(pred[zero])),
        "singleton_vs_zero_AUPRC": average_precision(y, score),
        "singleton_vs_zero_AUROC": roc_auc(y, score),
    }


def validate_output(prediction: pd.DataFrame, truth: pd.DataFrame):
    if prediction.shape != truth.shape:
        raise ValueError(f"Output shape {prediction.shape} != truth {truth.shape}")
    if not prediction.index.equals(truth.index):
        raise ValueError("Output spot order mismatch.")
    if not prediction.columns.equals(truth.columns):
        raise ValueError("Output cell-type order mismatch.")
    values = prediction.to_numpy()
    if not np.isfinite(values).all() or (values < -1e-12).any():
        raise ValueError("Output contains invalid values.")
    if not np.allclose(values.sum(axis=1), 1.0, atol=1e-8):
        raise ValueError("Output rows do not sum to one.")


def main():
    args = parse_args()
    gate_strengths = parse_gate_strengths(args.gate_strengths)
    root = Path(args.benchmark_root)
    folds = sorted(
        root.glob("held_out_FOV*"),
        key=lambda p: int(p.name.replace("held_out_FOV", "")),
    )
    if len(folds) < 3:
        raise ValueError(f"Expected at least 3 FOV folds, found {len(folds)}.")

    print("=" * 88)
    print("Loading five seqFISH+ held-out-FOV datasets")
    print("=" * 88)
    datasets = [load_fold(fold) for fold in folds]
    cell_types = datasets[0]["truth"].columns
    genes = datasets[0]["expression"].columns
    for d in datasets:
        if not d["truth"].columns.equals(cell_types):
            raise ValueError(f"Cell-type columns differ in {d['fold'].name}.")
        if not d["expression"].columns.equals(genes):
            raise ValueError(f"Expression genes differ in {d['fold'].name}.")

    out_root = root / "batch_runs" / "CARR_lite_V2_sensitivity_ablation"
    out_root.mkdir(parents=True, exist_ok=True)
    metric_rows, audit_rows = [], []
    started = time.time()

    for outer_i, test in enumerate(datasets):
        fov = test["fov"]
        print(f"\n[{outer_i + 1}/{len(datasets)}] held_out_FOV{fov}", flush=True)
        fold_out = out_root / f"held_out_FOV{fov}"
        fold_out.mkdir(exist_ok=True)
        # Test features use only the official outer-fold reference.
        test_profiles = reference_profiles(
            test["ref_counts"], test["ref_labels"], genes, cell_types
        )
        test_bundle = build_candidates(
            test, test_profiles, args.confusion_k, args.marker_k
        )

        train_frames = []
        for train in datasets:
            if train["fov"] == fov:
                continue
            nested_counts, nested_labels = nested_reference(train, test)
            nested_types = pd.Index(pd.unique(nested_labels.astype(str)))
            missing_types = cell_types.difference(nested_types)
            if len(missing_types):
                print(
                    f"  skip training FOV{train['fov']}: nested reference lacks "
                    f"{missing_types.tolist()}",
                    flush=True,
                )
                audit_rows.append(
                    {
                        "held_out_fov": fov,
                        "training_fov": train["fov"],
                        "status": "skipped_missing_nested_reference_types",
                        "missing_cell_types": "|".join(missing_types),
                        "n_nested_reference_cells": len(nested_counts),
                        "outer_target_cells_in_nested_reference": 0,
                        "training_target_cells_in_nested_reference": 0,
                        "n_candidate_records": 0,
                        "n_presence_positive": 0,
                        "n_singleton_positive": 0,
                    }
                )
                continue
            profiles = reference_profiles(
                nested_counts, nested_labels, genes, cell_types
            )
            bundle = build_candidates(
                train, profiles, args.confusion_k, args.marker_k
            )
            frame = bundle["candidates"].copy()
            frame["training_fov"] = train["fov"]
            train_frames.append(frame)
            audit_rows.append(
                {
                    "held_out_fov": fov,
                    "training_fov": train["fov"],
                    "status": "used",
                    "missing_cell_types": "",
                    "n_nested_reference_cells": len(nested_counts),
                    "outer_target_cells_in_nested_reference": 0,
                    "training_target_cells_in_nested_reference": 0,
                    "n_candidate_records": len(frame),
                    "n_presence_positive": int(frame["presence"].sum()),
                    "n_singleton_positive": int(frame["singleton"].sum()),
                }
            )
        if not train_frames:
            raise ValueError(
                f"No valid inner training FOV remains for held_out_FOV{fov}; "
                "every nested reference lacks at least one required cell type."
            )
        train_candidates = pd.concat(train_frames, ignore_index=True)
        models = fit_models(train_candidates, args.seed + fov * 10)
        q_pred, gated_predictions, candidate_audit = make_predictions(
            test_bundle, models, gate_strengths
        )
        validate_output(q_pred, test["truth"])
        for prediction in gated_predictions.values():
            validate_output(prediction, test["truth"])

        q_path = fold_out / "CARR_lite_V2_AbundanceOnly.csv"
        q_pred.to_csv(q_path)
        for strength, prediction in gated_predictions.items():
            prediction.to_csv(
                fold_out
                / f"CARR_lite_V2_HGBC_{strength_label(strength)}.csv"
            )
        candidate_audit.to_csv(
            fold_out / "candidate_predictions_and_features.csv", index=False
        )

        fold_metrics = [
            evaluate(test, test["prediction"], "Tangram"),
            evaluate(test, q_pred, "V2_AbundanceOnly"),
        ]
        fold_metrics.extend(
            evaluate(
                test,
                gated_predictions[strength],
                f"V2_HGBC_Gate_{strength_label(strength)}",
            )
            for strength in gate_strengths
        )
        metric_rows.extend(fold_metrics)
        by_method = {m["method"]: m for m in fold_metrics}
        base = by_method["Tangram"]
        print(
            "  Tangram RMSE={:.6f}, singleton_RMSE={:.6f}, AUPRC={:.6f}".format(
                base["matrix_RMSE"],
                base["singleton_RMSE"],
                base["singleton_vs_zero_AUPRC"],
            )
        )
        for strength in gate_strengths:
            label = strength_label(strength)
            gated = by_method[f"V2_HGBC_Gate_{label}"]
            print(
                "  V2 {} RMSE={:.6f}, singleton_RMSE={:.6f}, "
                "AUPRC={:.6f}".format(
                    label,
                    gated["matrix_RMSE"],
                    gated["singleton_RMSE"],
                    gated["singleton_vs_zero_AUPRC"],
                )
            )

    metrics = pd.DataFrame(metric_rows)
    metrics.to_csv(
        out_root / "CARR_lite_V2_sensitivity_metrics_by_fold.csv", index=False
    )
    pd.DataFrame(audit_rows).to_csv(
        out_root / "nested_reference_leakage_audit.csv", index=False
    )
    aggregate = (
        metrics.groupby("method", as_index=False)
        .agg(
            n_folds=("held_out_fov", "count"),
            matrix_RMSE_mean=("matrix_RMSE", "mean"),
            matrix_RMSE_sd=("matrix_RMSE", "std"),
            singleton_RMSE_mean=("singleton_RMSE", "mean"),
            singleton_RMSE_sd=("singleton_RMSE", "std"),
            singleton_AUPRC_mean=("singleton_vs_zero_AUPRC", "mean"),
            singleton_AUROC_mean=("singleton_vs_zero_AUROC", "mean"),
            mean_spot_JSD_mean=("mean_spot_JSD", "mean"),
        )
    )
    baseline = aggregate.loc[
        aggregate["method"] == "Tangram", "matrix_RMSE_mean"
    ].iloc[0]
    baseline_singleton = aggregate.loc[
        aggregate["method"] == "Tangram", "singleton_RMSE_mean"
    ].iloc[0]
    aggregate["matrix_RMSE_change_vs_Tangram_pct"] = (
        (aggregate["matrix_RMSE_mean"] - baseline) / baseline * 100.0
    )
    aggregate["singleton_RMSE_change_vs_Tangram_pct"] = (
        (aggregate["singleton_RMSE_mean"] - baseline_singleton)
        / baseline_singleton
        * 100.0
    )
    aggregate.to_csv(
        out_root / "CARR_lite_V2_sensitivity_aggregate_summary.csv", index=False
    )
    comparison_rows = []
    baseline_by_fold = metrics.loc[
        metrics["method"] == "Tangram"
    ].set_index("held_out_fov")
    for method in metrics["method"].drop_duplicates():
        if method == "Tangram":
            continue
        current = metrics.loc[metrics["method"] == method].set_index(
            "held_out_fov"
        )
        common_fovs = baseline_by_fold.index.intersection(current.index)
        row = {"method": method, "n_paired_folds": len(common_fovs)}
        for metric, lower_is_better in [
            ("matrix_RMSE", True),
            ("singleton_RMSE", True),
            ("singleton_vs_zero_AUPRC", False),
            ("singleton_vs_zero_AUROC", False),
            ("mean_spot_JSD", True),
        ]:
            delta = (
                current.loc[common_fovs, metric]
                - baseline_by_fold.loc[common_fovs, metric]
            )
            improvement = -delta if lower_is_better else delta
            row[f"{metric}_mean_improvement"] = float(improvement.mean())
            row[f"{metric}_improved_folds"] = int((improvement > 0).sum())
        comparison_rows.append(row)
    comparison = pd.DataFrame(comparison_rows)
    comparison.to_csv(
        out_root / "CARR_lite_V2_paired_improvement_counts.csv", index=False
    )
    config = {
        **vars(args),
        "parsed_gate_strengths": gate_strengths,
        "primary_model_fixed_before_sensitivity_analysis": "V2_HGBC_Gate_a50",
        "design": "outer held-out FOV; nested train-reference excludes outer and train FOV",
        "candidate_unit": "spot x cell_type",
        "n_folds": len(datasets),
        "n_cell_types": len(cell_types),
        "n_spots_total": int(sum(len(d["truth"]) for d in datasets)),
        "elapsed_seconds": time.time() - started,
    }
    with (out_root / "run_config_and_summary.json").open(
        "w", encoding="utf-8"
    ) as handle:
        json.dump(config, handle, ensure_ascii=False, indent=2)

    print("\n" + "=" * 88)
    print("FINISHED")
    print("=" * 88)
    print(aggregate.to_string(index=False))
    print("\nPaired improvement counts versus Tangram")
    print(comparison.to_string(index=False))
    print(f"\nOutput: {out_root}")


if __name__ == "__main__":
    main()
