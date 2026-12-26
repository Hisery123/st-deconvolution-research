#!/usr/bin/env python3
"""Train CARR separately for each arm on simulated spots, then correct the test.

With several folds, one calibrator per arm is trained on the pooled folds, each
fold's test map is corrected, and the corrected maps are averaged.

The calibrator of an arm only sees predictions of that same arm.  ``NoTangram``
is a control: the same learners without any feature that depends on the front
end.  If it matches an arm, the front end adds nothing to the rare-type output.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import pandas as pd

from carrfe import backend, common

FRONT_END_FEATURES = ["base_target", "base_confusion_sum", "base_confusion_max",
                      "base_target_minus_confmax", "base_target_share_local",
                      "residual_projection", "residual_marker_mean"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prepared", required=True)
    p.add_argument("--mapped", required=True, help="Directory written by step 2")
    p.add_argument("--out-dir", required=True)
    a = p.parse_args()
    if common.sha256(backend.VENDOR) != backend.VENDOR_SHA256:
        raise ValueError("The archived CARR source was modified")

    prepared, mapped, out = Path(a.prepared), Path(a.mapped), Path(a.out_dir)
    folds = []
    for folder in sorted(prepared.glob("fold_*")):
        z = np.load(folder / "prepared.npz", allow_pickle=False)
        types = list(z["types"])
        folds.append({
            "name": folder.name, "counts": {k: z[k + "_counts"] for k in ("train", "test")},
            "truth": common.read_matrix(folder / "train_truth.csv").loc[:, types],
            "profiles": pd.DataFrame(
                common.type_profiles(z["mapper_counts"], z["mapper_labels"], types),
                index=types, columns=z["genes"])})
        targets, seed = list(z["targets"]), int(z["seed"])
    if not folds:
        raise ValueError("No fold_* directory in {}".format(prepared))

    def run(name, arm, blind):
        """Pool the training rows of all folds, then average the corrected test maps."""
        training, tests = [], []
        for fold in folds:
            base = {}
            for role in ("train", "test"):
                base[role] = common.read_matrix(
                    mapped / fold["name"] / arm / "base_{}.csv".format(role)).loc[:, types]
            if list(base["train"].index) != list(fold["truth"].index):
                raise ValueError("Training spots are out of order")
            feature = {}
            for role in ("train", "test"):
                feature[role], definitions = backend.build_features(
                    base[role].to_numpy(), fold["counts"][role], fold["profiles"], targets)
                if blind:
                    feature[role][FRONT_END_FEATURES] = 0.0
            training.append(backend.training_table(feature["train"], fold["truth"]))
            tests.append((base["test"], feature["test"], definitions))
        models = backend.fit(pd.concat(training, ignore_index=True), seed)
        total, tables = {}, []
        for base, feature, definitions in tests:
            table = backend.predict(feature, models)
            values = {"Base": base.to_numpy()}
            for column, label in (("AbundanceOnly", "AbundanceOnly"), ("Gate", "CARR")):
                values[label] = backend.transfer(base.to_numpy(), definitions, types, table, column)
            for label, value in values.items():
                total[label] = total.get(label, 0.0) + value / len(tests)
            tables.append(table)
        folder_out = out / name
        folder_out.mkdir(parents=True, exist_ok=True)
        index = tests[0][0].index
        for label, value in total.items():
            if not (blind and label == "Base"):
                pd.DataFrame(value, index=index, columns=types).to_csv(folder_out / (label + ".csv"))
        table = pd.concat(tables).groupby(["target", "spot"], sort=False).mean().reset_index()
        table.assign(spot=index.to_numpy()[table["spot"].to_numpy()]).to_csv(
            folder_out / "target_table.csv", index=False)
        print("calibrated", name, flush=True)

    arms = common.read_json(mapped / "map_summary.json")["arms"]
    for arm in arms:
        run(arm, arm, blind=False)
    if "A" in arms:
        run("NoTangram", "A", blind=True)
    common.write_json(out / "calibration_audit.json", {
        "carr_source_sha256": backend.VENDOR_SHA256, "gate": backend.GATE,
        "features": backend.FEATURES, "folds": len(folds), "known_depth_used": False,
        "ground_truth_read": False,
        "confusion_sets": {t: backend.ORIGINAL.type_definitions(
            folds[0]["profiles"], backend.CONFUSION_K, backend.MARKER_K)[types.index(t)]["confusion_types"]
            for t in targets}})


if __name__ == "__main__":
    main()
