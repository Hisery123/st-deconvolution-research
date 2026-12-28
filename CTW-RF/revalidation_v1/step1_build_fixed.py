#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修正版 seqFISH+ cortex-SVZ 评价数据。

与历史建库脚本 build_cortex_svz_benchmark.py 相比只改两处，其余（250 像素分格、
至少 2 个细胞的格子、输出文件名和列）保持不变：
  1. 三份官方文件按行顺序对应，不再用视野内的 Cell ID 关联全局注释；
  2. 空间筛选用同一个布尔掩码同时作用于标签和表达，不再用重置后的索引取表达。

输出写到新的目录，目录已存在则拒绝运行；建好后立即自动审计，审计不通过则不保留成品目录。

  python step1_build_fixed.py --official <官方三文件目录> --out <新目录>
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import reval_common as rc
import step2_audit as audit


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--official", type=Path, default=rc.DEFAULT_OFFICIAL)
    p.add_argument("--out", type=Path, default=rc.DEFAULT_ROOT / "data" / "self_benchmark_cortex_svz_fixed")
    a = p.parse_args()
    out = a.out
    tmp = out.with_name(out.name + ".building")
    if out.exists() or tmp.exists():
        sys.exit(f"目标目录已存在，拒绝覆盖：{out if out.exists() else tmp}")
    for hist in (rc.DEFAULT_HIST, rc.DEFAULT_HIST_2000):
        if out.resolve() == hist.resolve() or hist.resolve() in out.resolve().parents:
            sys.exit("输出目录不能位于历史数据目录内")

    cen, ann, cnt, info = rc.load_official(a.official)
    meta = cen.copy()
    meta["global_row"] = np.arange(len(meta))
    meta["cell_id"] = meta["Cell ID"]
    meta["louvain"] = ann["louvain"].to_numpy()          # 修正 1：按行顺序对应
    meta["spot_id"] = rc.spot_id(meta)
    keep = rc.keep_mask(cen)
    meta = meta.loc[keep].reset_index(drop=True)
    counts = cnt.loc[keep].reset_index(drop=True)        # 修正 2：同一个掩码
    assert len(meta) == len(counts)
    genes = list(counts.columns)

    with_spot = counts.copy()
    with_spot["spot_id"] = meta["spot_id"].to_numpy()
    spot_expr = with_spot.groupby("spot_id", sort=False).sum()
    spot_loc = meta.groupby("spot_id", sort=False).agg(
        fov=("Field of View", "first"), x=("X", "mean"), y=("Y", "mean"), n_cells=("spot_id", "size"))
    meta["louvain_str"] = "L" + meta["louvain"].astype(str)
    spot_gt_count = pd.crosstab(meta["spot_id"], meta["louvain_str"])
    spot_gt_prop = spot_gt_count.div(spot_gt_count.sum(axis=1), axis=0)
    meta["cell_uid"] = rc.cell_uid(meta)
    sc_counts = counts[genes].copy()
    sc_counts.index = meta["cell_uid"].astype(str)
    sc_labels = meta[["cell_uid", "cell_id", "louvain_str", "Region", "Field of View", "X", "Y"]].copy()
    sc_labels = sc_labels.rename(columns={"louvain_str": "label"})
    sc_labels.index = sc_labels["cell_uid"].astype(str)

    tmp.mkdir(parents=True)
    spot_expr.to_csv(tmp / "pseudo_spot_expression.csv")
    spot_loc.to_csv(tmp / "pseudo_spot_locations.csv")
    spot_gt_prop.to_csv(tmp / "pseudo_spot_ground_truth.csv")
    spot_gt_count.to_csv(tmp / "pseudo_spot_ground_truth_counts.csv")
    sc_counts.to_csv(tmp / "sc_reference_counts.csv")
    sc_labels.to_csv(tmp / "sc_reference_labels.csv")
    meta.to_csv(tmp / "cell_metadata_merged.csv", index=False)
    meta[["cell_uid", "global_row", "Field of View", "cell_id", "louvain_str", "spot_id"]].to_csv(
        tmp / "cell_manifest.csv", index=False)
    size = sc_labels["label"].value_counts()
    (tmp / "build_config.json").write_text(json.dumps({
        "builder": "revalidation_v1/step1_build_fixed.py", "builder_sha256": rc.sha256(__file__),
        "historical_builder_sha256": rc.sha256(rc.HIST_BUILDER),
        "fixes": ["row-order association of counts/centroids/annotations",
                  "one boolean mask applied to both labels and counts"],
        "official_files": info, "BIN_SIZE": rc.BIN_SIZE, "MIN_CELLS_PER_SPOT": rc.MIN_CELLS_PER_SPOT,
        "n_cells": int(len(meta)), "n_genes": len(genes), "n_spots": int(len(spot_expr)),
        "n_cell_types": int(size.size), "cells_per_type": {k: int(v) for k, v in size.sort_index().items()},
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("已写出", len(meta), "个细胞、", size.size, "个类别、", len(spot_expr), "个分格伪位点；开始审计", flush=True)

    rep = audit.audit_benchmark(tmp, a.official)
    rep.dump(tmp / "audit_benchmark.json")
    if not rep.ok:
        failed = tmp.with_name(out.name + ".AUDIT_FAILED")
        tmp.rename(failed)
        sys.exit(f"审计未通过，目录保留为 {failed} 供排查，未生成成品目录")
    tmp.rename(out)
    print("审计全部通过，修正版数据目录：", out, flush=True)


if __name__ == "__main__":
    main()
