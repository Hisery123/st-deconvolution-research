# -*- coding: utf-8 -*-
"""
Run SpaJoint on self_benchmark_cortex_svz_2000spots.

This is adapted from the user's previous run_spajoint_self_benchmark.py,
but all paths are changed to the 2000spots benchmark.

Before running:
1. Run prepare_spajoint_self2000_h5ad.py first.
2. Activate your SpaJoint environment:
   conda activate spajoint_env

Run:
python run_spajoint_self2000.py

Output:
D:/Research/STdeconv_benchmark/data/groundtruth/self_benchmark_cortex_svz_2000spots/predictions/SpaJoint_self_benchmark.csv
"""

import os
import sys
import random
import numpy as np
import pandas as pd
import scanpy as sc
from scipy import sparse


# ============================================================
# 0. Paths
# ============================================================
REPO_DIR = r"D:\Research\SpaJoint"
DATA_DIR = r"D:\Research\SpaJoint\data\self_benchmark_cortex_svz_2000spots"

PRED_DIR = r"D:\Research\STdeconv_benchmark\data\groundtruth\self_benchmark_cortex_svz_2000spots\predictions"

OUT_CSV = os.path.join(PRED_DIR, "SpaJoint_self_benchmark.csv")
OUT_CSV_BACKUP = os.path.join(PRED_DIR, "SpaJoint_100ep_50iters_generic_self2000_benchmark.csv")

SAVE_DIR = DATA_DIR

os.makedirs(PRED_DIR, exist_ok=True)
os.makedirs(SAVE_DIR, exist_ok=True)

if REPO_DIR not in sys.path:
    sys.path.insert(0, REPO_DIR)


# ============================================================
# 1. Training parameters
# ============================================================
SAFE_BATCH_SIZE = 32
FORMAL_EPOCHS = 100
FORMAL_TRAINING_ITERS = 50
N_NEIGHBORS = 6
FORCE_GENERIC_GRAPH = True
SEED = 1
USE_CUDA = False  # Keep False first for compatibility. If stable, you can try True.


# ============================================================
# 2. Reproducibility
# ============================================================
def set_seed(seed=1):
    random.seed(seed)
    np.random.seed(seed)

    import torch
    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)

    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


set_seed(SEED)


# ============================================================
# 3. Patch DataLoader
# ============================================================
import torch
import torch.utils.data as tud

_ORIGINAL_DATALOADER = tud.DataLoader


class SafeDataLoader(_ORIGINAL_DATALOADER):
    def __init__(self, *args, **kwargs):
        old_drop_last = kwargs.get("drop_last", False)
        old_batch_size = kwargs.get("batch_size", None)

        if old_drop_last is True:
            kwargs["drop_last"] = False
            print("[Patch DataLoader] drop_last: True -> False")

        if old_batch_size is not None:
            try:
                if int(old_batch_size) > SAFE_BATCH_SIZE:
                    kwargs["batch_size"] = SAFE_BATCH_SIZE
                    print("[Patch DataLoader] batch_size:", old_batch_size, "->", SAFE_BATCH_SIZE)
            except Exception:
                pass

        super().__init__(*args, **kwargs)


tud.DataLoader = SafeDataLoader


# ============================================================
# 4. Patch squidpy spatial_neighbors
# ============================================================
import squidpy as sq

_ORIGINAL_SPATIAL_NEIGHBORS = sq.gr.spatial_neighbors


def spatial_neighbors_force_generic(adata, *args, **kwargs):
    old_coord_type = kwargs.get("coord_type", None)

    if FORCE_GENERIC_GRAPH:
        kwargs["coord_type"] = "generic"
        kwargs["n_neighs"] = kwargs.get("n_neighs", N_NEIGHBORS)

        if "n_rings" in kwargs:
            old_n_rings = kwargs.pop("n_rings")
        else:
            old_n_rings = None

        print(
            "[Patch spatial_neighbors] coord_type:",
            old_coord_type,
            "-> generic;",
            "n_rings removed:",
            old_n_rings,
            "; n_neighs =",
            kwargs["n_neighs"],
        )

    return _ORIGINAL_SPATIAL_NEIGHBORS(adata, *args, **kwargs)


sq.gr.spatial_neighbors = spatial_neighbors_force_generic


# ============================================================
# 5. Import SpaJoint
# ============================================================
try:
    import SpaJoint.SpaJoint as spajoint_module
    from SpaJoint.SpaJoint import SpaJoint

    spajoint_module.sq.gr.spatial_neighbors = spatial_neighbors_force_generic

    if hasattr(spajoint_module, "DataLoader"):
        spajoint_module.DataLoader = SafeDataLoader
        print("[Patch] SpaJoint.SpaJoint.DataLoader replaced by SafeDataLoader")

except Exception as e:
    print("[ERROR] Failed to import SpaJoint.")
    raise e


