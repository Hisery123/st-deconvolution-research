"""Input/output, reference split and training-spot simulation.

Nothing in this file reads ground truth of the target dataset.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

EPS = 1e-12


def read_matrix(path) -> pd.DataFrame:
    x = pd.read_csv(path, index_col=0)
    x.index = x.index.astype(str)
    x.columns = x.columns.astype(str)
    return x


def read_labels(path) -> pd.Series:
    tab = read_matrix(path)
    for name in ("cell_type", "label", "celltype", "annotation"):
        if name in tab.columns:
            return tab[name].astype(str)
    if tab.shape[1] == 1:
        return tab.iloc[:, 0].astype(str)
    raise ValueError("Cannot identify the label column in {}".format(path))


def normalize_rows(x) -> np.ndarray:
    x = np.maximum(np.asarray(x, dtype=np.float64), 0.0)
    return x / np.maximum(x.sum(axis=1, keepdims=True), EPS)


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path, payload):
    Path(path).write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_inputs(ref_counts, ref_labels, expression):
    """Reference counts, labels and spot expression on their shared genes."""
    ref = read_matrix(ref_counts)
    labels = read_labels(ref_labels)
    spots = read_matrix(expression)
    for name, frame in (("reference", ref), ("spots", spots)):
        if not frame.index.is_unique or not frame.columns.is_unique:
            raise ValueError("Duplicated identifiers in {}".format(name))
        values = frame.to_numpy(dtype=np.float64)
        if not np.isfinite(values).all() or values.min() < 0:
            raise ValueError("Non-finite or negative values in {}".format(name))
    cells = ref.index.intersection(labels.index)
    if len(cells) != len(ref):
        raise ValueError("Reference cells without a label")
    genes = ref.columns.intersection(spots.columns)
    if len(genes) < 50:
        raise ValueError("Fewer than 50 shared genes")
    return ref.loc[cells, genes], labels.loc[cells], spots.loc[:, genes]


def split_reference(labels: pd.Series, generator_fraction: float, seed: int):
    """Stratified split into generator cells and mapping cells (disjoint).

    Generator cells build the training spots; mapping cells are the only cells
    Tangram and the reference profiles ever see.  A type with a single cell
    stays in the mapping part.
    """
    rng = np.random.default_rng(seed)
    is_generator = pd.Series(False, index=labels.index)
    for cell_type in sorted(labels.unique()):
        cells = rng.permutation(labels.index[labels == cell_type].to_numpy())
        if len(cells) < 2:
            continue
        n = min(len(cells) - 1, max(1, int(round(generator_fraction * len(cells)))))
        is_generator.loc[cells[:n]] = True
    return is_generator


def reference_folds(labels: pd.Series, folds: int, generator_fraction: float, seed: int):
    """Generator masks for calibration, one per fold.

    ``folds == 1`` is the single split.  Otherwise every reference cell builds
    training spots in exactly one fold and maps in all the others (stratified
    K-fold cross-fitting), so the calibrator cannot memorise one set of cells.
    """
    if folds == 1:
        return [split_reference(labels, generator_fraction, seed)]
    rng = np.random.default_rng(seed)
    fold = pd.Series(-1, index=labels.index)
    for cell_type in sorted(labels.unique()):
        cells = rng.permutation(labels.index[labels == cell_type].to_numpy())
        if len(cells) > 1:
            fold.loc[cells] = (np.arange(len(cells)) + rng.integers(folds)) % folds
    return [fold == k for k in range(folds)]


def simulate_training_spots(gen_counts, gen_labels, cell_types, targets,
                            library_sizes, n_spots, seed, zero_fraction=0.35,
                            low=0.003, high=0.15, min_background=2,
                            max_background=12):
    """Training spots with known composition, made from generator cells only.

    One declared target per spot (rotating).  Its abundance is zero with
    probability ``zero_fraction`` and log-uniform on [low, high] otherwise.
    Background types and their Dirichlet weights are random.  Every type
    profile is a bootstrap mean of its generator cells, so that the calibrator
    sees the profile error it will meet in new tissue.  Library sizes are drawn
    from the observed spots; this uses their total counts, never their labels.
    """
    rng = np.random.default_rng(seed)
    x = normalize_rows(gen_counts)
    gen_labels = np.asarray(gen_labels)
    cell_types = list(cell_types)
    pools = [np.flatnonzero(gen_labels == t) for t in cell_types]
    usable = [i for i, pool in enumerate(pools) if len(pool)]
    missing = [t for t in targets if not len(pools[cell_types.index(t)])]
    if missing:
        raise ValueError("Targets without generator cells: {}".format(missing))
    library_sizes = np.asarray(library_sizes, dtype=np.int64)
    truth = np.zeros((n_spots, len(cell_types)))
    counts = np.zeros((n_spots, x.shape[1]), dtype=np.float32)
    assigned = []
    for i in range(n_spots):
        target = targets[i % len(targets)]
        ti = cell_types.index(target)
        if rng.random() < zero_fraction:
            abundance = 0.0
        else:
            abundance = float(np.exp(rng.uniform(np.log(low), np.log(high))))
        candidates = [j for j in usable if j != ti]
        k = int(rng.integers(min_background, min(max_background, len(candidates)) + 1))
        background = rng.choice(candidates, size=k, replace=False)
        truth[i, background] = (1.0 - abundance) * rng.dirichlet(np.ones(k))
        truth[i, ti] = abundance
        expected = np.zeros(x.shape[1])
        for j in np.flatnonzero(truth[i]):
            pick = rng.choice(pools[j], size=len(pools[j]), replace=True)
            expected += truth[i, j] * x[pick].mean(axis=0)
        depth = int(rng.choice(library_sizes))
        counts[i] = rng.multinomial(depth, expected / expected.sum())
        assigned.append(target)
    spot_ids = ["train_{:05d}".format(i + 1) for i in range(n_spots)]
    return counts, pd.DataFrame(truth, index=spot_ids, columns=cell_types), assigned


def type_profiles(counts, labels, cell_types) -> np.ndarray:
    x = normalize_rows(counts)
    labels = np.asarray(labels)
    return np.stack([x[labels == t].mean(axis=0) for t in cell_types])
