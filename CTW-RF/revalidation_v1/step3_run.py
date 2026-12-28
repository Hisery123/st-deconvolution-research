#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CTW-RF 修正版复验的执行脚本。算法、基线设置、指标全部调用历史脚本里的原函数，只换数据目录。

两组验证（详见 PROTOCOL.md）：
  F 组：只修复建库错误，沿用会议稿协议（2000 个伪位点，参考细胞与伪位点来源细胞是同一批，五折交叉验证）。
  S 组：在修正数据上严格隔离参考、校准、测试细胞（论文第三章的三向划分协议）。

阶段：
  python step3_run.py S prep              三向划分 + 伪位点 + 三方法（Tangram、两种 NNLS）复验，并做划分审计
  python step3_run.py S base              运行基线（默认不含 cell2location 的五个；--methods 可指定）
  python step3_run.py S eval              对已有预测做融合评价
  python step3_run.py F prep              原样执行历史 2000 伪位点建库脚本（只换目录）并审计
  python step3_run.py F base / F eval     同上
加 --dry-run 只做输入、脚本哈希和环境检查，不运行任何方法、不写结果。
未识别的参数原样传给历史脚本（如 --python-tangram、--rscript-card、--cell2location-map-epochs）。
"""
from __future__ import annotations

import argparse
import io
import json
import shutil
import subprocess
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np
import pandas as pd

import reval_common as rc
import step2_audit as audit

sys.path.insert(0, str(rc.EXPERIMENTS))
import ctw_matched_fusion_comparisons_batch as ctw     # noqa: E402  历史融合函数
import ctw_six_baselines_cell_disjoint_batch as six    # noqa: E402  历史基线调用与评价函数
import global_stacking_cv as base                      # noqa: E402  历史读入、全局加权与指标

CHEAP = ("Tangram", "RCTD", "CellDART", "CARD", "SPOTlight")
# 复验开始前定下的方法池：前三个是论文和会议稿用过的冻结方法池，最后一个是不含 cell2location 的低成本方法池
POOLS = {**six.POOLS, "five_noC2L": CHEAP}
HIST_SCRIPTS = ("ctw_cell_disjoint_reference_batch.py", "ctw_six_baselines_cell_disjoint_batch.py",
                "ctw_matched_fusion_comparisons_batch.py", "global_stacking_cv.py")


def six_args(source_root, out_dir, extra):
    argv = sys.argv
    sys.argv = ["six", "--run", "--resume", "--source-root", str(source_root), "--out-dir", str(out_dir)] + extra
    try:
        return six.arguments()
    finally:
        sys.argv = argv


def require_audit(path, what):
    if not Path(path).is_file() or not json.loads(Path(path).read_text(encoding="utf-8")).get("pass"):
        sys.exit(f"缺少通过的审计记录（{what}）：{path}")


def freeze_config(out_dir, config):
    """第一次运行时写下配置；之后每次运行都必须与之相同，防止中途改设置。"""
    f = Path(out_dir) / "reval_config.json"
    if f.is_file():
        if json.loads(f.read_text(encoding="utf-8")) != config:
            sys.exit("配置与该目录首次运行时不同，拒绝混用结果：" + str(f))
    else:
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def base_config(args6, arm):
    return {"arm": arm, "seed": args6.seed,
            "runner_sha256": {m: six.RUNNERS[m][1] for m in six.METHODS},
            "historical_scripts_sha256": {n: rc.sha256(rc.EXPERIMENTS / n) for n in HIST_SCRIPTS},
            "pools": {k: list(v) for k, v in POOLS.items()},
            "budgets": {"rctd_cores": args6.rctd_cores, "celldart_iterations": args6.celldart_iterations,
                        "celldart_pseudo": args6.celldart_pseudo, "tangram_epochs": args6.tangram_epochs,
                        "cell2location_map_epochs": args6.cell2location_map_epochs,
                        "cell2location_ref_epochs": args6.cell2location_ref_epochs}}


def run_base(args6, units, methods, dry):
    """units: [(scenario, part)]。按方法为外层循环，便宜的方法先跑完。"""
    scripts = six.runner_paths(args6)                      # 同时核对六个基线脚本的 SHA256
    envs = six.chosen_env(args6)
    for m in methods:
        print("基线脚本 SHA256 一致", m, scripts[m], flush=True)
    six.env_probe(args6, envs)
    if dry:
        print("计划：", len(units), "份输入 ×", list(methods), "=", len(units) * len(methods), "个任务；未运行", flush=True)
        return
    status = args6.out_dir / "baseline_task_status.csv"
    for method in methods:
        for scenario, part in units:
            row = six.run_task(args6, scenario, part, method, scripts[method], envs)
            row["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            pd.DataFrame([row]).to_csv(status, mode="a", header=not status.is_file(), index=False)


def available(args6, units, methods):
    ok = []
    for m in methods:
        good = True
        for scenario, part in units:
            truth = pd.read_csv(six.truth_path(args6, scenario, part), index_col=0)
            truth.index = truth.index.astype(str)
            good &= six.validated_prediction(
                args6.out_dir / "views" / scenario / part / "predictions" / six.OUTPUTS[m], truth)[0]
        if good:
            ok.append(m)
    return ok


# ---------------------------------------------------------------- S 组
def arm_s(a, extra):
    fixed = a.root / "data" / "self_benchmark_cortex_svz_fixed"
    three = a.root / "results" / "S_three_method"
    sixdir = a.root / "results" / "S_six_method"
    require_audit(fixed / "audit_benchmark.json", "修正版数据")
    part_audit = a.root / "audit" / "S_partition.json"
    if a.stage == "prep":
        cmd = [sys.executable, str(rc.EXPERIMENTS / "ctw_cell_disjoint_reference_batch.py"),
               "--dry-run" if a.dry_run else "--run", "--source", str(fixed), "--out-dir", str(three)] + extra
        if not a.dry_run and three.exists() and any(three.iterdir()):
            cmd.insert(3, "--resume")
        print("调用历史三方法脚本：", subprocess.list2cmdline(cmd), flush=True)
        if subprocess.run(cmd).returncode:
            sys.exit("历史三方法脚本未成功结束")
        if not a.dry_run:
            rep = audit.audit_partition(three, fixed)
            rep.dump(part_audit)
            if not rep.ok:
                sys.exit("划分审计未通过，不要继续运行基线")
            print("划分审计全部通过；三方法结果：", three / "metrics_by_sampling_scenario.csv", flush=True)
        return
    require_audit(part_audit, "三向划分")
    args6 = six_args(three, sixdir, extra)
    six.validate_sources(args6)
    units = [(s, p) for s in six.SCENARIOS for p in ("train", "test")]
    if a.stage == "base":
        if not a.dry_run:
            freeze_config(sixdir, base_config(args6, "S"))
            six.setup_stages(args6)
        run_base(args6, units, a.methods, a.dry_run)
        return
    have = available(args6, units, six.METHODS)
    print("两部分预测都齐全的基线：", have, flush=True)
    rows, weights = [], []
    for scenario in six.SCENARIOS:
        for pool, members in POOLS.items():
            if set(members) <= set(have):
                r, w = six.compare_pool(args6, scenario, pool, members)
                rows += r
                weights += w
            else:
                print("跳过", scenario, pool, "：缺", sorted(set(members) - set(have)), flush=True)
    if rows:
        pd.DataFrame(rows).to_csv(sixdir / "heldout_metrics_by_scenario_pool.csv", index=False)
        pd.DataFrame(weights).to_csv(sixdir / "frozen_weights_by_scenario_pool.csv", index=False)
        print("已写出", sixdir / "heldout_metrics_by_scenario_pool.csv", flush=True)


# ---------------------------------------------------------------- F 组
def arm_f(a, extra):
    fixed = a.root / "data" / "self_benchmark_cortex_svz_fixed"
    data = a.root / "data" / "self_benchmark_cortex_svz_fixed_2000spots"
    work = a.root / "results" / "F_conference"
    source, out = work / "source", work / "run"
    require_audit(fixed / "audit_benchmark.json", "修正版数据")
    f_audit = a.root / "audit" / "F_spots2000.json"
    if a.stage == "prep":
        if a.dry_run:
            print("计划：原样执行", rc.HIST_BUILDER_2000.name, "（只换目录）→", data, "；未运行")
            return
        if data.exists():
            sys.exit("目录已存在，拒绝覆盖：" + str(data))
        with redirect_stdout(io.StringIO()):
            rc.exec_hist_builder_2000(fixed, data)
        rep = audit.audit_spots2000(data, fixed)
        rep.dump(f_audit)
        if not rep.ok:
            sys.exit("2000 伪位点数据审计未通过")
        print("审计全部通过；会议稿协议数据：", data, flush=True)
        return
    require_audit(f_audit, "2000 伪位点数据")
    truth_file = source / "conference" / "ground_truth_and_membership" / "all_truth.csv"
    args6 = six_args(source, out, extra)
    stage = out / "views" / "conference" / "all"
    if a.stage == "base":
        if not a.dry_run:
            freeze_config(out, base_config(args6, "F"))
            truth_file.parent.mkdir(parents=True, exist_ok=True)
            if not truth_file.is_file():
                shutil.copy2(data / "pseudo_spot_ground_truth.csv", truth_file)
            (stage / "predictions").mkdir(parents=True, exist_ok=True)
            for name in six.INPUT_FILES:                        # 方法输入目录里不放参考组成
                if not (stage / name).is_file():
                    shutil.copy2(data / name, stage / name)
        run_base(args6, [("conference", "all")], a.methods, a.dry_run)
        return
    have = available(args6, [("conference", "all")], six.METHODS)
    print("预测齐全的基线：", have, flush=True)
    if not have:
        return
    gt, predictions, sources = base.load_inputs(truth_file, stage / "predictions", have)
    y = gt.to_numpy(dtype=float)
    ctw.CELL_TYPES = tuple(gt.columns)        # 历史 main() 写死了 19 类；此处直接调用它的 run_one，融合代码不变
    ctw.POOLS = POOLS
    ix = {m: j for j, m in enumerate(have)}
    summary, folds, weights, runtime = [], [], [], []
    for seed in ctw.SEEDS:
        for pool, members in POOLS.items():
            if set(members) <= set(have):
                ctw.run_one(seed, pool, members, y, predictions[[ix[m] for m in members]],
                            summary, folds, weights, runtime)
    if not summary:
        print("没有成员齐全的方法池")
        return
    summary = pd.DataFrame(summary)
    pairs = []
    for (seed, pool), g in summary.groupby(["seed", "pool"]):
        g = g.set_index("method")
        for control in ("GlobalStacking", "EqualWeight", "CTW_HardSelect", "CTW_InvRMSE_p2"):
            pairs.append({"seed": seed, "pool": pool, "proposed": "CTW_SoftOpt", "versus": control,
                          **{"delta_" + k: float(g.loc["CTW_SoftOpt", k] - g.loc[control, k]) for k in ctw.METRICS}})
    res = work / "matched_fusion"
    res.mkdir(exist_ok=True)
    summary.to_csv(res / "summary_metrics_by_seed_pool.csv", index=False)
    pd.DataFrame(folds).to_csv(res / "metrics_by_fold.csv", index=False)
    pd.DataFrame(weights).to_csv(res / "weights_by_fold.csv", index=False)
    pd.DataFrame(runtime).to_csv(res / "fit_runtime_by_fold.csv", index=False)
    pd.DataFrame(pairs).to_csv(res / "paired_differences_by_seed_pool.csv", index=False)
    (res / "run_config.json").write_text(json.dumps({
        "n_spots": len(y), "n_celltypes": len(ctw.CELL_TYPES), "seeds": list(ctw.SEEDS), "folds": 5,
        "pools_evaluated": sorted(summary.pool.unique()), "source_inputs": sources}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print("已写出", res / "summary_metrics_by_seed_pool.csv", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("arm", choices=("S", "F"))
    p.add_argument("stage", choices=("prep", "base", "eval"))
    p.add_argument("--root", type=Path, default=rc.DEFAULT_ROOT, help="修正版实验根目录（新目录）")
    p.add_argument("--methods", nargs="+", default=list(CHEAP), choices=list(six.METHODS))
    p.add_argument("--dry-run", action="store_true")
    a, extra = p.parse_known_args()
    for hist in (rc.DEFAULT_HIST, rc.DEFAULT_HIST_2000, Path(r"D:\Research\STdeconv_benchmark\results")):
        if a.root.resolve() == hist.resolve() or hist.resolve() in a.root.resolve().parents:
            sys.exit("修正版实验根目录不能位于历史数据或历史结果目录内")
    (arm_s if a.arm == "S" else arm_f)(a, extra)


if __name__ == "__main__":
    main()
