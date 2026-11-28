#!/usr/bin/env python
"""Build a leakage-free seqFISH+ rare-cell deconvolution benchmark.

The reference cells and the cells used to estimate pseudo-spot expression are
stratified, mutually exclusive partitions.  Rare-cell abundance and sequencing
depth are controlled independently.

Compatible with Python 3.7+, NumPy and pandas.
"""

from __future__ import print_function

import argparse
import json
import math
import os
import shutil

import numpy as np
import pandas as pd


DEFAULT_SOURCE = r"D:\Research\STdeconv_benchmark\data\seqFISH_PLUS_CaiGroup\sourcedata"
DEFAULT_ANNOT = r"D:\Research\STdeconv_benchmark\data\seqFISH_PLUS_CaiGroup\celltype_annotations"
DEFAULT_OUT = r"D:\Research\STdeconv_benchmark\data\groundtruth\seqfishplus_rarecell_noleak_v1"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source_dir", default=DEFAULT_SOURCE)
    parser.add_argument("--annotation_dir", default=DEFAULT_ANNOT)
    parser.add_argument("--out_dir", default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=20260720)
    parser.add_argument("--reference_fraction", type=float, default=0.70)
    parser.add_argument("--n_spots", type=int, default=2160)
    parser.add_argument("--virtual_cells_per_spot", type=int, default=200)
    parser.add_argument("--target_umi", type=int, default=20000)
    parser.add_argument("--background_types", type=int, default=5)
    parser.add_argument("--target_types", nargs="+", default=["L11", "L18", "L19"])
    parser.add_argument(
        "--rare_levels", nargs="+", type=float,
        default=[0.0, 0.005, 0.01, 0.03, 0.05, 0.10],
    )
    parser.add_argument(
        "--depth_fractions", nargs="+", type=float,
        default=[1.0, 0.5, 0.25, 0.10],
    )
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def label_from_louvain(value):
    try:
        return "L" + str(int(float(value)))
    except (TypeError, ValueError):
        return str(value)


def make_cell_uids(centroids):
    return (
        "FOV" + centroids["Field of View"].astype(int).astype(str)
        + "_C" + centroids["Cell ID"].astype(int).astype(str)
    )


def depth_name(fraction):
    return "depth_{:03d}".format(int(round(100.0 * fraction)))


def validate_args(args):
    if not 0.0 < args.reference_fraction < 1.0:
        raise ValueError("--reference_fraction must be between 0 and 1.")
    if args.n_spots < 1 or args.virtual_cells_per_spot < 1 or args.target_umi < 1:
        raise ValueError("n_spots, virtual_cells_per_spot and target_umi must be positive.")
    if args.background_types < 1:
        raise ValueError("--background_types must be positive.")
    if len(set(args.target_types)) != len(args.target_types):
        raise ValueError("--target_types contains duplicates.")
    if not args.rare_levels or any(x < 0.0 or x >= 1.0 for x in args.rare_levels):
        raise ValueError("Every rare level must be in [0, 1).")
    if any(x <= 0.0 or x > 1.0 for x in args.depth_fractions):
        raise ValueError("Every depth fraction must be in (0, 1].")
    for level in args.rare_levels:
        cells = level * args.virtual_cells_per_spot
        if not np.isclose(cells, round(cells), atol=1e-9):
            raise ValueError(
                "Rare level {} cannot be represented by {} virtual cells. "
                "Choose a compatible --virtual_cells_per_spot.".format(
                    level, args.virtual_cells_per_spot
                )
            )


