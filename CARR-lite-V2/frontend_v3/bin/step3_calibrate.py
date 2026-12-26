#!/usr/bin/env python3
"""Train CARR separately for each arm on simulated spots, then correct the test.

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

    z = np.load(Path(a.prepared) / "prepared.npz", allow_pickle=False)
    truth = common.read_matrix(Path(a.prepared) / "train_truth.csv")
    types, targets, seed = list(z["types"]), list(z["targets"]), int(z["seed"])
    truth = truth.loc[:, types]
    profiles = pd.DataFrame(
        common.type_profiles(z["mapper_counts"], z["mapper_labels"], types),
        index=types, columns=z["genes"])
    out, mapped = Path(a.out_dir), Path(a.mapped)
    arms = [k for k in common.read_json(mapped / "map_summary.json")["arms"]]

    def run(name, folder, blind):
        base = {role: common.read_matrix(folder / "base_{}.csv".format(role)).loc[:, types]
                for role in ("train", "test")}
        if list(base["train"].index) != list(truth.index):
            raise ValueError("Training spots are out of order")
        feature = {}
        for role in ("train", "test"):
            feature[role], definitions = backend.build_features(
                base[role].to_numpy(), z["{}_counts".format(role)], profiles, targets)
            if blind:
                feature[role][FRONT_END_FEATURES] = 0.0
        models = backend.fit(feature["train"], truth, seed)
        table = backend.predict(feature["test"], models)
        folder_out = out / name
        folder_out.mkdir(parents=True, exist_ok=True)
        index = base["test"].index
        if not blind:
            base["test"].to_csv(folder_out / "Base.csv")
        for column, label in (("AbundanceOnly", "AbundanceOnly"), ("Gate", "CARR")):
            corrected = backend.transfer(base["test"].to_numpy(), definitions, types, table, column)
            pd.DataFrame(corrected, index=index, columns=types).to_csv(folder_out / (label + ".csv"))
        table.assign(spot=index.to_numpy()[table["spot"].to_numpy()]).to_csv(
            folder_out / "target_table.csv", index=False)
        print("calibrated", name, flush=True)
        return definitions

    for arm in arms:
        definitions = run(arm, mapped / arm, blind=False)
    if "A" in arms:
        run("NoTangram", mapped / "A", blind=True)
    common.write_json(out / "calibration_audit.json", {
        "carr_source_sha256": backend.VENDOR_SHA256, "gate": backend.GATE,
        "features": backend.FEATURES, "known_depth_used": False,
        "ground_truth_read": False,
        "confusion_sets": {t: definitions[types.index(t)]["confusion_types"] for t in targets},
    })


if __name__ == "__main__":
    main()
