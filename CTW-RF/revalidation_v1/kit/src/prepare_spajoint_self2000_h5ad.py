# -*- coding: utf-8 -*-
"""
Prepare SpaJoint h5ad input files for self_benchmark_cortex_svz_2000spots.

This script converts the benchmark CSV files into:
D:/Research/SpaJoint/data/self_benchmark_cortex_svz_2000spots/
    scRNA.h5ad
    ST.h5ad

Input benchmark folder:
D:/Research/STdeconv_benchmark/data/groundtruth/self_benchmark_cortex_svz_2000spots/
    sc_reference_counts.csv
    sc_reference_labels.csv
    pseudo_spot_expression.csv
    pseudo_spot_locations.csv       optional; if missing, grid coordinates are generated
    pseudo_spot_ground_truth.csv    optional; not needed for SpaJoint, only for checking

Run in the SpaJoint environment:
python prepare_spajoint_self2000_h5ad.py
"""

import os
import math
import numpy as np
import pandas as pd
import scanpy as sc
from anndata import AnnData
from scipy import sparse


# ============================================================
# 0. Paths
# ============================================================
BENCH_DIR = r"D:\Research\STdeconv_benchmark\data\groundtruth\self_benchmark_cortex_svz_2000spots"
OUT_DIR = r"D:\Research\SpaJoint\data\self_benchmark_cortex_svz_2000spots"

SC_COUNTS = os.path.join(BENCH_DIR, "sc_reference_counts.csv")
SC_LABELS = os.path.join(BENCH_DIR, "sc_reference_labels.csv")
ST_EXPR = os.path.join(BENCH_DIR, "pseudo_spot_expression.csv")
ST_LOCS = os.path.join(BENCH_DIR, "pseudo_spot_locations.csv")
GT_PATH = os.path.join(BENCH_DIR, "pseudo_spot_ground_truth.csv")

os.makedirs(OUT_DIR, exist_ok=True)


# ============================================================
# 1. Utilities
# ============================================================
def read_count_matrix(path):
    if not os.path.exists(path):
        raise FileNotFoundError(path)

    df = pd.read_csv(path, index_col=0)
    df.index = df.index.astype(str)
    df.columns = df.columns.astype(str)
    df = df.apply(pd.to_numeric, errors="coerce").fillna(0.0)
    df[df < 0] = 0.0
    return df


def detect_label_column(labels_df):
    candidates = ["cell_type", "CellType", "celltype", "label", "annotation", "type", "cluster"]
    for c in candidates:
        if c in labels_df.columns:
            return c
    if labels_df.shape[1] == 1:
        return labels_df.columns[0]
    raise ValueError("Cannot detect label column. Columns = {}".format(list(labels_df.columns)))


def read_sc_labels(path):
    if not os.path.exists(path):
        raise FileNotFoundError(path)

    df = pd.read_csv(path, index_col=0)
    df.index = df.index.astype(str)
    col = detect_label_column(df)
    labels = df[col].astype(str)
    return labels


def make_grid_locations(index):
    n = len(index)
    side = int(math.ceil(math.sqrt(n)))
    xs = np.arange(n) % side
    ys = np.arange(n) // side
    return pd.DataFrame({"x": xs.astype(float), "y": ys.astype(float)}, index=index)


def read_or_make_locations(path, st_index):
    if os.path.exists(path):
        loc = pd.read_csv(path, index_col=0)
        loc.index = loc.index.astype(str)
        loc.columns = loc.columns.astype(str)

        # Try common coordinate names.
        x_candidates = ["x", "X", "coord_x", "pxl_col_in_fullres", "imagecol", "col", "array_col"]
        y_candidates = ["y", "Y", "coord_y", "pxl_row_in_fullres", "imagerow", "row", "array_row"]

        x_col = next((c for c in x_candidates if c in loc.columns), None)
        y_col = next((c for c in y_candidates if c in loc.columns), None)

        if x_col is None or y_col is None:
            print("[WARN] Cannot detect x/y columns in location file. Use generated grid coordinates.")
            return make_grid_locations(st_index)

        aligned = pd.DataFrame(index=st_index)
        common = aligned.index.intersection(loc.index)
        if len(common) == 0:
            print("[WARN] Location index does not match ST expression index. Use generated grid coordinates.")
            return make_grid_locations(st_index)

        aligned["x"] = np.nan
        aligned["y"] = np.nan
        aligned.loc[common, "x"] = pd.to_numeric(loc.loc[common, x_col], errors="coerce")
        aligned.loc[common, "y"] = pd.to_numeric(loc.loc[common, y_col], errors="coerce")

        if aligned[["x", "y"]].isna().any().any():
            fallback = make_grid_locations(st_index)
            aligned["x"] = aligned["x"].fillna(fallback["x"])
            aligned["y"] = aligned["y"].fillna(fallback["y"])

        return aligned.astype(float)

    print("[WARN] pseudo_spot_locations.csv not found. Use generated grid coordinates.")
    return make_grid_locations(st_index)


