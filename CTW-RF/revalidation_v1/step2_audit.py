#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自动审计（只读）。任何一项不通过，退出码为 1。

  python step2_audit.py benchmark <数据目录> --official <官方三文件目录>
      逐行核对导出的单细胞表达、标签、坐标与官方文件是否属于同一个细胞；
      核对分格伪位点的表达与参考组成能否由成员细胞重算出来。
  python step2_audit.py partition <三向划分结果目录> --source <修正版数据目录>
      核对参考、校准、测试三部分之间既没有相同的细胞编号，也没有相同的表达向量；
      核对每个伪位点的表达、参考组成与成员表一致，成员只来自所属部分。
  python step2_audit.py spots2000 <2000 伪位点目录> --source <修正版数据目录>
      核对会议稿协议数据：参考细胞与修正版一致，重新执行历史建库脚本能逐元素得到同一份数据。

对历史目录运行 benchmark 审计应当失败，这正是这份审计要抓的错误。
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

import reval_common as rc


class Report:
    def __init__(self, title):
        self.title, self.rows = title, []

    def add(self, name, ok, detail=""):
        self.rows.append({"check": name, "pass": bool(ok), "detail": str(detail)})
        print(("  通过  " if ok else "  未通过 ") + name + ("  | " + str(detail) if detail != "" else ""), flush=True)

    @property
    def ok(self):
        return all(r["pass"] for r in self.rows)

    def dump(self, path=None):
        out = {"audit": self.title, "pass": self.ok, "checks": self.rows}
        if path:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            Path(path).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        return out


def read_reference(folder):
    counts = pd.read_csv(Path(folder) / "sc_reference_counts.csv", index_col=0)
    labels = pd.read_csv(Path(folder) / "sc_reference_labels.csv", index_col=0)
    counts.index = counts.index.astype(str)
    labels.index = labels.index.astype(str)
    return counts, labels


def audit_benchmark(folder, official, rep=None) -> Report:
    rep = rep or Report("benchmark " + str(folder))
    cen, ann, cnt, _ = rc.load_official(official)
    evidence = rc.correspondence_evidence(cen, ann, cnt)
    rep.add("官方三文件按行顺序对应（数据检验）", evidence["pass"],
            {k: round(v, 3) for k, v in evidence.items() if k != "pass"})
    counts, labels = read_reference(folder)
    rep.add("表达与标签的细胞编号一致且同序", counts.index.equals(labels.index),
            f"{len(counts)} / {len(labels)} 行")
    rep.add("细胞编号不重复", counts.index.is_unique)
    uid = rc.cell_uid(cen)
    pos = pd.Series(np.arange(len(cen)), index=uid.to_numpy())
    known = counts.index.isin(pos.index)
    rep.add("细胞编号都能在官方坐标文件中定位（FOV+视野内编号）", known.all(), f"{int(known.sum())}/{len(counts)}")
    if not known.all() or not counts.index.equals(labels.index):
        return rep
    rows = pos.loc[counts.index].to_numpy()
    rep.add("基因顺序与官方表达矩阵相同", list(counts.columns) == list(cnt.columns))
    arr = counts.to_numpy(dtype=np.float32)
    n_unique = len(set(rc.row_hashes(arr)))
    rep.add("表达行互不相同", n_unique == len(arr), f"不同的表达行 {n_unique}/{len(arr)}")
    same = (arr == cnt.to_numpy(dtype=np.float32)[rows]).all(axis=1) if list(counts.columns) == list(cnt.columns) \
        else np.zeros(len(arr), bool)
    rep.add("每一行表达都等于官方矩阵中同一细胞的那一行", same.all(), f"{int(same.sum())}/{len(arr)}")
    true_label = ("L" + ann["louvain"].astype(str)).to_numpy()[rows]
    agree = labels["label"].astype(str).to_numpy() == true_label
    rep.add("每一行标签都等于官方注释中同一细胞的类别", agree.all(), f"{int(agree.sum())}/{len(arr)}")
    if {"X", "Y", "Region"}.issubset(labels.columns):
        xy = np.allclose(labels[["X", "Y"]].to_numpy(float), cen[["X", "Y"]].to_numpy(float)[rows]) and \
            (labels["Region"].to_numpy() == cen["Region"].to_numpy()[rows]).all()
        rep.add("坐标与脑区等于官方文件中同一细胞的记录", xy)
    keep = rc.keep_mask(cen)
    rep.add("保留的细胞恰为空间筛选后的全部细胞", set(rows) == set(np.flatnonzero(keep)),
            f"{len(set(rows))} 个，官方筛选后 {int(keep.sum())} 个")
    n_types = labels["label"].nunique()
    expect_types = pd.Series(true_label).nunique()
    size = labels["label"].value_counts()
    rep.add("类别数与官方注释一致", n_types == expect_types,
            f"{n_types} 类（官方 {expect_types} 类），最小类 {int(size.min())} 个细胞")
    gt_path = Path(folder) / "pseudo_spot_ground_truth.csv"
    ex_path = Path(folder) / "pseudo_spot_expression.csv"
    if gt_path.is_file() and ex_path.is_file() and len(pd.read_csv(gt_path, usecols=[0])) < 1000:
        sid = rc.spot_id(cen).to_numpy()[rows]
        gt = pd.read_csv(gt_path, index_col=0)
        want = pd.crosstab(sid, true_label)
        want = want.div(want.sum(1), axis=0)
        ok = set(gt.index) == set(want.index) and set(gt.columns) == set(want.columns) and \
            np.allclose(gt.loc[want.index, want.columns].to_numpy(), want.to_numpy())
        rep.add("分格伪位点的参考组成可由官方注释重算", ok, f"{len(gt)} 个伪位点")
        ex = pd.read_csv(ex_path, index_col=0)
        tot = pd.DataFrame(cnt.to_numpy(dtype=np.float64)[rows]).groupby(sid).sum()
        ok = set(ex.index) == set(tot.index) and np.allclose(ex.loc[tot.index].to_numpy(dtype=float), tot.to_numpy())
        rep.add("分格伪位点的表达等于成员细胞官方表达之和", ok)
    return rep