def load_source(args):
    counts_path = os.path.join(args.source_dir, "cortex_svz_counts.csv")
    centroids_path = os.path.join(args.source_dir, "cortex_svz_cellcentroids.csv")
    annotation_path = os.path.join(
        args.annotation_dir, "cortex_svz_cell_type_annotations.csv"
    )
    for path in (counts_path, centroids_path, annotation_path):
        if not os.path.isfile(path):
            raise FileNotFoundError(path)

    counts = pd.read_csv(counts_path, low_memory=False)
    centroids = pd.read_csv(centroids_path, low_memory=False)
    annotation = pd.read_csv(annotation_path, low_memory=False)

    required_centroid = ["Field of View", "Cell ID", "X", "Y"]
    missing = [x for x in required_centroid if x not in centroids.columns]
    if missing:
        raise ValueError("Centroid columns missing: {}".format(missing))
    if "louvain" not in annotation.columns:
        raise ValueError("Annotation file must contain a 'louvain' column.")
    if not (len(counts) == len(centroids) == len(annotation)):
        raise ValueError(
            "Row counts differ: counts={}, centroids={}, annotations={}. "
            "Refusing silent truncation.".format(
                len(counts), len(centroids), len(annotation)
            )
        )

    first = str(counts.columns[0]).lower()
    if first in ("unnamed: 0", "index", "cell_id", "cell", "cell_uid"):
        counts = counts.drop(columns=[counts.columns[0]])
    counts = counts.apply(pd.to_numeric, errors="coerce")
    if counts.isna().any().any():
        raise ValueError("Expression matrix contains non-numeric or missing values.")
    if (counts.values < 0).any():
        raise ValueError("Expression matrix contains negative values.")

    cell_uids = make_cell_uids(centroids)
    if cell_uids.duplicated().any():
        examples = cell_uids[cell_uids.duplicated()].head().tolist()
        raise ValueError("Duplicate cell IDs detected: {}".format(examples))

    counts.index = cell_uids
    counts.index.name = "cell_uid"
    metadata = centroids.copy()
    metadata.index = cell_uids
    metadata.index.name = "cell_uid"
    metadata["cell_type"] = annotation["louvain"].map(label_from_louvain).values
    return counts, metadata, {
        "counts_path": counts_path,
        "centroids_path": centroids_path,
        "annotation_path": annotation_path,
    }


def stratified_split(metadata, reference_fraction, rng):
    reference_ids = []
    test_ids = []
    records = []
    for cell_type in sorted(metadata["cell_type"].unique()):
        ids = metadata.index[metadata["cell_type"] == cell_type].to_numpy().copy()
        rng.shuffle(ids)
        if len(ids) < 4:
            raise ValueError(
                "Cell type {} has only {} cells; at least 4 are required.".format(
                    cell_type, len(ids)
                )
            )
        n_reference = int(round(len(ids) * reference_fraction))
        n_reference = min(max(n_reference, 2), len(ids) - 2)
        ref = ids[:n_reference].tolist()
        test = ids[n_reference:].tolist()
        reference_ids.extend(ref)
        test_ids.extend(test)
        records.append({
            "cell_type": cell_type,
            "n_total": len(ids),
            "n_reference": len(ref),
            "n_test": len(test),
        })
    overlap = set(reference_ids).intersection(test_ids)
    if overlap:
        raise AssertionError("Reference/test leakage: {} cells".format(len(overlap)))
    return reference_ids, test_ids, pd.DataFrame(records)


def make_test_profiles(counts, metadata, test_ids, cell_types):
    test_counts = counts.loc[test_ids]
    test_meta = metadata.loc[test_ids]
    library = test_counts.sum(axis=1).to_numpy(dtype=np.float64)
    if (library <= 0).any():
        bad = test_counts.index[library <= 0].tolist()[:5]
        raise ValueError("Zero-library test cells found: {}".format(bad))
    normalized = test_counts.to_numpy(dtype=np.float64) / library[:, None]
    profiles = np.zeros((len(cell_types), counts.shape[1]), dtype=np.float64)
    for i, cell_type in enumerate(cell_types):
        mask = (test_meta["cell_type"].to_numpy() == cell_type)
        if not mask.any():
            raise ValueError("No test cells for {}".format(cell_type))
        profiles[i] = normalized[mask].mean(axis=0)
        total = profiles[i].sum()
        if total <= 0:
            raise ValueError("Zero expression profile for {}".format(cell_type))
        profiles[i] /= total
    return profiles


