import os
import numpy as np
import pandas as pd
import scanpy as sc

from CellDART import da_cellfraction
from CellDART.utils import random_mix


# =========================
# 0. 路径配置
# =========================
BASE_DIR = r"D:\Research\STdeconv_benchmark\data\groundtruth\self_benchmark_cortex_svz_2000spots"
OUT_DIR = os.path.join(BASE_DIR, "predictions")
OUT_CSV = os.path.join(OUT_DIR, "CellDART_self_benchmark.csv")

os.makedirs(OUT_DIR, exist_ok=True)

# =========================
# 1. 超参数（沿用你原始 baseline）
# =========================
SEED = 0
NMIX = 8
N_PSEUDO = 20000
ALPHA = 1
ALPHA_LR = 5
EMB_DIM = 64
BATCH_SIZE = 32
N_ITERATIONS = 3000
INITIAL_TRAIN_EPOCHS = 10
N_HVG = 3000

np.random.seed(SEED)
sc.settings.verbosity = 2
sc.set_figure_params(facecolor="white", figsize=(8, 8))


# =========================
# 2. 工具函数
# =========================
def ensure_dense(x):
    if isinstance(x, np.ndarray):
        return x
    return x.toarray()

def log_minmaxscale(arr: np.ndarray) -> np.ndarray:
    arr = np.asarray(arr, dtype=np.float32)
    arr = np.log1p(arr)
    row_min = np.min(arr, axis=1, keepdims=True)
    row_max = np.max(arr, axis=1, keepdims=True)
    denom = row_max - row_min
    denom[denom == 0] = 1.0
    return (arr - row_min) / denom

def normalize_gene_names(names):
    x = pd.Index(names).astype(str)
    x = x.str.replace(r"\..*$", "", regex=True)   # 去掉 ENSG.xxx 这类后缀
    x = x.str.strip()
    x = x.str.upper()
    x = x.str.replace(r"^X(?=[0-9])", "", regex=True)  # 去掉 csv 给数字开头基因加的 X
    x = x[x != ""]
    x = x[x.str.lower() != "nan"]
    x = x[x.str.lower() != "none"]
    x = x[x.str.lower() != "gene"]
    return pd.Index(x)

def reorder_columns_like_reference(df: pd.DataFrame) -> pd.DataFrame:
    """
    如果 predictions 目录里已有 CARD_self_benchmark.csv，
    就按它的列顺序对齐；没有就保留当前顺序。
    """
    ref_path = os.path.join(OUT_DIR, "CARD_self_benchmark.csv")
    if os.path.exists(ref_path):
        ref = pd.read_csv(ref_path, index_col=0)
        common = [c for c in ref.columns if c in df.columns]
        others = [c for c in df.columns if c not in common]
        return df[common + others]
    return df


# =========================
# 3. 读取 self benchmark 数据
# =========================
# 空间表达：spot x gene
st_df = pd.read_csv(
    os.path.join(BASE_DIR, "pseudo_spot_expression.csv"),
    index_col=0
)

# 空间坐标：用于对齐 spot 顺序（baseline 本身不直接用坐标训练）
loc_df = pd.read_csv(
    os.path.join(BASE_DIR, "pseudo_spot_locations.csv"),
    index_col=0
)

# 单细胞参考表达：cell x gene
sc_df = pd.read_csv(
    os.path.join(BASE_DIR, "sc_reference_counts.csv"),
    index_col=0
)

# 单细胞标签：index = cell_uid，列里有 label
sc_anno = pd.read_csv(
    os.path.join(BASE_DIR, "sc_reference_labels.csv"),
    index_col=0
)

print("st_df shape =", st_df.shape)
print("loc_df shape =", loc_df.shape)
print("sc_df shape =", sc_df.shape)
print("sc_anno shape =", sc_anno.shape)

if "label" not in sc_anno.columns:
    raise ValueError("sc_reference_labels.csv 中没有 'label' 列。")


# =========================
# 4. 对齐 cells
# =========================
sc_df.index = sc_df.index.astype(str)
sc_anno.index = sc_anno.index.astype(str)

common_cells = sc_df.index.intersection(sc_anno.index)
print("n common cells =", len(common_cells))

if len(common_cells) == 0:
    raise ValueError("No common cells between sc_reference_counts and sc_reference_labels.")

sc_df = sc_df.loc[common_cells].copy()
sc_anno = sc_anno.loc[common_cells].copy()


# =========================
# 5. 基因名标准化 + 交集
# =========================
st_df.columns = normalize_gene_names(st_df.columns)
sc_df.columns = normalize_gene_names(sc_df.columns)

# 去重
st_df = st_df.loc[:, ~st_df.columns.duplicated()].copy()
sc_df = sc_df.loc[:, ~sc_df.columns.duplicated()].copy()

