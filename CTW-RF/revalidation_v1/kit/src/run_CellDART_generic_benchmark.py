import argparse
import json
import os
import random
import time

import numpy as np
import pandas as pd
import scanpy as sc

from CellDART import da_cellfraction
from CellDART.utils import random_mix


def parse_args():
    p = argparse.ArgumentParser(description="Run CellDART on a unified rare-cell benchmark directory.")
    p.add_argument("--base_dir", required=True)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--nmix", type=int, default=8)
    p.add_argument("--n_pseudo", type=int, default=20000)
    p.add_argument("--alpha", type=float, default=1.0)
    p.add_argument("--alpha_lr", type=float, default=5.0)
    p.add_argument("--emb_dim", type=int, default=64)
    p.add_argument("--batch_size", type=int, default=32)
    p.add_argument("--n_iterations", type=int, default=3000)
    p.add_argument("--initial_train_epochs", type=int, default=10)
    p.add_argument("--n_hvg", type=int, default=3000)
    return p.parse_args()


def ensure_dense(x):
    return x if isinstance(x, np.ndarray) else x.toarray()


def log_minmaxscale(arr):
    arr = np.log1p(np.asarray(arr, dtype=np.float32))
    row_min = np.min(arr, axis=1, keepdims=True)
    row_max = np.max(arr, axis=1, keepdims=True)
    denom = row_max - row_min
    denom[denom == 0] = 1.0
    return (arr - row_min) / denom


def normalize_gene_names(names):
    x = pd.Index(names).astype(str)
    x = x.str.replace(r"\..*$", "", regex=True)
    x = x.str.strip().str.upper()
    x = x.str.replace(r"^X(?=[0-9])", "", regex=True)
    return x


def banner(text):
    print("=" * 70, flush=True)
    print(text, flush=True)
    print("=" * 70, flush=True)