def audit_partition(result_dir, source, rep=None) -> Report:
    rep = rep or Report("partition " + str(result_dir))
    result_dir = Path(result_dir)
    counts, labels = read_reference(source)
    part = pd.read_csv(result_dir / "source_cell_partition.csv", dtype=str)
    rep.add("每个细胞只属于一个部分", part.source_cell_id.is_unique, f"{len(part)} 个细胞")
    rep.add("划分覆盖全部来源细胞", set(part.source_cell_id) == set(counts.index))
    hashes = pd.Series(rc.row_hashes(counts.to_numpy()), index=counts.index)
    groups = {k: set(g.source_cell_id) for k, g in part.groupby("partition")}
    names = ("reference", "train_donor", "test_donor")
    rep.add("三部分齐全", set(groups) == set(names), {k: len(v) for k, v in groups.items()})
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            shared_id = groups[a] & groups[b]
            shared_expr = set(hashes.loc[list(groups[a])]) & set(hashes.loc[list(groups[b])])
            rep.add(f"{a} 与 {b}：无共同细胞、无相同表达向量", not shared_id and not shared_expr,
                    f"共同细胞 {len(shared_id)}，相同表达向量 {len(shared_expr)}")
    lab = labels["label"].astype(str)
    rep.add("划分表中的类别等于数据目录中的标签",
            (part.set_index("source_cell_id").cell_type == lab.loc[part.source_cell_id].to_numpy()).all())
    x = counts.to_numpy(dtype=np.float64)
    pos = pd.Series(np.arange(len(counts)), index=counts.index)
    for scenario in sorted(p.name for p in result_dir.iterdir() if (p / "ground_truth_and_membership").is_dir()):
        truth_dir = result_dir / scenario / "ground_truth_and_membership"
        for split, donor in (("train", "train_donor"), ("test", "test_donor")):
            mem = pd.read_csv(truth_dir / (split + "_membership.csv"), dtype=str)
            truth = pd.read_csv(truth_dir / (split + "_truth.csv"), index_col=0)
            tag = scenario + "/" + split
            rep.add(tag + "：成员细胞只来自 " + donor, set(mem.source_cell_id) <= groups[donor],
                    f"用到 {mem.source_cell_id.nunique()} 个细胞")
            comp = pd.crosstab(mem.spot_id, lab.loc[mem.source_cell_id].to_numpy())
            comp = comp.div(comp.sum(1), axis=0).reindex(index=truth.index, columns=truth.columns, fill_value=0.0)
            rep.add(tag + "：参考组成可由成员表和标签重算", np.allclose(comp.to_numpy(), truth.to_numpy()))
            expr = pd.read_csv(result_dir / scenario / split / "pseudo_spot_expression.csv", index_col=0)
            total = pd.DataFrame(x[pos.loc[mem.source_cell_id].to_numpy()]).groupby(mem.spot_id.to_numpy()).sum()
            rep.add(tag + "：伪位点表达等于成员细胞表达之和",
                    np.allclose(expr.loc[total.index].to_numpy(dtype=float), total.to_numpy()))
            ref_ids = pd.read_csv(result_dir / scenario / split / "sc_reference_counts.csv", usecols=[0], dtype=str)
            rep.add(tag + "：方法输入中的参考细胞恰为 reference 部分", set(ref_ids.iloc[:, 0]) == groups["reference"])
            leaked = [f.name for f in (result_dir / scenario / split).glob("*truth*")]
            rep.add(tag + "：方法输入目录中没有参考组成文件", not leaked, leaked)
    return rep


