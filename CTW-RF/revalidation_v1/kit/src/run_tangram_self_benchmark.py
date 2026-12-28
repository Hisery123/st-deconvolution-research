import os
import gc
import time
import argparse
import warnings

import numpy as np
import pandas as pd
import anndata as ad

warnings.filterwarnings("ignore")


def detect_label_column(df: pd.DataFrame) -> str:
    candidates = ["label", "cell_type", "celltype", "annotation", "Subset", "cluster"]
    for col in candidates:
        if col in df.columns:
            return col
    if df.shape[1] == 1:
        return df.columns[0]
    raise ValueError(
        f"Cannot detect label column from: {list(df.columns)}. "
        "Please rename one column to label/cell_type or keep a single-column CSV."
    )


def detect_xy_columns(df: pd.DataFrame):
    """Detect spatial x/y columns, preferring actual spot-center coordinates."""
    candidate_pairs = [
        ("grid_center_x", "grid_center_y"),
        ("centroid_x", "centroid_y"),
        ("bin_x", "bin_y"),
        ("x", "y"),
        ("X", "Y"),
        ("spatial_x", "spatial_y"),
        ("coord_x", "coord_y"),
        ("pxl_col_in_fullres", "pxl_row_in_fullres"),
    ]
    for xcol, ycol in candidate_pairs:
        if xcol in df.columns and ycol in df.columns:
            return xcol, ycol
    raise ValueError(
        f"Cannot detect x/y columns from: {list(df.columns)}. "
        f"Supported coordinate pairs: {candidate_pairs}"
    )


def coerce_raw_counts(df: pd.DataFrame, name: str, atol: float = 1e-6) -> pd.DataFrame:
    arr = df.to_numpy(dtype=np.float64)

    if np.any(np.isnan(arr)):
        raise ValueError(f"{name} contains NA after numeric conversion.")

    if np.any(arr < 0):
        raise ValueError(f"{name} contains negative values. Tangram requires non-negative counts.")

    if not np.allclose(arr, np.rint(arr), atol=atol):
        print(f"[WARN] {name} contains non-integer values.")
        print("       Tangram usually expects raw or comparable expression values.")
        print("       I will keep current values, but if these are log-normalised data, results may be affected.")
        return df

    return pd.DataFrame(
        np.rint(arr).astype(np.int64),
        index=df.index,
        columns=df.columns,
    )


def safe_row_normalize(df: pd.DataFrame) -> pd.DataFrame:
    arr = df.to_numpy(dtype=np.float64)
    arr[np.isnan(arr)] = 0
    arr[arr < 0] = 0

    row_sum = arr.sum(axis=1)
    row_sum[row_sum == 0] = np.nan

    arr = arr / row_sum[:, None]
    arr[np.isnan(arr)] = 0

    return pd.DataFrame(arr, index=df.index, columns=df.columns)


def build_celltype_proportion_from_map(adata_map: ad.AnnData, cell_types: pd.Series, spot_names, original_cell_types):
    """
    Tangram 的 adata_map.X 通常是 cell x spot mapping matrix。
    这里不依赖 tg.project_cell_annotations，直接按 cell type 汇总 mapping matrix。
    """
    X = adata_map.X

    if hasattr(X, "toarray"):
        X = X.toarray()

    X = np.asarray(X, dtype=np.float64)

    # adata_map.obs_names 应该是 cell names，adata_map.var_names 应该是 spot names
    map_cells = pd.Index(adata_map.obs_names.astype(str))
    map_spots = pd.Index(adata_map.var_names.astype(str))

    # 有些版本可能会反过来，做一个保险判断
    if len(map_cells.intersection(cell_types.index)) < len(map_spots.intersection(cell_types.index)):
        print("[WARN] Mapping matrix seems transposed. I will transpose adata_map.X.")
        X = X.T
        map_cells = pd.Index(adata_map.var_names.astype(str))
        map_spots = pd.Index(adata_map.obs_names.astype(str))

    common_cells = map_cells.intersection(cell_types.index)
    if len(common_cells) == 0:
        raise ValueError("No overlapping cells between Tangram map and cell type labels.")

    cell_pos = map_cells.get_indexer(common_cells)
    X_use = X[cell_pos, :]

    labels_use = cell_types.loc[common_cells].astype(str)

    prop = pd.DataFrame(
        0.0,
        index=map_spots.astype(str),
        columns=original_cell_types,
    )

    for ct in original_cell_types:
        idx = np.where(labels_use.values == ct)[0]
        if len(idx) > 0:
            prop.loc[:, ct] = X_use[idx, :].sum(axis=0)

    # 按 spot 行归一化，变成 proportion
    prop = safe_row_normalize(prop)

    # 尽量按输入 pseudo spot 顺序排列
    spot_names = pd.Index(spot_names.astype(str))
    if spot_names.isin(prop.index).all():
        prop = prop.loc[spot_names, :]

    return prop


