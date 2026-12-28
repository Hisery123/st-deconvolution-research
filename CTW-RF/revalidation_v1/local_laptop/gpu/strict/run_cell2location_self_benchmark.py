import os
import gc
import time
import argparse
import warnings
from typing import Tuple

try:
    import tqdm.auto  # noqa: F401
except Exception:
    pass

import numpy as np
import pandas as pd
import anndata as ad
import matplotlib.pyplot as plt
from matplotlib import rcParams

import cell2location
from cell2location.utils.filtering import filter_genes
from cell2location.models import RegressionModel
import scvi

rcParams["pdf.fonttype"] = 42
warnings.filterwarnings("ignore", category=FutureWarning)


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


def detect_xy_columns(df: pd.DataFrame) -> Tuple[str, str]:
    pairs = [("x", "y"), ("X", "Y"), ("coord_x", "coord_y")]
    for xcol, ycol in pairs:
        if xcol in df.columns and ycol in df.columns:
            return xcol, ycol
    raise ValueError(
        f"Cannot detect x/y columns from: {list(df.columns)}. "
        "Expected columns like x,y or X,Y."
    )


def coerce_raw_counts(df: pd.DataFrame, name: str, atol: float = 1e-6) -> pd.DataFrame:
    arr = df.to_numpy(dtype=np.float64)
    if np.any(arr < 0):
        raise ValueError(f"{name} contains negative values. Cell2location requires raw non-negative counts.")

    if not np.allclose(arr, np.rint(arr), atol=atol):
        print(f"[WARN] {name} contains non-integer values.")
        print("       Cell2location expects unnormalised raw counts.")
        print("       I will keep the current values, but if these are log-normalised data, results may be unreliable.")
        return df

    return pd.DataFrame(
        np.rint(arr).astype(np.int64),
        index=df.index,
        columns=df.columns,
    )


def get_train_kwargs() -> dict:
    # CPU-only version, to match the currently working environment.
    return {"accelerator": "gpu", "device": "auto"}  # 本机偏离：原脚本写死 CPU，本机改用 GPU，其余不变