common_genes = pd.Index(sc_df.columns).intersection(pd.Index(st_df.columns))
print("n common genes =", len(common_genes))

if len(common_genes) == 0:
    raise ValueError("No common genes between scRNA and spatial data.")

# CellDART 中：
# sc: cells x genes
# sp: spots x genes
sc_use = sc_df.loc[:, common_genes].copy()
sp_use = st_df.loc[:, common_genes].copy()

print("sc_use shape (cells x genes) =", sc_use.shape)
print("sp_use shape (spots x genes) =", sp_use.shape)


# =========================
# 6. 对齐 spots（按 pseudo_spot_locations）
# =========================
sp_use.index = sp_use.index.astype(str)
loc_df.index = loc_df.index.astype(str)

common_spots = sp_use.index.intersection(loc_df.index)
print("n common spots =", len(common_spots))

if len(common_spots) == 0:
    raise ValueError("No common spots between pseudo_spot_expression and pseudo_spot_locations.")

sp_use = sp_use.loc[common_spots].copy()
loc_df = loc_df.loc[common_spots].copy()


# =========================
# 7. 建 AnnData 并做与原 baseline 相同的预处理
# =========================
adata_sc = sc.AnnData(sc_use.values)
adata_sc.obs_names = sc_use.index.astype(str)
adata_sc.var_names = sc_use.columns.astype(str)
adata_sc.obs["celltype"] = sc_anno.loc[adata_sc.obs_names, "label"].astype(str).values

adata_sp = sc.AnnData(sp_use.values)
adata_sp.obs_names = sp_use.index.astype(str)
adata_sp.var_names = sp_use.columns.astype(str)

# 跟你原始 baseline 一样：sc 先 normalize_total + log1p + HVG
sc.pp.normalize_total(adata_sc)
sc.pp.log1p(adata_sc)
sc.pp.highly_variable_genes(adata_sc, n_top_genes=min(N_HVG, adata_sc.n_vars), flavor="seurat")

hvg = adata_sc.var_names[adata_sc.var["highly_variable"]].tolist()
inter_genes = [g for g in hvg if g in set(adata_sp.var_names)]
if len(inter_genes) < 200:
    inter_genes = list(pd.Index(adata_sc.var_names).intersection(pd.Index(adata_sp.var_names)))

print("n inter_genes used =", len(inter_genes))

adata_sc_use = adata_sc[:, inter_genes].copy()
adata_sp_use = adata_sp[:, inter_genes].copy()


# =========================
# 8. 标签编码
# =========================
lab_sc = adata_sc_use.obs["celltype"].astype(str).values
unique_classes = list(pd.unique(lab_sc))
class_to_id = {c: i for i, c in enumerate(unique_classes)}
id_to_class = {i: c for c, i in class_to_id.items()}
lab_sc_num = np.asarray([class_to_id[x] for x in lab_sc], dtype=int)

print("classes =", unique_classes)
print("n classes =", len(unique_classes))


# =========================
# 9. CellDART 核心训练流程
# =========================
mat_sc = ensure_dense(adata_sc_use.X)   # cells x genes
mat_sp = ensure_dense(adata_sp_use.X)   # spots x genes

sc_mix, lab_mix = random_mix(
    mat_sc,
    lab_sc_num,
    nmix=NMIX,
    n_samples=N_PSEUDO
)

sc_mix_s = log_minmaxscale(sc_mix)
mat_sp_s = log_minmaxscale(mat_sp)

embs, clssmodel = da_cellfraction.train(
    sc_mix_s,
    lab_mix,
    mat_sp_s,
    alpha=ALPHA,
    alpha_lr=ALPHA_LR,
    emb_dim=EMB_DIM,
    batch_size=BATCH_SIZE,
    n_iterations=N_ITERATIONS,
    initial_train=True,
    initial_train_epochs=INITIAL_TRAIN_EPOCHS
)

pred_sp = clssmodel.predict(mat_sp_s)


# =========================
# 10. 写成 self benchmark 结果格式
# =========================
pred_sp_df = pd.DataFrame(
    pred_sp,
    index=adata_sp_use.obs_names,
    columns=[id_to_class[i] for i in range(pred_sp.shape[1])]
)

# 按 CARD_self_benchmark.csv 的列顺序对齐
pred_sp_df = reorder_columns_like_reference(pred_sp_df)

# 行归一化（保险）
row_sums = pred_sp_df.sum(axis=1)
row_sums[row_sums == 0] = 1.0
pred_sp_df = pred_sp_df.div(row_sums, axis=0)

pred_sp_df.to_csv(OUT_CSV)

print("DONE")
print("saved to:", OUT_CSV)
print("pred_sp_df shape =", pred_sp_df.shape)
print(pred_sp_df.head())