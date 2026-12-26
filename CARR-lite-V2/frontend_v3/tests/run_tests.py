#!/usr/bin/env python3
"""Fast checks; no pytest needed.  Takes well under a minute on a CPU.

    python tests/run_tests.py
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", tempfile.gettempdir())
os.environ.setdefault("NUMBA_CACHE_DIR", tempfile.gettempdir())
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd

from carrfe import backend, common, genes, mapper, metrics

RNG = np.random.default_rng(0)


def toy(n_types=6, per_type=14, n_genes=400, n_spots=108, seed=0):
    rng = np.random.default_rng(seed)
    types = ["T{}".format(i) for i in range(n_types)]
    profile = rng.gamma(0.4, 1.0, (n_types, n_genes)) + 0.02
    labels = np.repeat(types, per_type)
    rate = profile[np.repeat(np.arange(n_types), per_type)]
    rate = rate / rate.sum(1, keepdims=True) * rng.integers(1500, 5000, (len(labels), 1))
    cells = rng.poisson(rate * rng.gamma(4, 0.25, rate.shape))
    pairs = [(t, a) for t in types[:2] for a in (0.0, 0.005, 0.01, 0.03, 0.05, 0.10)]
    truth = np.zeros((n_spots, n_types))
    for i in range(n_spots):
        t, a = pairs[i % len(pairs)]
        ti = types.index(t)
        other = rng.choice([j for j in range(n_types) if j != ti], 3, replace=False)
        truth[i, other] = (1 - a) * rng.dirichlet(np.ones(3))
        truth[i, ti] = a
    expected = truth @ (profile / profile.sum(1, keepdims=True))
    spots = np.stack([rng.multinomial(8000, e / e.sum()) for e in expected])
    gene = ["g{}".format(i) for i in range(n_genes)]
    return types, labels, cells, spots, truth, gene


def test_vendor_is_unchanged():
    assert common.sha256(backend.VENDOR) == backend.VENDOR_SHA256


def test_unit_weights_equal_official_tangram():
    try:
        from tangram import mapping_optimizer as official
    except ImportError:
        return "SKIPPED (tangram not installed)"
    types, labels, cells, spots, _, _ = toy()
    keep = (cells.sum(0) > 0) & (spots.sum(0) > 0)
    S, G = common.normalize_rows(cells)[:, keep] * 1e4, spots[:, keep].astype(np.float32)
    density = G.sum(1) / G.sum()
    reference = official.Mapper(S=S, G=G, d=density, lambda_g1=1, lambda_d=1, random_state=5)
    expected, _ = reference.train(40, print_each=None)
    ours, _ = mapper.map_cells(S, G, epochs=40, seed=5, device="cpu")
    assert np.abs(expected - ours).max() < 1e-5, np.abs(expected - ours).max()
    stat = genes.GeneStatistics(cells[:, keep], labels, types, 8000)
    share = stat.n / stat.n.sum()
    reference = official.Mapper(S=stat.mean * share[:, None] * 1e4, G=G, d=density, d_source=share,
                                lambda_g1=1, lambda_g2=1, lambda_d=1, random_state=5)
    expected, _ = reference.train(40, print_each=None)
    ours, _ = mapper.map_cells(stat.mean * 1e4, G, source_density=share, lambda_g2=1.0,
                               epochs=40, seed=5, device="cpu")
    assert np.abs(expected - ours).max() < 1e-4, np.abs(expected - ours).max()


def test_weights_act_on_the_loss_not_on_scale():
    _, _, cells, spots, _, _ = toy()
    keep = (cells.sum(0) > 0) & (spots.sum(0) > 0)
    S, G = common.normalize_rows(cells)[:, keep] * 1e4, spots[:, keep].astype(float)
    scale = RNG.uniform(0.2, 5.0, keep.sum())
    density_safe = dict(epochs=30, seed=1, device="cpu", lambda_d=0.0)
    plain, _ = mapper.map_cells(S, G, **density_safe)
    scaled, _ = mapper.map_cells(S * scale, G * scale, **density_safe)
    weighted, _ = mapper.map_cells(S, G, weights=scale, **density_safe)
    assert np.abs(plain - scaled).max() < 1e-3, "cosine should ignore column scale"
    assert np.abs(plain - weighted).max() > 1e-2, "loss weights should change the map"


def test_features_equal_original_code():
    types, labels, cells, spots, truth, gene = toy()
    profiles = pd.DataFrame(common.type_profiles(cells, labels, types), index=types, columns=gene)
    prediction = RNG.dirichlet(np.ones(len(types)), len(spots))
    ours, _ = backend.build_features(prediction, spots, profiles, types)
    ids = ["s{}".format(i) for i in range(len(spots))]
    frame = lambda x: pd.DataFrame(x, index=ids, columns=types)
    original = backend.ORIGINAL.build_candidates({
        "truth": frame(truth), "counts": frame(truth), "prediction": frame(prediction),
        "expression": pd.DataFrame(spots, index=ids, columns=gene)}, profiles, 3, 40)["candidates"]
    original = original.sort_values(["type_position", "spot_position"])
    a, b = ours[backend.FEATURES].to_numpy(float), original[backend.FEATURES].to_numpy(float)
    assert np.allclose(a, b, rtol=1e-9, atol=1e-9)


def test_transfer_keeps_composition_and_order_independence():
    types, labels, cells, spots, _, gene = toy()
    profiles = pd.DataFrame(common.type_profiles(cells, labels, types), index=types, columns=gene)
    base = RNG.dirichlet(np.ones(len(types)), len(spots))
    feature, definitions = backend.build_features(base, spots, profiles, ["T0", "T1"])
    table = feature[["spot", "target"]].assign(v=RNG.uniform(0, 0.3, len(feature)))
    first = backend.transfer(base, definitions, types, table, "v")
    second = backend.transfer(base, definitions, types, table.iloc[::-1], "v")
    assert np.allclose(first, second) and np.allclose(first.sum(1), 1) and first.min() >= 0
    same = feature[["spot", "target"]].assign(v=feature["base_target"])
    assert np.allclose(backend.transfer(base, definitions, types, same, "v"), base)


def test_split_and_simulation():
    types, labels, cells, _, _, _ = toy()
    label = pd.Series(labels, index=["c{}".format(i) for i in range(len(labels))])
    generator = common.split_reference(label, 0.4, 3)
    assert generator.equals(common.split_reference(label, 0.4, 3))
    assert set(label[~generator]) == set(types) and generator.sum() > 0
    counts, truth, assigned = common.simulate_training_spots(
        cells[generator.to_numpy()], label[generator], types, ["T0", "T1"], [500, 900], 60, 1)
    assert np.allclose(truth.sum(1), 1) and set(counts.sum(1).astype(int)) <= {500, 900}


def test_folds_are_disjoint_and_cover_the_reference():
    _, labels, _, _, _, _ = toy()
    label = pd.Series(labels, index=["c{}".format(i) for i in range(len(labels))])
    masks = common.reference_folds(label, 5, 0.4, 3)
    assert (np.sum([m.to_numpy() for m in masks], axis=0) == 1).all()
    assert all(set(label[~m]) == set(label) for m in masks)
    assert common.reference_folds(label, 1, 0.4, 3)[0].equals(common.split_reference(label, 0.4, 3))


def test_gene_rules():
    types, labels, cells, spots, _, _ = toy()
    allowed = (cells.sum(0) > 0) & (spots.sum(0) > 0)
    low = genes.GeneStatistics(cells, labels, types, 100)
    high = genes.GeneStatistics(cells, labels, types, 1e6)
    w_low, w_high = genes.reliability_weight(low), genes.reliability_weight(high)
    assert w_low.min() >= 0 and w_high.max() <= 1 + genes.FLOOR and (w_low <= w_high + 1e-12).all()
    for name in ("arms.json", "arms_confirm.json", "arms_weights.json"):
        for arm in common.read_json(ROOT / "configs" / name).values():
            mask, weight, _ = genes.build(arm, low, allowed, spots)
            assert mask.any() and not (mask & ~allowed).any() and np.isfinite(weight).all()


def test_metrics():
    from sklearn.metrics import average_precision_score, roc_auc_score
    y, s = RNG.random(300) < 0.3, np.round(RNG.random(300), 2)
    assert np.isclose(metrics.auroc(y, s), roc_auc_score(y, s))
    assert np.isclose(metrics.average_precision(y, s), average_precision_score(y, s))


def test_pipeline_runs_without_truth_and_scores_it_last():
    types, labels, cells, spots, truth, gene = toy()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cell = ["c{}".format(i) for i in range(len(labels))]
        spot = ["p{}".format(i) for i in range(len(spots))]
        pd.DataFrame(cells, index=cell, columns=gene).to_csv(tmp / "ref.csv")
        pd.DataFrame({"cell_type": labels}, index=cell).to_csv(tmp / "lab.csv")
        pd.DataFrame(spots, index=spot, columns=gene).to_csv(tmp / "sp.csv")

        def run(step, *args):
            subprocess.run([sys.executable, str(ROOT / "bin" / step), *map(str, args)],
                           check=True, stdout=subprocess.DEVNULL)
        for folds, tag in ((1, "single"), (3, "cf5")):
            run("step1_prepare.py", "--ref-counts", tmp / "ref.csv", "--ref-labels", tmp / "lab.csv",
                "--expression", tmp / "sp.csv", "--targets", "T0,T1", "--seed", 1, "--folds", folds,
                "--out-dir", tmp / tag / "p")
            arms = "arms.json" if folds == 1 else "arms_confirm.json"
            run("step2_map.py", "--prepared", tmp / tag / "p", "--arms", ROOT / "configs" / arms,
                "--epochs", 40, "--device", "cpu", "--out-dir", tmp / tag / "m")
            run("step3_calibrate.py", "--prepared", tmp / tag / "p", "--mapped", tmp / tag / "m",
                "--out-dir", tmp / tag / "c")
        # Ground truth is created only now, after every prediction exists.
        pd.DataFrame(truth, index=spot, columns=types).to_csv(tmp / "truth.csv")
        (tmp / "audit.json").write_text(json.dumps(
            {"target_types": ["T0", "T1"], "rare_levels": [0.0, 0.005, 0.01, 0.03, 0.05, 0.10]}))
        for depth in ("100", "025"):
            common_args = ("--truth", tmp / "truth.csv", "--audit", tmp / "audit.json",
                           "--scenario", "toy", "--depth", depth, "--seed", 1)
            run("step4_evaluate.py", "--predictions", tmp / "single" / "c", *common_args,
                "--out-dir", tmp / "e1")
            for tag in ("single", "cf5"):
                run("step4_evaluate.py", "--predictions", tmp / tag / "c", *common_args,
                    "--training", tag, "--out-dir", tmp / "e2")
        run("step5_summarize.py", "--evaluations", tmp / "e1", "--repeats", 50, "--out-dir", tmp / "s1")
        run("step6_contrasts.py", "--evaluations", tmp / "e2", "--repeats", 50,
            "--contrasts", ROOT / "configs" / "contrasts.json", "--out-dir", tmp / "s2")
        assert (tmp / "s1" / "decision.json").is_file()
        # 8 arms x 3 outputs + NoTangram x 2 outputs, at 2 depths
        assert len(pd.read_csv(tmp / "s1" / "all_metrics.csv")) == 52
        contrasts = pd.read_csv(tmp / "s2" / "contrasts.csv")
        # All contrasts except the two weight ablations, pooled and for one scenario
        assert len(contrasts) == 20, len(contrasts)


if __name__ == "__main__":
    failed = 0
    for name, check in list(globals().items()):
        if name.startswith("test_") and callable(check):
            try:
                note = check()
                print("PASS" if note is None else note, name, flush=True)
            except Exception as error:  # report all failures, then exit non-zero
                failed += 1
                print("FAIL", name, type(error).__name__, error, flush=True)
    sys.exit(1 if failed else 0)