def main():
    args = parse_args()
    base_dir = os.path.abspath(args.base_dir)
    out_dir = os.path.join(base_dir, "predictions")
    out_csv = os.path.join(out_dir, "CellDART_self_benchmark.csv")
    run_info = os.path.join(out_dir, "CellDART_run_info.json")
    os.makedirs(out_dir, exist_ok=True)

    random.seed(args.seed)
    np.random.seed(args.seed)
    try:
        import tensorflow as tf
        if hasattr(tf.random, "set_seed"):
            tf.random.set_seed(args.seed)
        elif hasattr(tf, "set_random_seed"):
            tf.set_random_seed(args.seed)
    except Exception:
        pass

    started = time.time()
    banner("[1/6] Loading benchmark inputs")
    st_df = pd.read_csv(os.path.join(base_dir, "pseudo_spot_expression.csv"), index_col=0)
    loc_df = pd.read_csv(os.path.join(base_dir, "pseudo_spot_locations.csv"), index_col=0)
    sc_df = pd.read_csv(os.path.join(base_dir, "sc_reference_counts.csv"), index_col=0)
    sc_anno = pd.read_csv(os.path.join(base_dir, "sc_reference_labels.csv"), index_col=0)
    if "label" in sc_anno.columns:
        label_col = "label"
    elif "cell_type" in sc_anno.columns:
        label_col = "cell_type"
    elif sc_anno.shape[1] == 1:
        label_col = sc_anno.columns[0]
    else:
        raise ValueError(
            "Cannot identify the label column in sc_reference_labels.csv; "
            "available columns: %s" % list(sc_anno.columns)
        )
    print("label column:", label_col, flush=True)

    banner("[2/6] Aligning cells, spots, and genes")
    sc_df.index = sc_df.index.astype(str)
    sc_anno.index = sc_anno.index.astype(str)
    common_cells = sc_df.index.intersection(sc_anno.index, sort=False)
    if len(common_cells) == 0:
        raise ValueError("No common cells between counts and labels")
    sc_df = sc_df.loc[common_cells].copy()
    sc_anno = sc_anno.loc[common_cells].copy()

    st_df.index = st_df.index.astype(str)
    loc_df.index = loc_df.index.astype(str)
    common_spots = st_df.index.intersection(loc_df.index, sort=False)
    if len(common_spots) == 0:
        raise ValueError("No common spots between expression and locations")
    st_df = st_df.loc[common_spots].copy()

    st_df.columns = normalize_gene_names(st_df.columns)
    sc_df.columns = normalize_gene_names(sc_df.columns)
    st_df = st_df.loc[:, ~st_df.columns.duplicated()].copy()
    sc_df = sc_df.loc[:, ~sc_df.columns.duplicated()].copy()
    common_genes = sc_df.columns.intersection(st_df.columns, sort=False)
    if len(common_genes) == 0:
        raise ValueError("No common genes between reference and spatial expression")
    sc_use = sc_df.loc[:, common_genes].copy()
    sp_use = st_df.loc[:, common_genes].copy()
    print("reference cell x gene:", sc_use.shape, flush=True)
    print("spatial spot x gene:", sp_use.shape, flush=True)

    banner("[3/6] Selecting reference HVGs")
    adata_sc = sc.AnnData(sc_use.values)
    adata_sc.obs_names = sc_use.index
    adata_sc.var_names = sc_use.columns
    adata_sc.obs["celltype"] = sc_anno.loc[adata_sc.obs_names, label_col].astype(str).values
    adata_sp = sc.AnnData(sp_use.values)
    adata_sp.obs_names = sp_use.index
    adata_sp.var_names = sp_use.columns
    sc.pp.normalize_total(adata_sc)
    sc.pp.log1p(adata_sc)
    sc.pp.highly_variable_genes(adata_sc, n_top_genes=min(args.n_hvg, adata_sc.n_vars), flavor="seurat")
    genes = adata_sc.var_names[adata_sc.var["highly_variable"]].tolist()
    if len(genes) < 200:
        genes = list(common_genes)
    adata_sc = adata_sc[:, genes].copy()
    adata_sp = adata_sp[:, genes].copy()
    print("training genes:", len(genes), flush=True)

    banner("[4/6] Generating pseudo-spots")
    labels = adata_sc.obs["celltype"].astype(str).values
    classes = sorted(pd.unique(labels).tolist())
    class_to_id = {name: i for i, name in enumerate(classes)}
    label_ids = np.asarray([class_to_id[x] for x in labels], dtype=int)
    mat_sc = ensure_dense(adata_sc.X)
    mat_sp = ensure_dense(adata_sp.X)
    sc_mix, lab_mix = random_mix(mat_sc, label_ids, nmix=args.nmix, n_samples=args.n_pseudo)
    sc_mix = log_minmaxscale(sc_mix)
    mat_sp = log_minmaxscale(mat_sp)

    banner("[5/6] Training CellDART")
    _, model = da_cellfraction.train(
        sc_mix, lab_mix, mat_sp,
        alpha=args.alpha,
        alpha_lr=args.alpha_lr,
        emb_dim=args.emb_dim,
        batch_size=args.batch_size,
        n_iterations=args.n_iterations,
        initial_train=True,
        initial_train_epochs=args.initial_train_epochs,
    )
    prediction = model.predict(mat_sp)

    banner("[6/6] Validating and saving")
    pred = pd.DataFrame(prediction, index=adata_sp.obs_names, columns=classes)
    pred = pred.clip(lower=0)
    row_sums = pred.sum(axis=1)
    if (row_sums <= 0).any():
        raise ValueError("CellDART produced at least one non-positive row sum")
    pred = pred.div(row_sums, axis=0)
    if not np.isfinite(pred.values).all():
        raise ValueError("CellDART output contains non-finite values")
    pred.to_csv(out_csv)

    info = {
        "base_dir": base_dir,
        "output": out_csv,
        "seed": args.seed,
        "n_reference_cells": int(sc_use.shape[0]),
        "n_spots": int(sp_use.shape[0]),
        "n_common_genes": int(len(common_genes)),
        "n_training_genes": int(len(genes)),
        "n_cell_types": int(len(classes)),
        "parameters": vars(args),
        "total_time_seconds": time.time() - started,
    }
    with open(run_info, "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=2, ensure_ascii=False)
    print("DONE:", out_csv, flush=True)
    print("shape:", pred.shape, flush=True)
    print("row-sum range:", pred.sum(axis=1).min(), pred.sum(axis=1).max(), flush=True)


if __name__ == "__main__":
    main()