# ============================================================
# 6. Utilities
# ============================================================
def row_normalize_df(df):
    df = df.copy()
    df = df.astype(float)
    df[df < 0] = 0
    rs = df.sum(axis=1)
    rs[rs == 0] = 1.0
    return df.div(rs, axis=0)


def reorder_columns_like_reference(df):
    ref_path = os.path.join(PRED_DIR, "CARD_self_benchmark.csv")

    if os.path.exists(ref_path):
        ref = pd.read_csv(ref_path, index_col=0)
        ref.columns = ref.columns.astype(str)
        common = [c for c in ref.columns if c in df.columns]
        others = [c for c in df.columns if c not in common]

        if len(common) > 0:
            print("[Info] Reorder columns according to CARD_self_benchmark.csv")
            print("common columns:", common)
            return df[common + others]

    return df


def print_loader_lengths(obj):
    print("\n[Debug] dataloader lengths:")
    found = False

    for k, v in vars(obj).items():
        if "loader" in k.lower():
            found = True
            try:
                print(k, "len =", len(v))
            except Exception as e:
                print(k, "cannot get len:", e)

    if not found:
        print("[Warning] No dataloader-like attribute found in SpaJoint object.")
    print("")


def patch_spajoint_batch_attrs(obj, batch_size=32):
    possible_attrs = [
        "batch_size", "batch_size_rna", "batch_size_st",
        "rna_batch_size", "st_batch_size",
        "inf_batch_size", "ref_batch_size",
        "batch_size_ref", "batch_size_inf",
        "train_batch_size",
    ]

    print("\n[Patch] Try to patch SpaJoint batch size attributes:")
    changed = False

    for attr in possible_attrs:
        if hasattr(obj, attr):
            old_val = getattr(obj, attr)
            try:
                setattr(obj, attr, batch_size)
                print(attr, ":", old_val, "->", batch_size)
                changed = True
            except Exception as e:
                print(attr, "cannot patch:", e)

    if not changed:
        print("[Info] No direct batch_size attribute found. DataLoader patch will still work.")
    print("")


def patch_training_iters(obj, formal_iters=50):
    old_training_iters = getattr(obj, "training_iters", None)

    if not hasattr(obj, "ref_trainloader"):
        raise ValueError("SpaJoint object has no ref_trainloader.")
    if not hasattr(obj, "inf_trainloader"):
        raise ValueError("SpaJoint object has no inf_trainloader.")

    ref_len = len(obj.ref_trainloader)
    inf_len = len(obj.inf_trainloader)

    if ref_len == 0 or inf_len == 0:
        raise ValueError(
            "Dataloader length is zero. ref_trainloader={}, inf_trainloader={}".format(ref_len, inf_len)
        )

    obj.training_iters = int(formal_iters)

    print(
        "[Patch] training_iters:",
        old_training_iters,
        "->",
        obj.training_iters,
        "| ref_trainloader len =",
        ref_len,
        "| inf_trainloader len =",
        inf_len,
    )


def extract_prediction_from_spajoint(spajoint_obj):
    if hasattr(spajoint_obj, "inf_ds"):
        inf_ds = spajoint_obj.inf_ds
    else:
        raise ValueError("SpaJoint object has no attribute inf_ds.")

    print("\n[Debug] inf_ds.obsm keys:")
    print(list(inf_ds.obsm.keys()))

    if "cell_pred" in inf_ds.obsm.keys():
        return np.asarray(inf_ds.obsm["cell_pred"]), inf_ds.obs_names

    possible_keys = [
        "celltype_pred", "cell_type_pred", "pred", "prediction",
        "celltype_density", "deconv",
    ]

    for key in possible_keys:
        if key in inf_ds.obsm.keys():
            print("[Info] Use prediction key:", key)
            return np.asarray(inf_ds.obsm[key]), inf_ds.obs_names

    raise ValueError(
        "Cannot find prediction matrix in inf_ds.obsm. Available keys are: {}".format(list(inf_ds.obsm.keys()))
    )


# ============================================================
# 7. Read h5ad
# ============================================================
ref_path = os.path.join(DATA_DIR, "scRNA.h5ad")
st_path = os.path.join(DATA_DIR, "ST.h5ad")

if not os.path.exists(ref_path):
    raise FileNotFoundError("Cannot find scRNA.h5ad. Run prepare_spajoint_self2000_h5ad.py first: {}".format(ref_path))

if not os.path.exists(st_path):
    raise FileNotFoundError("Cannot find ST.h5ad. Run prepare_spajoint_self2000_h5ad.py first: {}".format(st_path))

ref_adata = sc.read(ref_path)
inf_adata = sc.read(st_path)


# ============================================================
# 8. SpaJoint compatibility patch
# ============================================================
if not sparse.issparse(inf_adata.X):
    print("[Patch] Convert inf_adata.X from dense ndarray to CSR sparse matrix")
    inf_adata.X = sparse.csr_matrix(inf_adata.X)
else:
    print("[Info] inf_adata.X is already sparse")

