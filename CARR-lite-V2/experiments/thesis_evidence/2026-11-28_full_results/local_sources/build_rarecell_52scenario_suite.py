#!/usr/bin/env python
"""Build 13 rare-cell benchmark bases yielding 52 depth scenarios.

This driver calls build_seqfishplus_rarecell_noleak.py with a frozen discovery
grid. Each base contains four depth matrices (100%, 50%, 25%, 10%).
"""

from __future__ import print_function

import argparse
import csv
import json
import os
import subprocess
import sys
import time


DEFAULT_BUILDER = r"D:\Research\STdeconv_benchmark\data\groundtruth\build_seqfishplus_rarecell_noleak.py"
DEFAULT_ROOT = r"D:\Research\STdeconv_benchmark\data\groundtruth\rarecell_52scenario_suite"


BASE_CONFIGS = [
    # Stable/separable targets; vary mixture complexity.
    ("B01_stable_bg3",  ["L1", "L18", "L16"], 3, 0.70, 20260721),
    ("B02_stable_bg5",  ["L1", "L18", "L16"], 5, 0.70, 20260722),
    ("B03_stable_bg8",  ["L1", "L18", "L16"], 8, 0.70, 20260723),
    ("B04_stable_bg12", ["L1", "L18", "L16"], 12, 0.70, 20260724),
    # Moderately separable targets; vary reference availability.
    ("B05_medium_ref50", ["L2", "L10", "L20"], 5, 0.50, 20260725),
    ("B06_medium_ref70", ["L2", "L10", "L20"], 5, 0.70, 20260726),
    ("B07_medium_ref85", ["L2", "L10", "L20"], 5, 0.85, 20260727),
    # Confusable targets; vary mixture complexity.
    ("B08_confusable_bg3", ["L3", "L5", "L13"], 3, 0.70, 20260728),
    ("B09_confusable_bg5", ["L3", "L5", "L13"], 5, 0.70, 20260729),
    ("B10_confusable_bg8", ["L3", "L5", "L13"], 8, 0.70, 20260730),
    # Types with fewer reference cells; vary reference availability/complexity.
    ("B11_lowref_ref50", ["L18", "L19", "L23"], 5, 0.50, 20260731),
    ("B12_lowref_ref70", ["L18", "L19", "L23"], 5, 0.70, 20260801),
    ("B13_lowref_bg8",   ["L18", "L19", "L23"], 8, 0.70, 20260802),
]

DEPTHS = [
    ("depth_100", 1.00, "pseudo_spot_expression_depth_100.csv"),
    ("depth_050", 0.50, "pseudo_spot_expression_depth_050.csv"),
    ("depth_025", 0.25, "pseudo_spot_expression_depth_025.csv"),
    ("depth_010", 0.10, "pseudo_spot_expression_depth_010.csv"),
]


def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--builder", default=DEFAULT_BUILDER)
    p.add_argument("--suite_root", default=DEFAULT_ROOT)
    p.add_argument("--python", default=sys.executable)
    p.add_argument("--n_spots", type=int, default=1080)
    p.add_argument("--target_umi", type=int, default=20000)
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--plan_only", action="store_true")
    return p.parse_args()


def write_manifests(args):
    if not os.path.isdir(args.suite_root):
        os.makedirs(args.suite_root)
    base_rows = []
    scenario_rows = []
    for base_name, targets, background_types, ref_fraction, seed in BASE_CONFIGS:
        base_dir = os.path.join(args.suite_root, base_name)
        base_rows.append({
            "base_name": base_name,
            "base_dir": base_dir,
            "target_types": ";".join(targets),
            "background_types": background_types,
            "reference_fraction": ref_fraction,
            "seed": seed,
            "n_spots": args.n_spots,
            "target_umi": args.target_umi,
        })
        for depth_name, fraction, expression_file in DEPTHS:
            scenario_rows.append({
                "scenario_id": "{}_{}".format(base_name, depth_name),
                "base_name": base_name,
                "base_dir": base_dir,
                "target_types": ";".join(targets),
                "background_types": background_types,
                "reference_fraction": ref_fraction,
                "seed": seed,
                "depth_name": depth_name,
                "depth_fraction": fraction,
                "expression_file": expression_file,
                "status": "planned",
            })
    base_path = os.path.join(args.suite_root, "base_build_manifest.csv")
    scenario_path = os.path.join(args.suite_root, "scenario_manifest.csv")
    with open(base_path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(base_rows[0].keys()))
        writer.writeheader()
        writer.writerows(base_rows)
    with open(scenario_path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(scenario_rows[0].keys()))
        writer.writeheader()
        writer.writerows(scenario_rows)
    return base_path, scenario_path


def main():
    args = parse_args()
    if not os.path.isfile(args.builder):
        raise FileNotFoundError(args.builder)
    if args.n_spots < 180:
        raise ValueError("Use at least 180 spots so every target/abundance condition is represented.")
    base_manifest, scenario_manifest = write_manifests(args)
    print("Base manifest:", base_manifest)
    print("Scenario manifest:", scenario_manifest)
    print("Planned: {} bases x {} depths = {} scenarios".format(
        len(BASE_CONFIGS), len(DEPTHS), len(BASE_CONFIGS) * len(DEPTHS)
    ))
    if args.plan_only:
        print("PLAN ONLY: no benchmark matrices were generated.")
        return

    results = []
    suite_started = time.time()
    for index, item in enumerate(BASE_CONFIGS, 1):
        base_name, targets, background_types, ref_fraction, seed = item
        out_dir = os.path.join(args.suite_root, base_name)
        command = [
            args.python, args.builder,
            "--out_dir", out_dir,
            "--seed", str(seed),
            "--reference_fraction", str(ref_fraction),
            "--n_spots", str(args.n_spots),
            "--target_umi", str(args.target_umi),
            "--background_types", str(background_types),
            "--target_types",
        ] + targets
        if args.overwrite:
            command.append("--overwrite")
        print("\n[{}/{}] BUILDING {}".format(index, len(BASE_CONFIGS), base_name))
        print(" ".join(command))
        started = time.time()
        completed = subprocess.run(command)
        elapsed = time.time() - started
        result = {
            "base_name": base_name,
            "return_code": int(completed.returncode),
            "elapsed_seconds": elapsed,
            "out_dir": out_dir,
        }
        results.append(result)
        with open(os.path.join(args.suite_root, "suite_build_progress.json"), "w") as handle:
            json.dump(results, handle, indent=2)
        if completed.returncode != 0:
            raise RuntimeError("Build failed for {}. Progress was saved.".format(base_name))

    summary = {
        "n_bases": len(BASE_CONFIGS),
        "n_scenarios": len(BASE_CONFIGS) * len(DEPTHS),
        "n_spots_per_base": args.n_spots,
        "total_elapsed_seconds": time.time() - suite_started,
        "all_return_codes_zero": all(x["return_code"] == 0 for x in results),
        "results": results,
    }
    with open(os.path.join(args.suite_root, "suite_build_summary.json"), "w") as handle:
        json.dump(summary, handle, indent=2)
    print("\nALL 52 SCENARIOS BUILT")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
