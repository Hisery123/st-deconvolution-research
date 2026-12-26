#!/usr/bin/env python3
"""Run every front-end arm on the training spots and on the test spots.

Genes, weights and all settings are identical for the two maps of one arm, so
the calibrator is trained on the same kind of prediction it will correct.
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import pandas as pd

from carrfe import common, genes, mapper


def nnls_proportions(profiles, spots):
    from scipy.optimize import nnls

    q, r = np.linalg.qr(profiles.T)
    y = common.normalize_rows(spots) @ q
    return common.normalize_rows(np.stack([nnls(r, row)[0] for row in y]))


def map_fold(prepared, arms, epochs, device, out):
    z = np.load(prepared / "prepared.npz", allow_pickle=False)
    types, labels, seed = list(z["types"]), z["mapper_labels"], int(z["seed"])
    counts = z["mapper_counts"].astype(np.float64)
    spots = {"train": z["train_counts"], "test": z["test_counts"]}
    allowed = (counts.sum(0) > 0) & (spots["train"].sum(0) > 0) & (spots["test"].sum(0) > 0)
    stat = genes.GeneStatistics(counts, labels, types, float(z["library_size"]))
    normalized = common.normalize_rows(counts) * 1e4
    share = stat.n / stat.n.sum()
    train_ids = ["train_{:05d}".format(i + 1) for i in range(len(spots["train"]))]
    ids = {"train": train_ids, "test": list(z["spot_ids"])}
    records = {}
    for name, arm in arms.items():
        mask, weight, info = genes.build(arm, stat, allowed, spots["test"])
        folder = out / name
        folder.mkdir(parents=True, exist_ok=True)
        record = dict(arm, n_genes=int(mask.sum()), selection=info, seconds={})
        for role, matrix in spots.items():
            started = time.time()
            if arm["mode"] == "nnls":
                proportion = nnls_proportions(stat.mean[:, mask], matrix[:, mask])
            elif arm["mode"] == "cells":
                # Raw counts for the density prior and G; library-normalised cells
                # so that one unit of mapped mass means one cell.
                mapping, _ = mapper.map_cells(
                    normalized[:, mask], matrix[:, mask], weight[mask],
                    lambda_g2=arm["lambda_g2"], epochs=epochs, seed=seed, device=device)
                proportion = mapper.cell_type_proportions(mapping, labels, types)
            elif arm["mode"] == "profiles":
                mapping, _ = mapper.map_cells(
                    stat.mean[:, mask] * 1e4, matrix[:, mask], weight[mask],
                    source_density=share, lambda_g2=arm["lambda_g2"],
                    epochs=epochs, seed=seed, device=device)
                proportion = common.normalize_rows((mapping * share[:, None]).T)
            else:
                raise ValueError("Unknown mode: {}".format(arm["mode"]))
            record["seconds"][role] = round(time.time() - started, 2)
            pd.DataFrame(proportion, index=ids[role], columns=types).to_csv(
                folder / "base_{}.csv".format(role))
        pd.DataFrame({"gene": z["genes"][mask], "weight": weight[mask]}).to_csv(
            folder / "genes.csv", index=False)
        records[name] = record
        print("{:8s} genes={:5d} seconds={}".format(name, record["n_genes"], record["seconds"]), flush=True)
    return records


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prepared", required=True, help="Directory written by step 1")
    p.add_argument("--arms", required=True, help="Arm configuration JSON")
    p.add_argument("--only", default="", help="Comma-separated subset of arms")
    p.add_argument("--epochs", type=int, default=500)
    p.add_argument("--device", default="auto")
    p.add_argument("--out-dir", required=True)
    a = p.parse_args()

    arms = common.read_json(a.arms)
    if a.only:
        arms = {k: arms[k] for k in a.only.split(",")}
    folds = sorted(Path(a.prepared).glob("fold_*"))
    if not folds:
        raise ValueError("No fold_* directory in {}".format(a.prepared))
    device = "cpu" if all(v["mode"] == "nnls" for v in arms.values()) else mapper.pick_device(a.device)
    summary = {"device": device, "epochs": a.epochs, "arms": list(arms), "folds": {}}
    for folder in folds:
        print(folder.name, flush=True)
        summary["folds"][folder.name] = map_fold(folder, arms, a.epochs, device, Path(a.out_dir) / folder.name)
    common.write_json(Path(a.out_dir) / "map_summary.json", summary)


if __name__ == "__main__":
    main()