def audit_spots2000(folder, source, rep=None, replay=True) -> Report:
    rep = rep or Report("spots2000 " + str(folder))
    folder = Path(folder)
    counts, labels = read_reference(source)
    c2, l2 = read_reference(folder)
    rep.add("参考细胞与修正版数据目录逐元素相同",
            c2.index.equals(counts.index) and np.array_equal(c2.to_numpy(), counts.to_numpy())
            and (l2["label"].astype(str).to_numpy() == labels["label"].astype(str).to_numpy()).all())
    gt = pd.read_csv(folder / "pseudo_spot_ground_truth.csv", index_col=0)
    rep.add("2000 个伪位点，类别集合等于参考标签的类别集合",
            len(gt) == 2000 and set(gt.columns) == set(labels["label"].astype(str)), f"{gt.shape}")
    rep.add("参考组成每行和为 1", np.allclose(gt.sum(1).to_numpy(), 1.0))
    if replay:
        with tempfile.TemporaryDirectory() as tmp:
            ns = rc.exec_hist_builder_2000(source, tmp)
        expr = pd.read_csv(folder / "pseudo_spot_expression.csv", index_col=0)
        rep.add("重新执行历史建库脚本得到逐元素相同的表达",
                np.array_equal(expr.to_numpy(dtype=np.float32), ns["pseudo_expr"].to_numpy(dtype=np.float32)))
        rep.add("重新执行历史建库脚本得到相同的参考组成",
                np.allclose(gt[ns["pseudo_gt"].columns].to_numpy(), ns["pseudo_gt"].to_numpy()))
    return rep


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind", choices=("benchmark", "partition", "spots2000"))
    p.add_argument("target", type=Path)
    p.add_argument("--official", type=Path, default=rc.DEFAULT_OFFICIAL)
    p.add_argument("--source", type=Path, default=rc.DEFAULT_ROOT / "data" / "self_benchmark_cortex_svz_fixed")
    p.add_argument("--json", type=Path, default=None, help="把审计结果另存为 JSON")
    a = p.parse_args()
    print("审计", a.kind, a.target, flush=True)
    if a.kind == "benchmark":
        rep = audit_benchmark(a.target, a.official)
    elif a.kind == "partition":
        rep = audit_partition(a.target, a.source)
    else:
        rep = audit_spots2000(a.target, a.source)
    rep.dump(a.json)
    print("审计结论：", "全部通过" if rep.ok else "存在未通过项", flush=True)
    sys.exit(0 if rep.ok else 1)


if __name__ == "__main__":
    main()