def main(args):
    import tangram as tg
    import torch

    start = time.time()

    base_dir = args.base_dir
    out_dir = os.path.join(base_dir, "predictions")
    os.makedirs(out_dir, exist_ok=True)

    out_prop_fp = os.path.join(out_dir, "Tangram_self_benchmark.csv")
    out_raw_map_fp = os.path.join(out_dir, "Tangram_raw_cell_spot_map.csv")
    out_info_fp = os.path.join(out_dir, "Tangram_run_info.txt")
    out_ct_info_fp = os.path.join(out_dir, "Tangram_reference_cell_type_counts.csv")

    sp_path = os.path.join(base_dir, "pseudo_spot_expression.csv")
    sc_path = os.path.join(base_dir, "sc_reference_counts.csv")
    label_path = os.path.join(base_dir, "sc_reference_labels.csv")
    loc_path = os.path.join(base_dir, "pseudo_spot_locations.csv")

    print("=" * 70)
    print("[1/6] Loading input files")
    print("=" * 70)

    st_df = pd.read_csv(sp_path, header=0, index_col=0)
    sc_df = pd.read_csv(sc_path, header=0, index_col=0)
    label_df = pd.read_csv(label_path, header=0, index_col=0)
    loc_df = pd.read_csv(loc_path, header=0, index_col=0)

    st_df.index = st_df.index.astype(str)
    st_df.columns = st_df.columns.astype(str)
    sc_df.index = sc_df.index.astype(str)
    sc_df.columns = sc_df.columns.astype(str)
    label_df.index = label_df.index.astype(str)
    loc_df.index = loc_df.index.astype(str)

    st_df = coerce_raw_counts(st_df, "pseudo_spot_expression")
    sc_df = coerce_raw_counts(sc_df, "sc_reference_counts")

    label_col = detect_label_column(label_df)
    xcol, ycol = detect_xy_columns(loc_df)

    print("=" * 70)
    print("[2/6] Aligning cells, spots, and genes")
    print("=" * 70)

    common_cells = sc_df.index.intersection(label_df.index)
    if len(common_cells) == 0:
        raise ValueError("No overlapping cell ids between sc_reference_counts.csv and sc_reference_labels.csv")

    sc_df = sc_df.loc[common_cells].copy()
    label_df = label_df.loc[common_cells].copy()

    common_spots = st_df.index.intersection(loc_df.index)
    if len(common_spots) == 0:
        raise ValueError("No overlapping spot ids between pseudo_spot_expression.csv and pseudo_spot_locations.csv")

    st_df = st_df.loc[common_spots].copy()
    loc_df = loc_df.loc[common_spots].copy()

    common_genes = sc_df.columns.intersection(st_df.columns)
    if len(common_genes) == 0:
        raise ValueError("No overlapping genes between sc_reference_counts.csv and pseudo_spot_expression.csv")

    sc_df = sc_df.loc[:, common_genes].copy()
    st_df = st_df.loc[:, common_genes].copy()

    gene_mask = (sc_df.sum(axis=0) > 0) & (st_df.sum(axis=0) > 0)
    sc_df = sc_df.loc[:, gene_mask].copy()
    st_df = st_df.loc[:, gene_mask].copy()

    cell_types = label_df[label_col].astype(str)
    original_cell_types = sorted(cell_types.unique().tolist())

    ct_info = (
        cell_types.value_counts()
        .rename_axis("cell_type")
        .reset_index(name="n_cells")
        .sort_values("cell_type")
    )
    ct_info.to_csv(out_ct_info_fp, index=False)

    print(f"sc_df shape, cell x gene: {sc_df.shape}")
    print(f"st_df shape, spot x gene: {st_df.shape}")
    print(f"n_cell_types: {len(original_cell_types)}")
    print("cell type counts:")
    print(ct_info)

    print("=" * 70)
    print("[3/6] Building AnnData objects")
    print("=" * 70)

    adata_sc = ad.AnnData(
        X=sc_df.to_numpy(dtype=np.float32),
        obs=pd.DataFrame(index=sc_df.index),
        var=pd.DataFrame(index=sc_df.columns),
    )
    adata_sc.obs["cell_type"] = cell_types.loc[adata_sc.obs_names].astype(str).values

    adata_sp = ad.AnnData(
        X=st_df.to_numpy(dtype=np.float32),
        obs=pd.DataFrame(index=st_df.index),
        var=pd.DataFrame(index=st_df.columns),
    )
    adata_sp.obs["x"] = pd.to_numeric(loc_df[xcol], errors="coerce").values
    adata_sp.obs["y"] = pd.to_numeric(loc_df[ycol], errors="coerce").values

    if adata_sp.obs[["x", "y"]].isna().any().any():
        raise ValueError("Spatial coordinates contain NA after numeric conversion.")

    # Tangram 通常使用 obsm['spatial']
    adata_sp.obsm["spatial"] = adata_sp.obs[["x", "y"]].to_numpy(dtype=np.float32)

    print("=" * 70)
    print("[4/6] Preprocessing genes for Tangram")
    print("=" * 70)

    # 使用所有共同基因。数据只有 10000 基因，当前 benchmark 可以接受。
    # 如果后面太慢，可以改成前 2000 个高变/高表达基因。
    training_genes = adata_sc.var_names.intersection(adata_sp.var_names).tolist()

    if args.max_genes > 0 and len(training_genes) > args.max_genes:
        # 简单按 sc + st 总表达选 top genes，避免过慢
        gene_score = np.asarray(sc_df[training_genes].sum(axis=0)) + np.asarray(st_df[training_genes].sum(axis=0))
        gene_score = pd.Series(gene_score, index=training_genes)
        training_genes = gene_score.sort_values(ascending=False).head(args.max_genes).index.tolist()

    print(f"n_training_genes = {len(training_genes)}")

    tg.pp_adatas(
        adata_sc,
        adata_sp,
        genes=training_genes,
    )

    print("=" * 70)
    print("[5/6] Running Tangram")
    print("=" * 70)

    if args.device == "auto":
        device = "cuda:0" if torch.cuda.is_available() else "cpu"
    else:
        device = args.device

    print(f"device = {device}")
    print(f"num_epochs = {args.num_epochs}")
    print(f"mode = {args.mode}")
    print(f"density_prior = {args.density_prior}")

    t0 = time.time()

    adata_map = tg.map_cells_to_space(
        adata_sc,
        adata_sp,
        mode=args.mode,
        density_prior=args.density_prior,
        num_epochs=args.num_epochs,
        device=device,
    )

    t1 = time.time()
    print(f"Tangram mapping finished. Time: {t1 - t0:.2f} seconds")

    print("=" * 70)
    print("[6/6] Exporting results")
    print("=" * 70)

    # 保存原始 cell x spot map
    X_map = adata_map.X
    if hasattr(X_map, "toarray"):
        X_map = X_map.toarray()

    raw_map_df = pd.DataFrame(
        np.asarray(X_map),
        index=adata_map.obs_names.astype(str),
        columns=adata_map.var_names.astype(str),
    )
    raw_map_df.to_csv(out_raw_map_fp)

    prop_df = build_celltype_proportion_from_map(
        adata_map=adata_map,
        cell_types=cell_types,
        spot_names=st_df.index,
        original_cell_types=original_cell_types,
    )

    prop_df.to_csv(out_prop_fp)

    run_info = [
        f"base_dir: {base_dir}",
        f"out_dir: {out_dir}",
        f"sp_path: {sp_path}",
        f"sc_path: {sc_path}",
        f"label_path: {label_path}",
        f"loc_path: {loc_path}",
        f"sc_df cell x gene: {sc_df.shape[0]} x {sc_df.shape[1]}",
        f"st_df spot x gene: {st_df.shape[0]} x {st_df.shape[1]}",
        f"n_cell_types: {len(original_cell_types)}",
        f"n_training_genes: {len(training_genes)}",
        f"num_epochs: {args.num_epochs}",
        f"mode: {args.mode}",
        f"density_prior: {args.density_prior}",
        f"device: {device}",
        f"main_output: {out_prop_fp}",
        f"raw_map_output: {out_raw_map_fp}",
        f"cell_type_count_output: {out_ct_info_fp}",
        f"total_time_seconds: {time.time() - start:.2f}",
    ]

    with open(out_info_fp, "w", encoding="utf-8") as f:
        f.write("\n".join(run_info))

    print("Done.")
    print("Main output:", out_prop_fp)
    print("Raw cell-spot map:", out_raw_map_fp)
    print("Cell type count info:", out_ct_info_fp)
    print("Run info:", out_info_fp)

    gc.collect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Tangram on self-benchmark pseudo-spots.")
    parser.add_argument(
        "--base_dir",
        type=str,
        default=r"D:/Research/STdeconv_benchmark/data/groundtruth/self_benchmark_cortex_svz",
    )
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--num_epochs", type=int, default=500)
    parser.add_argument("--mode", type=str, default="cells")
    parser.add_argument("--density_prior", type=str, default="rna_count_based")
    parser.add_argument("--device", type=str, default="auto")
    parser.add_argument(
        "--max_genes",
        type=int,
        default=3000,
        help="Use top expressed genes for speed. Set <=0 to use all common genes.",
    )

    args, _ = parser.parse_known_args()

    np.random.seed(args.seed)

    main(args)