def align_genes(sc_counts, st_expr):
    common_genes = pd.Index(sc_counts.columns).intersection(pd.Index(st_expr.columns))
    if len(common_genes) == 0:
        raise ValueError("No common genes between scRNA and ST matrices.")

    print("[Info] Common genes:", len(common_genes))
    sc_counts = sc_counts.loc[:, common_genes]
    st_expr = st_expr.loc[:, common_genes]
    return sc_counts, st_expr


# ============================================================
# 2. Main
# ============================================================
def main():
    print("=" * 70)
    print("Prepare SpaJoint h5ad files for self2000")
    print("=" * 70)
    print("BENCH_DIR:", BENCH_DIR)
    print("OUT_DIR:", OUT_DIR)

    sc_counts = read_count_matrix(SC_COUNTS)
    st_expr = read_count_matrix(ST_EXPR)
    sc_labels = read_sc_labels(SC_LABELS)

    # Align sc cells and labels.
    common_cells = sc_counts.index.intersection(sc_labels.index)
    if len(common_cells) == 0:
        raise ValueError("No common cell IDs between sc_reference_counts and sc_reference_labels.")

    sc_counts = sc_counts.loc[common_cells]
    sc_labels = sc_labels.loc[common_cells]

    # Align gene space.
    sc_counts, st_expr = align_genes(sc_counts, st_expr)

    print("[Data] sc_counts:", sc_counts.shape)
    print("[Data] st_expr:", st_expr.shape)
    print("[Data] sc_labels:", sc_labels.shape)
    print("[Data] n cell types:", sc_labels.nunique())

    # Build scRNA AnnData.
    ref_obs = pd.DataFrame(index=sc_counts.index)
    ref_obs["cell_type"] = sc_labels.astype(str)
    ref_obs["CellType"] = ref_obs["cell_type"].astype("category")

    ref_adata = AnnData(
        X=sc_counts.values.astype(np.float32),
        obs=ref_obs,
        var=pd.DataFrame(index=sc_counts.columns),
    )

    # Build ST AnnData.
    loc = read_or_make_locations(ST_LOCS, st_expr.index)

    st_obs = pd.DataFrame(index=st_expr.index)
    st_obs["x"] = loc["x"].astype(float)
    st_obs["y"] = loc["y"].astype(float)

    st_adata = AnnData(
        X=sparse.csr_matrix(st_expr.values.astype(np.float32)),
        obs=st_obs,
        var=pd.DataFrame(index=st_expr.columns),
    )
    st_adata.obsm["spatial"] = st_obs[["x", "y"]].values.astype(np.float32)

    # Optional: store ground truth for checking.
    if os.path.exists(GT_PATH):
        gt = pd.read_csv(GT_PATH, index_col=0)
        gt.index = gt.index.astype(str)
        common_spots = st_adata.obs_names.intersection(gt.index)
        if len(common_spots) > 0:
            # store row-normalized gt only for convenience; SpaJoint does not use it.
            gt = gt.loc[st_adata.obs_names.intersection(gt.index)]
            for c in gt.columns:
                st_adata.obs["gt_" + str(c)] = np.nan
            for sid in common_spots:
                for c in gt.columns:
                    st_adata.obs.loc[sid, "gt_" + str(c)] = gt.loc[sid, c]

    ref_path = os.path.join(OUT_DIR, "scRNA.h5ad")
    st_path = os.path.join(OUT_DIR, "ST.h5ad")

    ref_adata.write(ref_path)
    st_adata.write(st_path)

    print("\nDONE")
    print("Saved:", ref_path)
    print("Saved:", st_path)
    print("ref_adata:", ref_adata.shape)
    print("st_adata:", st_adata.shape)
    print("obs cell_type examples:", ref_adata.obs["cell_type"].value_counts().head())


if __name__ == "__main__":
    main()
