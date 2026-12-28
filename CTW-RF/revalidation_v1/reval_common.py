#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CTW-RF 修正版复验的公共函数：读取官方 seqFISH+ cortex-SVZ 文件、核对三份文件的对应关系、
哈希，以及“原样执行历史 2000 伪位点建库脚本、只替换输入输出目录”。

本目录下的脚本不修改任何历史文件，只读取它们。
"""
from __future__ import annotations

import glob
import hashlib
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CTW_ROOT = HERE.parent
EXPERIMENTS = CTW_ROOT / "experiments"
SNAPSHOT = CTW_ROOT / "source-snapshot"
HIST_BUILDER = SNAPSHOT / "data" / "groundtruth" / "build_cortex_svz_benchmark.py"
HIST_BUILDER_2000 = (SNAPSHOT / "data" / "groundtruth" / "self_benchmark_cortex_svz_2000spots"
                     / "build_self_benchmark_2000spots.py")
# 2026-12-29 写本目录时仓库快照中两份历史建库脚本的 SHA256
HIST_SHA = {
    "build_cortex_svz_benchmark.py": "9a1531216a37053db4250801e9b40cb7f77a9316f251fd019c4c78f139b3da37",
    "build_self_benchmark_2000spots.py": "6e4cc8d445905e93b2c0ddf4f1f8460424fcff63c7a328c2d40311f7c1af9144",
}
OFFICIAL_FILES = ("cortex_svz_cellcentroids.csv", "cortex_svz_cell_type_annotations.csv",
                  "cortex_svz_counts.csv")
BIN_SIZE = 250
MIN_CELLS_PER_SPOT = 2

DEFAULT_OFFICIAL = Path(r"D:\Research\STdeconv_benchmark\data\groundtruth")
DEFAULT_HIST = DEFAULT_OFFICIAL / "self_benchmark_cortex_svz"
DEFAULT_HIST_2000 = DEFAULT_OFFICIAL / "self_benchmark_cortex_svz_2000spots"
DEFAULT_ROOT = Path(r"D:\Research\STdeconv_benchmark\revalidation_v1")


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def file_info(path) -> dict:
    p = Path(path)
    if not p.is_file():
        return {"path": str(p), "exists": False}
    st = p.stat()
    return {"path": str(p), "exists": True, "bytes": st.st_size,
            "mtime": pd.Timestamp(st.st_mtime, unit="s").strftime("%Y-%m-%d %H:%M:%S"),
            "sha256": sha256(p)}


def find_official(folder) -> dict:
    """在目录下（含子目录）找到三个官方文件；同名文件多于一份时报错。"""
    found = {}
    for name in OFFICIAL_FILES:
        hits = [p for p in glob.glob(os.path.join(str(folder), "**", name), recursive=True)
                if "self_benchmark" not in p and "revalidation" not in p]
        direct = os.path.join(str(folder), name)
        if os.path.isfile(direct):
            hits = [direct]
        if len(hits) != 1:
            raise FileNotFoundError(f"{name}: 在 {folder} 下找到 {len(hits)} 份，应恰好 1 份")
        found[name] = hits[0]
    return found


def load_official(folder):
    """读入三份官方文件并做结构检查。返回 (centroids, annotations, counts, 文件信息)。"""
    paths = find_official(folder)
    cen = pd.read_csv(paths[OFFICIAL_FILES[0]])
    ann = pd.read_csv(paths[OFFICIAL_FILES[1]])
    cnt = pd.read_csv(paths[OFFICIAL_FILES[2]])
    n = len(cnt)
    need = {"Field of View", "Cell ID", "X", "Y", "Region"}
    if not need.issubset(cen.columns) or not {"index", "louvain"}.issubset(ann.columns):
        raise ValueError("官方文件列名与预期不符")
    if len(cen) != n or len(ann) != n:
        raise ValueError(f"三份文件行数不一致: {len(cen)}, {len(ann)}, {n}")
    if not (ann["index"].to_numpy() == np.arange(n)).all():
        raise ValueError("注释文件的 index 列不是 0..n-1 的连续行号")
    if not (np.diff(cen["Field of View"].to_numpy()) >= 0).all():
        raise ValueError("坐标文件未按视野排序")
    for fov, g in cen.groupby("Field of View"):
        if not (g["Cell ID"].to_numpy() == np.arange(1, len(g) + 1)).all():
            raise ValueError(f"视野 {fov} 的 Cell ID 不是 1..n 的连续编号")
    if cnt.columns.has_duplicates:
        raise ValueError("表达矩阵基因名重复")
    arr = cnt.to_numpy(dtype=float)
    if not np.isfinite(arr).all() or arr.min() < 0:
        raise ValueError("表达矩阵含非法值")
    info = {k: file_info(v) for k, v in paths.items()}
    return cen, ann, cnt, info


def cell_uid(cen) -> pd.Series:
    return "FOV" + cen["Field of View"].astype(str) + "_C" + cen["Cell ID"].astype(str)


def spot_id(cen) -> pd.Series:
    return ("FOV" + cen["Field of View"].astype(str)
            + "_X" + np.floor(cen["X"] / BIN_SIZE).astype(int).astype(str)
            + "_Y" + np.floor(cen["Y"] / BIN_SIZE).astype(int).astype(str))


def keep_mask(cen) -> np.ndarray:
    """与历史脚本相同的空间筛选：格子里至少 2 个细胞。只依赖坐标文件。"""
    sid = spot_id(cen)
    size = sid.value_counts()
    return sid.isin(size[size >= MIN_CELLS_PER_SPOT].index).to_numpy()


def row_hashes(arr) -> np.ndarray:
    a = np.ascontiguousarray(np.asarray(arr, dtype=np.float32))
    return np.array([hashlib.sha1(r.tobytes()).hexdigest() for r in a])


def _nmi(a, b) -> float:
    ct = pd.crosstab(a, b).to_numpy().astype(float)
    p = ct / ct.sum()
    pa, pb = p.sum(1, keepdims=True), p.sum(0, keepdims=True)
    nz = p > 0
    mi = (p[nz] * np.log(p[nz] / (pa @ pb)[nz])).sum()
    ent = lambda q: -(q[q > 0] * np.log(q[q > 0])).sum()
    return float(mi / np.sqrt(ent(pa) * ent(pb)))


def correspondence_evidence(cen, ann, cnt, n_perm=200, seed=0) -> dict:
    """用数据本身检验“三份文件按行顺序对应”。

    表达-注释：Louvain 类别由表达聚类得到，对应正确时表达近邻应多为同类；
    坐标-注释：类别应与脑区（Region）相关。
    两者都与随机置换、与“注释整体错开一行”比较。
    """
    rng = np.random.default_rng(seed)
    x = cnt.to_numpy(dtype=float)
    x = np.log1p(x / x.sum(1, keepdims=True) * 1e4)
    x = x[:, np.argsort(-x.var(0))[:2000]]
    x = x - x.mean(0)
    u, s, _ = np.linalg.svd(x, full_matrices=False)
    z = u[:, :30] * s[:30]
    d = ((z[:, None] - z[None]) ** 2).sum(-1)
    np.fill_diagonal(d, np.inf)
    nn = np.argsort(d, 1)[:, :10]
    lab = ann["louvain"].to_numpy()
    purity = lambda l: float((l[nn] == l[:, None]).mean())
    perm = [purity(rng.permutation(lab)) for _ in range(n_perm)]
    reg = cen["Region"].to_numpy()
    perm_nmi = [_nmi(reg, rng.permutation(lab)) for _ in range(n_perm)]
    reg_purity = lambda r: float((r[nn] == r[:, None]).mean())
    perm_reg = [reg_purity(rng.permutation(reg)) for _ in range(n_perm)]
    out = {
        "expr_vs_annotation_knn_purity_row_order": purity(lab),
        "expr_vs_annotation_knn_purity_permuted_max": float(np.max(perm)),
        "expr_vs_annotation_knn_purity_shift1": purity(np.roll(lab, 1)),
        "expr_vs_annotation_knn_purity_fov_local_id": purity(lab[cen["Cell ID"].to_numpy() - 1]),
        "region_vs_annotation_nmi_row_order": _nmi(reg, lab),
        "region_vs_annotation_nmi_permuted_max": float(np.max(perm_nmi)),
        "expr_vs_region_knn_purity_row_order": reg_purity(reg),
        "expr_vs_region_knn_purity_permuted_max": float(np.max(perm_reg)),
    }
    out["pass"] = bool(
        out["expr_vs_annotation_knn_purity_row_order"] > 2 * out["expr_vs_annotation_knn_purity_permuted_max"]
        and out["expr_vs_annotation_knn_purity_row_order"] > 2 * out["expr_vs_annotation_knn_purity_shift1"]
        and out["region_vs_annotation_nmi_row_order"] > 2 * out["region_vs_annotation_nmi_permuted_max"]
        and out["expr_vs_region_knn_purity_row_order"] > out["expr_vs_region_knn_purity_permuted_max"])
    return out


def historical_reproduction(cen, ann, cnt):
    """按历史建库脚本的逻辑逐步复现（含两处错误），不写文件。

    返回 (meta, expr)：meta 为导出的标签行，expr 为导出的表达行（带 cell_id 列，指向官方行号+1）。
    """
    n = len(cnt)
    a = ann.copy()
    a["cell_id"] = a["index"] + 1
    c = cnt.copy()
    c["cell_id"] = np.arange(1, n + 1)
    meta = cen.merge(a[["cell_id", "louvain"]], left_on="Cell ID", right_on="cell_id", how="inner")
    c = c.merge(meta[["cell_id"]], on="cell_id", how="inner")
    meta = meta.sort_values("cell_id").reset_index(drop=True)
    c = c.sort_values("cell_id").reset_index(drop=True)
    meta["spot_id"] = spot_id(meta)
    size = meta["spot_id"].value_counts()
    meta = meta[meta["spot_id"].isin(size[size >= MIN_CELLS_PER_SPOT].index)].reset_index(drop=True)
    expr = c.loc[meta.index].copy()
    meta["label"] = "L" + meta["louvain"].astype(str)
    meta["cell_uid"] = "FOV" + meta["Field of View"].astype(str) + "_C" + meta["cell_id"].astype(str)
    return meta, expr


def exec_hist_builder_2000(src_dir, out_dir) -> dict:
    """原样执行历史 2000 伪位点建库脚本，只把 SRC_DIR、OUT_DIR 两行换成给定目录。返回脚本的变量表。"""
    got = sha256(HIST_BUILDER_2000)
    if got != HIST_SHA["build_self_benchmark_2000spots.py"]:
        raise ValueError("历史 2000 伪位点建库脚本已变化，SHA256=" + got)
    text = HIST_BUILDER_2000.read_text(encoding="utf-8")
    for var, value in (("SRC_DIR", src_dir), ("OUT_DIR", out_dir)):
        line = var + " = " + repr(str(value))
        text, k = re.subn(r"(?m)^" + var + r" = r\".*\"\s*$", lambda m, line=line: line, text)
        if k != 1:
            raise ValueError("历史脚本中未能唯一定位 " + var)
    ns = {"__name__": "hist_builder_2000"}
    exec(compile(text, str(HIST_BUILDER_2000), "exec"), ns)
    return ns
