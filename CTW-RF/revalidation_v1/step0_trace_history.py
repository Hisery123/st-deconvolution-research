#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""只读追溯：历史导出文件的细胞编号是什么、会议稿用的 2000 伪位点数据是不是由它生成的。

不修改任何历史文件；报告只打印到屏幕，并在 --report 给出时另存一份文本。

  python step0_trace_history.py --report <新目录>\\audit\\step0_trace.txt

回答四个问题：
  A. 历史导出文件里表达、标签两份文件各自的细胞编号，分别等于哪一种编号？
     （用来解释此前复核输出的 “Cell IDs identical: False”）
  B. 历史导出文件能否由仓库保存的建库脚本逐元素复现？
  C. 会议稿使用的 2000 伪位点数据，能否由“历史导出文件 + 仓库保存的 2000 伪位点建库脚本”逐元素复现？
  D. 2000 伪位点目录下有哪些基线预测文件（时间、形状、类别列），实验机上的建库脚本与仓库快照是否同一份？
"""
from __future__ import annotations

import argparse
import io
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import pandas as pd

import reval_common as rc
import step2_audit as audit

LINES = []


def say(*parts):
    text = " ".join(str(x) for x in parts)
    LINES.append(text)
    print(text, flush=True)


def which_id(ids, candidates):
    ids = np.asarray(ids).astype(str)
    hits = [name for name, cand in candidates.items()
            if len(cand) == len(ids) and (np.asarray(cand).astype(str) == ids).all()]
    return hits or ["都不相同"]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--official", type=Path, default=rc.DEFAULT_OFFICIAL)
    p.add_argument("--hist", type=Path, default=rc.DEFAULT_HIST)
    p.add_argument("--hist-2000", type=Path, default=rc.DEFAULT_HIST_2000)
    p.add_argument("--report", type=Path, default=None)
    a = p.parse_args()

    cen, ann, cnt, info = rc.load_official(a.official)
    say("== 官方文件 ==")
    for name, i in info.items():
        say(name, i["bytes"], "字节", i["mtime"], i["sha256"][:16])
    say("细胞", len(cnt), "；Cell ID 不同取值", cen["Cell ID"].nunique(), "；FOV+Cell ID 不同取值",
        rc.cell_uid(cen).nunique(), "；类别", ann["louvain"].nunique())

    say("\n== D1. 建库脚本是否与仓库快照相同 ==")
    for local, snap in ((a.official / "build_cortex_svz_benchmark.py", rc.HIST_BUILDER),
                        (a.hist_2000 / "build_self_benchmark_2000spots.py", rc.HIST_BUILDER_2000)):
        i = rc.file_info(local)
        if i["exists"]:
            say(local.name, "实验机", i["mtime"], i["sha256"][:16], "；仓库快照", rc.sha256(snap)[:16],
                "；相同" if i["sha256"] == rc.sha256(snap) else "；不同（实验机上的脚本在快照之后改过，或快照不是当时运行的版本）")
        else:
            say(local.name, "在", local.parent, "下未找到")
    others = sorted(set(a.official.glob("*.py")) | set(a.official.glob("*/*.py")))
    say("数据目录下的全部 .py：", [str(x.relative_to(a.official)) + " " + rc.file_info(x)["mtime"] for x in others])

    say("\n== 历史导出文件 ==")
    for name in ("sc_reference_counts.csv", "sc_reference_labels.csv", "cell_metadata_merged.csv",
                 "pseudo_spot_expression.csv", "pseudo_spot_ground_truth.csv"):
        i = rc.file_info(a.hist / name)
        say(name, (str(i["bytes"]) + " 字节 " + i["mtime"] + " " + i["sha256"][:16]) if i["exists"] else "不存在")
    raw_counts = pd.read_csv(a.hist / "sc_reference_counts.csv")
    raw_labels = pd.read_csv(a.hist / "sc_reference_labels.csv")
    say("表达文件：", raw_counts.shape, "首列名", repr(raw_counts.columns[0]), "前 5 个编号", raw_counts.iloc[:5, 0].tolist())
    say("标签文件：", raw_labels.shape, "列", raw_labels.columns.tolist())
    say(raw_labels.head(5).to_string())

    meta, expr = rc.historical_reproduction(cen, ann, cnt)
    genes = list(cnt.columns)
    cand = {
        "标签行的 FOV+视野内编号（脚本写出的 cell_uid）": meta["cell_uid"],
        "标签行的视野内编号": meta["cell_id"],
        "表达行实际所属细胞的全局行号+1": expr["cell_id"],
        "1..n 顺序号": np.arange(1, len(meta) + 1),
        "0..n-1 顺序号": np.arange(len(meta)),
    }
    say("\n== A. 两份文件的细胞编号各等于哪一种 ==")
    say("表达文件首列 =", which_id(raw_counts.iloc[:, 0], cand))
    say("标签文件首列 =", which_id(raw_labels.iloc[:, 0], cand))
    if "cell_id" in raw_labels.columns:
        say("标签文件 cell_id 列 =", which_id(raw_labels["cell_id"], cand))
    say("表达文件首列与标签文件首列逐行相同：",
        bool((raw_counts.iloc[:, 0].astype(str).to_numpy() == raw_labels.iloc[:, 0].astype(str).to_numpy()).all())
        if len(raw_counts) == len(raw_labels) else "行数不同")
    say("对照：复现中“标签行的视野内编号”与“表达行所属细胞的全局行号+1”相同的行数：",
        int((meta["cell_id"].to_numpy() == expr["cell_id"].to_numpy()).sum()), "/", len(meta),
        "（两者本来就不是同一种编号；若此前的复核把它们相比，结果必为 False）")

    say("\n== B. 历史导出文件能否由仓库脚本逐元素复现 ==")
    hc = raw_counts.set_index(raw_counts.columns[0])
    say("基因顺序相同：", list(hc.columns) == genes, "；行数", len(hc), "对", len(expr))
    if list(hc.columns) == genes and len(hc) == len(expr):
        say("表达逐元素相同：", bool(np.array_equal(hc.to_numpy(dtype=np.float32), expr[genes].to_numpy(dtype=np.float32))))
        say("标签逐行相同：", bool((raw_labels["label"].astype(str).to_numpy() == meta["label"].to_numpy()).all()))
    say("不同的表达行数：", len(set(rc.row_hashes(hc.to_numpy()))), "/", len(hc))
    say("-- 对历史目录运行自动审计（预期多项未通过）--")
    buf = io.StringIO()
    with redirect_stdout(buf):
        try:
            rep = audit.audit_benchmark(a.hist, a.official)
        except Exception as exc:                                  # 审计本身出错也如实记录
            rep = None
            print("审计中断：", repr(exc))
    for line in buf.getvalue().splitlines():
        say(line)
    if rep is not None:
        say("历史目录审计结论：", "全部通过" if rep.ok else "存在未通过项")

    say("\n== C. 2000 伪位点数据是否由历史导出文件生成 ==")
    if not a.hist_2000.is_dir():
        say("目录不存在：", a.hist_2000)
    else:
        for name in ("pseudo_spot_expression.csv", "pseudo_spot_ground_truth.csv", "sc_reference_counts.csv",
                     "sc_reference_labels.csv", "build_config.json"):
            i = rc.file_info(a.hist_2000 / name)
            say(name, (str(i["bytes"]) + " 字节 " + i["mtime"] + " " + i["sha256"][:16]) if i["exists"] else "不存在")
        cfg = a.hist_2000 / "build_config.json"
        if cfg.is_file():
            say("build_config.json：", cfg.read_text(encoding="utf-8")[:600].replace("\n", " "))
        ref2 = a.hist_2000 / "sc_reference_counts.csv"
        if ref2.is_file():
            r2 = pd.read_csv(ref2, index_col=0)
            say("其中的参考表达与历史导出文件逐元素相同：",
                bool(r2.shape == hc.shape and np.array_equal(r2.to_numpy(dtype=np.float32), hc.to_numpy(dtype=np.float32))))
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            ns = rc.exec_hist_builder_2000(a.hist, tmp)
        e = pd.read_csv(a.hist_2000 / "pseudo_spot_expression.csv", index_col=0)
        g = pd.read_csv(a.hist_2000 / "pseudo_spot_ground_truth.csv", index_col=0)
        same_e = e.shape == ns["pseudo_expr"].shape and np.array_equal(
            e.to_numpy(dtype=np.float32), ns["pseudo_expr"].to_numpy(dtype=np.float32))
        same_g = g.shape == ns["pseudo_gt"].shape and list(g.columns) == list(ns["pseudo_gt"].columns) and np.allclose(
            g.to_numpy(), ns["pseudo_gt"].to_numpy())
        say("用仓库的 2000 伪位点建库脚本在历史导出文件上重算：表达逐元素相同", bool(same_e), "；参考组成相同", bool(same_g),
            "；形状", e.shape, g.shape)
        say("（两项都为 True 即说明会议稿的 2000 伪位点数据出自这份有错的导出文件）")

        say("\n== D2. 2000 伪位点目录下的预测文件 ==")
        for f in sorted((a.hist_2000 / "predictions").glob("*.csv")) if (a.hist_2000 / "predictions").is_dir() else []:
            head = pd.read_csv(f, index_col=0, nrows=3)
            n = sum(1 for _ in open(f, "rb")) - 1
            say(f.name, rc.file_info(f)["mtime"], "行", n, "列", head.shape[1], "前 3 列", head.columns[:3].tolist())

    if a.report:
        a.report.parent.mkdir(parents=True, exist_ok=True)
        a.report.write_text("\n".join(LINES), encoding="utf-8")
        print("\n报告已保存：", a.report)


if __name__ == "__main__":
    main()