def main(args):
    scvi.settings.seed = args.seed

    base_dir = args.base_dir
    out_dir = os.path.join(base_dir, "predictions")
    ref_dir = os.path.join(out_dir, "cell2location_reference")
    map_dir = os.path.join(out_dir, "cell2location_map")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(ref_dir, exist_ok=True)
    os.makedirs(map_dir, exist_ok=True)

    sp_path = os.path.join(base_dir, "pseudo_spot_expression.csv")
    sc_path = os.path.join(base_dir, "sc_reference_counts.csv")
    label_path = os.path.join(base_dir, "sc_reference_labels.csv")
    loc_path = os.path.join(base_dir, "pseudo_spot_locations.csv")

    start = time.time()
    print("=" * 70)
    print("[1/7] Loading input files")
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

    print(f"sc_df shape (cell x gene): {sc_df.shape}")
    print(f"st_df shape (spot x gene): {st_df.shape}")
    print(f"n_cell_types: {label_df[label_col].nunique()}")

    print("\n" + "=" * 70)
    print("[2/7] Building AnnData for single-cell reference")
    print("=" * 70)
    adata_ref = ad.AnnData(
        X=sc_df.to_numpy(dtype=np.float32),
        obs=pd.DataFrame(index=sc_df.index),
        var=pd.DataFrame(index=sc_df.columns),
    )
    adata_ref.obs["cell_type"] = label_df[label_col].astype(str).values
    adata_ref.obs["Sample"] = args.sample_name
    adata_ref.obs["Method"] = args.method_name

    print("Filtering genes for NB regression ...")
    selected = filter_genes(
        adata_ref,
        cell_count_cutoff=args.cell_count_cutoff,
        cell_percentage_cutoff2=args.cell_percentage_cutoff2,
        nonz_mean_cutoff=args.nonz_mean_cutoff,
    )
    adata_ref = adata_ref[:, selected].copy()
    print(f"After filter_genes: {adata_ref.shape}")

    print("\n" + "=" * 70)
    print("[3/7] Training RegressionModel (reference signatures)")
    print("=" * 70)
    RegressionModel.setup_anndata(
        adata=adata_ref,
        batch_key="Sample",
        labels_key="cell_type",
        categorical_covariate_keys=["Method"],
    )

    reg_model = RegressionModel(adata_ref)
    reg_model.train(
        max_epochs=args.ref_max_epochs,
        batch_size=min(args.ref_batch_size, adata_ref.n_obs),
        train_size=1,
        lr=args.lr,
        **get_train_kwargs(),
    )

    adata_ref = reg_model.export_posterior(
    adata_ref,
    sample_kwargs={
        "num_samples": args.posterior_samples,
        "batch_size": min(args.ref_batch_size, adata_ref.n_obs),
    },
)
    reg_model.save(ref_dir, overwrite=True)
    adata_ref.write(os.path.join(ref_dir, "reference_signatures.h5ad"))

    try:
        reg_model.plot_history(20)
        plt.tight_layout()
        plt.savefig(os.path.join(ref_dir, "reference_training_history.png"), dpi=150)
        plt.close()
    except Exception:
        pass

    if "means_per_cluster_mu_fg" in adata_ref.varm.keys():
        inf_aver = adata_ref.varm["means_per_cluster_mu_fg"][
            [f"means_per_cluster_mu_fg_{i}" for i in adata_ref.uns["mod"]["factor_names"]]
        ].copy()
    else:
        inf_aver = adata_ref.var[
            [f"means_per_cluster_mu_fg_{i}" for i in adata_ref.uns["mod"]["factor_names"]]
        ].copy()
    inf_aver.columns = adata_ref.uns["mod"]["factor_names"]
    inf_aver.to_csv(os.path.join(ref_dir, "reference_signatures_means.csv"))
    print(f"Reference signature matrix shape (gene x celltype): {inf_aver.shape}")

    print("\n" + "=" * 70)
    print("[4/7] Building AnnData for pseudo-spots")
    print("=" * 70)
    adata_vis = ad.AnnData(
        X=st_df.to_numpy(dtype=np.float32),
        obs=pd.DataFrame(index=st_df.index),
        var=pd.DataFrame(index=st_df.columns),
    )
    adata_vis.obs["sample"] = args.spatial_sample_name
    adata_vis.obs["x"] = pd.to_numeric(loc_df[xcol], errors="coerce").values
    adata_vis.obs["y"] = pd.to_numeric(loc_df[ycol], errors="coerce").values

    inter = np.intersect1d(adata_vis.var_names, inf_aver.index)
    if len(inter) == 0:
        raise ValueError("No overlapping genes between pseudo-spots and learned reference signatures.")
    adata_vis = adata_vis[:, inter].copy()
    inf_aver = inf_aver.loc[inter, :].copy()
    print(f"Spatial matrix after intersect (spot x gene): {adata_vis.shape}")

    print("\n" + "=" * 70)
    print("[5/7] Training Cell2location mapping model")
    print("=" * 70)
    cell2location.models.Cell2location.setup_anndata(
        adata=adata_vis,
        batch_key="sample",
    )

    map_model = cell2location.models.Cell2location(
        adata_vis,
        cell_state_df=inf_aver,
        N_cells_per_location=args.n_cells_per_location,
        detection_alpha=args.detection_alpha,
    )

    map_model.train(
        max_epochs=args.map_max_epochs,
        batch_size=None if args.map_batch_size <= 0 else min(args.map_batch_size, adata_vis.n_obs),
        train_size=1,
        **get_train_kwargs(),
    )

    adata_vis = map_model.export_posterior(
    adata_vis,
    sample_kwargs={
        "num_samples": args.posterior_samples,
        "batch_size": min(args.posterior_batch_size, adata_vis.n_obs),
    },
)
    map_model.save(map_dir, overwrite=True)
    adata_vis.write(os.path.join(map_dir, "spatial_mapping.h5ad"))

    try:
        map_model.plot_history(1000)
        plt.legend(labels=["full data training"])
        plt.tight_layout()
        plt.savefig(os.path.join(map_dir, "mapping_training_history.png"), dpi=150)
        plt.close()
    except Exception:
        pass

    print("\n" + "=" * 70)
    print("[6/7] Exporting cell abundance and proportions")
    print("=" * 70)
    q05 = adata_vis.obsm["q05_cell_abundance_w_sf"].copy()
    q95 = adata_vis.obsm["q95_cell_abundance_w_sf"].copy()
    mean_abundance = adata_vis.obsm["means_cell_abundance_w_sf"].copy()

    if not isinstance(mean_abundance, pd.DataFrame):
        factor_names = list(adata_vis.uns["mod"]["factor_names"])
        mean_abundance = pd.DataFrame(mean_abundance, index=adata_vis.obs_names, columns=factor_names)
        q05 = pd.DataFrame(q05, index=adata_vis.obs_names, columns=factor_names)
        q95 = pd.DataFrame(q95, index=adata_vis.obs_names, columns=factor_names)

    row_sum = mean_abundance.sum(axis=1).replace(0, np.nan)
    mean_prop = mean_abundance.div(row_sum, axis=0).fillna(0)

    row_sum_q05 = q05.sum(axis=1).replace(0, np.nan)
    q05_prop = q05.div(row_sum_q05, axis=0).fillna(0)

    row_sum_q95 = q95.sum(axis=1).replace(0, np.nan)
    q95_prop = q95.div(row_sum_q95, axis=0).fillna(0)

    mean_abundance.to_csv(os.path.join(out_dir, "Cell2location_mean_abundance.csv"))
    q05.to_csv(os.path.join(out_dir, "Cell2location_q05_abundance.csv"))
    q95.to_csv(os.path.join(out_dir, "Cell2location_q95_abundance.csv"))
    mean_prop.to_csv(os.path.join(out_dir, "Cell2location_self_benchmark.csv"))
    q05_prop.to_csv(os.path.join(out_dir, "Cell2location_self_benchmark_q05.csv"))
    q95_prop.to_csv(os.path.join(out_dir, "Cell2location_self_benchmark_q95.csv"))

    print("\n" + "=" * 70)
    print("[7/7] Done")
    print("=" * 70)
    print("Main output:", os.path.join(out_dir, "Cell2location_self_benchmark.csv"))
    print("Reference model dir:", ref_dir)
    print("Mapping model dir:", map_dir)
    print(f"Total time: {time.time() - start:.2f} seconds")

    gc.collect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Cell2location on self-benchmark pseudo-spots (CPU version).")
    parser.add_argument("--base_dir", type=str, default=r"D:/Research/STdeconv_benchmark/data/groundtruth/self_benchmark_cortex_svz")
    parser.add_argument("--sample_name", type=str, default="sample1")
    parser.add_argument("--method_name", type=str, default="single_ref")
    parser.add_argument("--spatial_sample_name", type=str, default="pseudo_st")
    parser.add_argument("--seed", type=int, default=0)

    parser.add_argument("--cell_count_cutoff", type=int, default=5)
    parser.add_argument("--cell_percentage_cutoff2", type=float, default=0.03)
    parser.add_argument("--nonz_mean_cutoff", type=float, default=1.12)

    parser.add_argument("--ref_max_epochs", type=int, default=250)
    parser.add_argument("--ref_batch_size", type=int, default=2500)
    parser.add_argument("--lr", type=float, default=0.002)

    parser.add_argument("--n_cells_per_location", type=float, default=6.0)
    parser.add_argument("--detection_alpha", type=float, default=200.0)
    parser.add_argument("--map_max_epochs", type=int, default=20000)
    parser.add_argument("--map_batch_size", type=int, default=0, help="<=0 means full batch training")

    parser.add_argument("--posterior_samples", type=int, default=1000)
    parser.add_argument("--posterior_batch_size", type=int, default=2048)

    args, _ = parser.parse_known_args()
    main(args)