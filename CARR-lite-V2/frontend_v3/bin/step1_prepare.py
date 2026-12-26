#!/usr/bin/env python3
"""Split the reference, simulate training spots, and store tensors for mapping.

There is no argument for ground truth: this step cannot see it.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np

from carrfe import common


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ref-counts", required=True)
    p.add_argument("--ref-labels", required=True)
    p.add_argument("--expression", required=True)
    p.add_argument("--targets", required=True, help="Declared rare types, comma separated")
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--generator-fraction", type=float, default=0.40)
    p.add_argument("--n-train-spots", type=int, default=0, help="0 = same as test spots")
    p.add_argument("--out-dir", required=True)
    a = p.parse_args()

    ref, labels, spots = common.load_inputs(a.ref_counts, a.ref_labels, a.expression)
    targets = [t.strip() for t in a.targets.split(",") if t.strip()]
    absent = sorted(set(targets) - set(labels))
    if absent or len(set(targets)) != len(targets):
        raise ValueError("Targets absent from the reference or repeated: {}".format(absent or targets))
    is_generator = common.split_reference(labels, a.generator_fraction, a.seed)
    generator, mapper = labels.index[is_generator], labels.index[~is_generator]
    if set(generator) & set(mapper):
        raise AssertionError("Generator and mapping cells overlap")
    if set(ref.index) & set(spots.index):
        raise ValueError("Reference cells and spots share identifiers")
    types = sorted(labels.loc[mapper].unique())
    library = spots.to_numpy(np.float64).sum(axis=1)
    if library.min() <= 0:
        raise ValueError("Empty spots found")
    n_train = a.n_train_spots or len(spots)
    train_counts, train_truth, assigned = common.simulate_training_spots(
        ref.loc[generator].to_numpy(np.float64), labels.loc[generator], types, targets,
        np.rint(library), n_train, a.seed + 1)

    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out / "prepared.npz",
        mapper_counts=ref.loc[mapper].to_numpy(np.float32),
        mapper_labels=labels.loc[mapper].to_numpy(str),
        test_counts=spots.to_numpy(np.float32), train_counts=train_counts,
        genes=np.asarray(ref.columns, str), types=np.asarray(types, str),
        targets=np.asarray(targets, str), spot_ids=np.asarray(spots.index, str),
        library_size=float(np.median(library)), seed=a.seed)
    train_truth.to_csv(out / "train_truth.csv")
    common.write_json(out / "prepare_audit.json", {
        "inputs_sha256": {Path(f).name: common.sha256(f)
                          for f in (a.ref_counts, a.ref_labels, a.expression)},
        "ground_truth_read": False, "seed": a.seed, "targets": targets,
        "n_generator_cells": len(generator), "n_mapping_cells": len(mapper),
        "generator_mapping_overlap": 0, "n_genes": ref.shape[1],
        "n_test_spots": len(spots), "n_train_spots": n_train,
        "median_library_size": float(np.median(library)),
        "generator_cells_per_target": {t: int((labels.loc[generator] == t).sum()) for t in targets},
        "mapping_cells_per_target": {t: int((labels.loc[mapper] == t).sum()) for t in targets},
    })
    print("prepared: {} mapping cells, {} generator cells, {} training spots".format(
        len(mapper), len(generator), n_train))


if __name__ == "__main__":
    main()