def build_compositions(args, cell_types, rng):
    cell_to_index = {x: i for i, x in enumerate(cell_types)}
    missing = [x for x in args.target_types if x not in cell_to_index]
    if missing:
        raise ValueError("Target types absent from data: {}".format(missing))
    conditions = [(t, x) for t in args.target_types for x in args.rare_levels]
    if args.n_spots < len(conditions):
        raise ValueError("n_spots must be at least the number of target/level conditions.")

    proportions = np.zeros((args.n_spots, len(cell_types)), dtype=np.float64)
    virtual_counts = np.zeros_like(proportions, dtype=np.int64)
    metadata_rows = []
    for spot_i in range(args.n_spots):
        target_type, level = conditions[spot_i % len(conditions)]
        target_i = cell_to_index[target_type]
        n_target = int(round(level * args.virtual_cells_per_spot))
        n_background = args.virtual_cells_per_spot - n_target
        candidates = [i for i in range(len(cell_types)) if i != target_i]
        k = min(args.background_types, len(candidates), n_background)
        chosen = rng.choice(candidates, size=k, replace=False)
        weights = rng.dirichlet(np.ones(k, dtype=np.float64))
        allocated = rng.multinomial(n_background, weights)
        virtual_counts[spot_i, chosen] = allocated
        virtual_counts[spot_i, target_i] = n_target
        proportions[spot_i] = (
            virtual_counts[spot_i].astype(np.float64)
            / float(args.virtual_cells_per_spot)
        )
        metadata_rows.append({
            "spot_id": "spot_{:05d}".format(spot_i + 1),
            "target_cell_type": target_type,
            "target_abundance": level,
            "target_virtual_cells": n_target,
            "is_rare_le_3pct": bool(level > 0.0 and level <= 0.03),
            "is_negative": bool(level == 0.0),
        })
    return proportions, virtual_counts, pd.DataFrame(metadata_rows).set_index("spot_id")


def build_expression(proportions, profiles, target_umi, rng):
    result = np.zeros((proportions.shape[0], profiles.shape[1]), dtype=np.int64)
    for i in range(proportions.shape[0]):
        probability = np.dot(proportions[i], profiles)
        probability = np.maximum(probability, 0.0)
        total = probability.sum()
        if total <= 0:
            raise ValueError("Pseudo-spot {} has a zero expression profile.".format(i))
        result[i] = rng.multinomial(target_umi, probability / total)
        if (i + 1) % 200 == 0 or i + 1 == proportions.shape[0]:
            print("  generated {}/{} spots".format(i + 1, proportions.shape[0]))
    return result


