#!/usr/bin/env python3
"""Score frozen predictions.  The only step that reads ground truth."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pandas as pd

from carrfe import common, metrics


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--predictions", required=True, help="Directory written by step 3")
    p.add_argument("--truth", required=True)
    p.add_argument("--audit", default=None, help="build_config_and_audit.json")
    p.add_argument("--metadata", default=None, help="spot_metadata.csv, if available")
    p.add_argument("--scenario", required=True)
    p.add_argument("--depth", required=True)
    p.add_argument("--seed", required=True)
    p.add_argument("--training", default="", help="Tag added to arm names, e.g. single or cf5")
    p.add_argument("--run-id", default="", help="Used in file names; defaults to the training tag")
    p.add_argument("--out-dir", required=True)
    a = p.parse_args()

    truth, target, abundance = metrics.load_design(a.truth, a.audit, a.metadata)
    tag = {"scenario": a.scenario, "depth": str(a.depth), "seed": int(a.seed)}
    rows, scores = [], []
    for folder in sorted(x for x in Path(a.predictions).iterdir() if x.is_dir()):
        name = folder.name + ("@" + a.training if a.training else "")
        for output in ("Base", "AbundanceOnly", "CARR"):
            path = folder / (output + ".csv")
            if not path.is_file():
                continue
            prediction = common.read_matrix(path)
            # A reference may lack a type of the truth matrix; it then scores zero.
            prediction = prediction.reindex(columns=truth.columns, fill_value=0.0)
            rows.append(dict(tag, arm=name, output=output,
                             **metrics.evaluate(prediction, truth, target, abundance)))
            scores.append(pd.DataFrame(dict(
                tag, arm=name, output=output, spot=truth.index, target=target,
                abundance=abundance, score=metrics.pair_scores(prediction, truth, target))))
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    run_id = a.run_id or a.training
    stem = "{}_d{}_s{}{}".format(a.scenario, a.depth, a.seed, "_" + run_id if run_id else "")
    pd.DataFrame(rows).to_csv(out / ("metrics_" + stem + ".csv"), index=False)
    pd.concat(scores).to_csv(out / ("scores_" + stem + ".csv.gz"), index=False)
    print("evaluated", stem, len(rows), "predictions")


if __name__ == "__main__":
    main()