print("ref_adata.X type:", type(ref_adata.X))
print("inf_adata.X type:", type(inf_adata.X))

print("ref_adata:", ref_adata.shape)
print("inf_adata:", inf_adata.shape)
print("ref obs columns:", list(ref_adata.obs.columns))
print("inf obs columns:", list(inf_adata.obs.columns))

if "cell_type" not in ref_adata.obs.columns:
    raise ValueError("ref_adata.obs has no cell_type.")

if not all(c in inf_adata.obs.columns for c in ["x", "y"]):
    raise ValueError("inf_adata.obs has no x/y coordinate columns.")

inf_adata.obsm["spatial"] = np.array(inf_adata.obs[["x", "y"]]).astype(np.float32)


# ============================================================
# 9. Label fields
# ============================================================
ref_adata.obs["CellType"] = ref_adata.obs["cell_type"].astype(str).copy()
ref_adata.obs["CellType"] = ref_adata.obs["CellType"].astype("category")
ref_adata.obs["celltype"] = ref_adata.obs["CellType"].cat.codes

categories = list(ref_adata.obs["CellType"].cat.categories)
cell_type_dict = {i: ct for i, ct in enumerate(categories)}

print("cell type dict:")
print(cell_type_dict)


# ============================================================
# 10. Build SpaJoint object
# ============================================================
print("\n[Stage] Create SpaJoint object")

spajoint = SpaJoint(
    ref_ds=ref_adata,
    inf_ds=inf_adata,
    save_dir=SAVE_DIR,
    batch_size=SAFE_BATCH_SIZE,
    n_neighbor=N_NEIGHBORS,
    lr=0.001,
    epochs=FORMAL_EPOCHS,
    embedding_size=64,
    momentum=0.9,
    use_cuda=USE_CUDA,
    threads=1,
    seed=SEED,
)

patch_spajoint_batch_attrs(spajoint, batch_size=SAFE_BATCH_SIZE)


# ============================================================
# 11. Prepare DataLoader
# ============================================================
print("\n[Stage] PrepareDataLoader_stage")

spajoint.PrepareDataLoader_stage(
    ref_batch_size=SAFE_BATCH_SIZE,
    inf_batch_size=SAFE_BATCH_SIZE,
)

print_loader_lengths(spajoint)
patch_training_iters(spajoint, formal_iters=FORMAL_TRAINING_ITERS)


# ============================================================
# 12. Build network
# ============================================================
print("\n[Stage] BuildNet_stage")
spajoint.BuildNet_stage()


# ============================================================
# 13. Training
# ============================================================
print("\n[Stage] TrainingProcessStage")
print("FORMAL_EPOCHS =", FORMAL_EPOCHS)
print("FORMAL_TRAINING_ITERS =", FORMAL_TRAINING_ITERS)
print("Total update steps roughly =", FORMAL_EPOCHS * FORMAL_TRAINING_ITERS)
print("USE_CUDA =", USE_CUDA)

try:
    spajoint.TrainingProcessStage()
except Exception as e:
    print("\n[ERROR] SpaJoint training failed.")
    print("training_iters =", getattr(spajoint, "training_iters", None))

    if hasattr(spajoint, "ref_trainloader"):
        print("ref_trainloader len =", len(spajoint.ref_trainloader))
    if hasattr(spajoint, "inf_trainloader"):
        print("inf_trainloader len =", len(spajoint.inf_trainloader))

    print("Original error:")
    print(e)
    raise e


# ============================================================
# 14. Extract prediction
# ============================================================
print("\n[Stage] Extract prediction")

pred, spot_names = extract_prediction_from_spajoint(spajoint)

print("raw pred shape:", pred.shape)
print("n spot names:", len(spot_names))

if pred.shape[0] != len(spot_names):
    raise ValueError("Prediction rows do not match spot number. pred shape = {}, n spots = {}".format(pred.shape, len(spot_names)))

if pred.shape[1] != len(cell_type_dict):
    print("[Warning] pred columns != number of cell types.")
    print("pred shape:", pred.shape)
    print("n cell types:", len(cell_type_dict))


# ============================================================
# 15. Save prediction
# ============================================================
celltype_density = pd.DataFrame(
    pred,
    index=spot_names,
    columns=[cell_type_dict[i] for i in range(pred.shape[1])]
)

celltype_density = row_normalize_df(celltype_density)
celltype_density = reorder_columns_like_reference(celltype_density)
celltype_density = row_normalize_df(celltype_density)

local_out = os.path.join(SAVE_DIR, "spajoint_result_100ep_50iters_generic_self2000.csv")
celltype_density.to_csv(local_out)
celltype_density.to_csv(OUT_CSV)
celltype_density.to_csv(OUT_CSV_BACKUP)

print("\nDONE SpaJoint formal self2000 benchmark")
print("local saved to:", local_out)
print("benchmark saved to:", OUT_CSV)
print("backup saved to:", OUT_CSV_BACKUP)
print("shape:", celltype_density.shape)
print(celltype_density.head())
