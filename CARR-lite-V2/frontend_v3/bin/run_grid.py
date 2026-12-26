#!/usr/bin/env python3
"""Run a stage of configs/grid.json without Nextflow, one job after another.

Finished jobs are skipped, so the command can be repeated after a stop.  All
predictions are finished before the first ground-truth file is opened.
"""
import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from carrfe.common import read_json


def expand(grid, stage):
    for scenario in stage["scenarios"]:
        for depth in stage["depths"]:
            for run in stage["runs"]:
                for seed in run.get("seeds", stage["seeds"]):
                    yield {"name": "{}_d{}_s{}_{}".format(scenario, depth, seed, run["id"]),
                           "scenario": scenario, "targets": grid["scenarios"][scenario],
                           "depth": depth, "seed": seed, **run}


def call(script, *arguments):
    subprocess.run([sys.executable, str(ROOT / "bin" / script), *map(str, arguments)], check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", required=True)
    p.add_argument("--data-root", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--device", default="auto")
    a = p.parse_args()
    grid = read_json(ROOT / "configs" / "grid.json")
    stage = grid["stages"][a.stage]
    out, jobs = Path(a.out_dir), list(expand(grid, stage))
    for i, job in enumerate(jobs, 1):
        done = out / "predictions" / job["name"]
        if (done / "calibration_audit.json").is_file():
            print("[{}/{}] {} already finished".format(i, len(jobs), job["name"]), flush=True)
            continue
        print("[{}/{}] {}".format(i, len(jobs), job["name"]), flush=True)
        started, base, work = time.time(), Path(a.data_root) / job["scenario"], out / "work" / job["name"]
        call("step1_prepare.py", "--ref-counts", base / "sc_reference_counts.csv",
             "--ref-labels", base / "sc_reference_labels.csv",
             "--expression", base / "pseudo_spot_expression_depth_{}.csv".format(job["depth"]),
             "--targets", job["targets"], "--seed", job["seed"], "--folds", job["folds"],
             "--out-dir", work / "prepared")
        call("step2_map.py", "--prepared", work / "prepared", "--arms", ROOT / "configs" / job["arms"],
             *(["--only", job["only"]] if job["only"] else []),
             "--epochs", stage["epochs"], "--device", a.device, "--out-dir", work / "mapped")
        call("step3_calibrate.py", "--prepared", work / "prepared", "--mapped", work / "mapped",
             "--out-dir", done)
        shutil.copy(work / "mapped" / "map_summary.json", done)
        shutil.copy(work / "prepared" / "prepare_audit.json", done)
        shutil.rmtree(work)
        print("    {:.0f} s".format(time.time() - started), flush=True)
    for job in jobs:
        base = Path(a.data_root) / job["scenario"]
        call("step4_evaluate.py", "--predictions", out / "predictions" / job["name"],
             "--truth", base / "pseudo_spot_ground_truth.csv", "--audit", base / "build_config_and_audit.json",
             "--scenario", job["scenario"], "--depth", job["depth"], "--seed", job["seed"],
             *(["--training", job["training"]] if job["training"] else []),
             "--run-id", job["id"], "--out-dir", out / "evaluations")
    if stage["summary"] == "screening":
        call("step5_summarize.py", "--evaluations", out / "evaluations", "--out-dir", out / "summary")
    else:
        call("step6_contrasts.py", "--evaluations", out / "evaluations",
             "--contrasts", ROOT / "configs" / "contrasts.json", "--out-dir", out / "summary")


if __name__ == "__main__":
    main()