def save_outputs(args, counts, metadata, source_paths, reference_ids, test_ids,
                 split_summary, cell_types, proportions, virtual_counts,
                 spot_metadata, expression_full, rng):
    if os.path.exists(args.out_dir):
        if not args.overwrite:
            raise FileExistsError(
                "Output directory exists: {}. Use --overwrite to replace it.".format(
                    args.out_dir
                )
            )
        shutil.rmtree(args.out_dir)
    os.makedirs(args.out_dir)

    spot_ids = spot_metadata.index
    genes = counts.columns
    reference_counts = counts.loc[reference_ids].copy()
    reference_labels = metadata.loc[reference_ids, ["cell_type"]].copy()
    reference_counts.to_csv(os.path.join(args.out_dir, "sc_reference_counts.csv"))
    reference_labels.to_csv(os.path.join(args.out_dir, "sc_reference_labels.csv"))

    split_manifest = metadata[["cell_type"]].copy()
    split_manifest["split"] = "test"
    split_manifest.loc[reference_ids, "split"] = "reference"
    split_manifest.to_csv(os.path.join(args.out_dir, "cell_split_manifest.csv"))
    split_summary.to_csv(os.path.join(args.out_dir, "cell_split_summary.csv"), index=False)

    truth = pd.DataFrame(proportions, index=spot_ids, columns=cell_types)
    truth.index.name = "spot_id"
    truth_counts = pd.DataFrame(virtual_counts, index=spot_ids, columns=cell_types)
    truth_counts.index.name = "spot_id"
    truth.to_csv(os.path.join(args.out_dir, "pseudo_spot_ground_truth.csv"))
    truth_counts.to_csv(os.path.join(args.out_dir, "pseudo_spot_ground_truth_counts.csv"))

    n_cols = int(math.ceil(math.sqrt(args.n_spots)))
    locations = pd.DataFrame({
        "x": np.arange(args.n_spots) % n_cols,
        "y": np.arange(args.n_spots) // n_cols,
    }, index=spot_ids)
    locations.index.name = "spot_id"
    locations.to_csv(os.path.join(args.out_dir, "pseudo_spot_locations.csv"))
    spot_metadata.to_csv(os.path.join(args.out_dir, "spot_metadata.csv"))

    depth_files = {}
    for fraction in args.depth_fractions:
        name = depth_name(fraction)
        if np.isclose(fraction, 1.0):
            depth_expression = expression_full
        else:
            # NumPy 1.21 on Windows cannot safely cast an int64 array to the
            # C-long/int32 input expected by RandomState.binomial.
            depth_expression = rng.binomial(
                expression_full.astype(np.int32, copy=False), fraction
            ).astype(np.int64)
        path = os.path.join(args.out_dir, "pseudo_spot_expression_{}.csv".format(name))
        pd.DataFrame(depth_expression, index=spot_ids, columns=genes).to_csv(path)
        depth_files[name] = os.path.basename(path)
        if np.isclose(fraction, 1.0):
            canonical = os.path.join(args.out_dir, "pseudo_spot_expression.csv")
            pd.DataFrame(depth_expression, index=spot_ids, columns=genes).to_csv(canonical)

    reference_set = set(reference_ids)
    test_set = set(test_ids)
    audit = {
        "seed": args.seed,
        "source_files": source_paths,
        "n_source_cells": int(len(counts)),
        "n_reference_cells": int(len(reference_ids)),
        "n_test_cells": int(len(test_ids)),
        "reference_test_overlap": int(len(reference_set.intersection(test_set))),
        "all_source_cells_accounted_for": bool(
            reference_set.union(test_set) == set(counts.index)
        ),
        "n_genes": int(counts.shape[1]),
        "n_cell_types": int(len(cell_types)),
        "n_spots": int(args.n_spots),
        "target_types": args.target_types,
        "rare_levels": args.rare_levels,
        "virtual_cells_per_spot": int(args.virtual_cells_per_spot),
        "target_umi_at_depth_100": int(args.target_umi),
        "depth_fractions": args.depth_fractions,
        "depth_expression_files": depth_files,
        "pseudo_spot_coordinates_are_synthetic": True,
        "expression_model": (
            "Multinomial sampling from mixtures of held-out test-cell mean "
            "library-normalized profiles"
        ),
    }
    with open(os.path.join(args.out_dir, "build_config_and_audit.json"), "w") as handle:
        json.dump(audit, handle, indent=2)

    if audit["reference_test_overlap"] != 0:
        raise AssertionError("Leakage audit failed.")
    if not np.allclose(truth.sum(axis=1).values, 1.0):
        raise AssertionError("Ground-truth rows do not sum to one.")
    if not np.all(truth_counts.sum(axis=1).values == args.virtual_cells_per_spot):
        raise AssertionError("Virtual-cell counts are inconsistent.")
    return audit


def main():
    args = parse_args()
    validate_args(args)
    rng = np.random.RandomState(args.seed)

    print("[1/6] Loading and validating source data")
    counts, metadata, source_paths = load_source(args)
    print("  cells={}, genes={}, cell types={}".format(
        len(counts), counts.shape[1], metadata["cell_type"].nunique()
    ))

    print("[2/6] Creating stratified, mutually exclusive cell partitions")
    reference_ids, test_ids, split_summary = stratified_split(
        metadata, args.reference_fraction, rng
    )
    print(split_summary.to_string(index=False))

    cell_types = sorted(metadata["cell_type"].unique().tolist())
    print("[3/6] Estimating expression profiles from test cells only")
    profiles = make_test_profiles(counts, metadata, test_ids, cell_types)

    print("[4/6] Building controlled rare-cell compositions")
    proportions, virtual_counts, spot_metadata = build_compositions(
        args, cell_types, rng
    )

    print("[5/6] Sampling full-depth pseudo-spot counts")
    expression_full = build_expression(proportions, profiles, args.target_umi, rng)

    print("[6/6] Saving benchmark and low-depth stress tests")
    audit = save_outputs(
        args, counts, metadata, source_paths, reference_ids, test_ids,
        split_summary, cell_types, proportions, virtual_counts, spot_metadata,
        expression_full, rng,
    )
    print(json.dumps(audit, indent=2))
    print("DONE: {}".format(args.out_dir))


if __name__ == "__main__":
    main()