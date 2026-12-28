"""F 组（会议稿协议，修正版 2000 伪位点）融合层实验：把历史脚本原样执行，只替换路径和类别数断言。

用法：python f_fusion_suite.py <F 根目录> <修正版数据目录>
前提：kit/runner_local.py 已为基础方法生成并验收预测（<F 根目录>/batch_v1/<方法>/accepted.json）。
输出：<F 根目录>/view（预测视图）、<F 根目录>/hist_outputs（各历史脚本的输出）、
      <F 根目录>/patched_scripts（实际执行的脚本副本与替换清单）。已有输出目录一律不覆盖。
不读取任何历史结果，不改任何超参数。
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CTW = HERE.parent.parent
EXP = CTW / "experiments"
SNAP = CTW / "source-snapshot"
OLD_BASE = r"D:\Research\STdeconv_benchmark\data\groundtruth\self_benchmark_cortex_svz_2000spots"
OLD_ROOT = r"D:\Research\STdeconv_benchmark"
FILES = {"Tangram": "Tangram_self_benchmark.csv", "RCTD": "RCTD_self_benchmark.csv",
         "CellDART": "CellDART_self_benchmark.csv", "CARD": "CARD_self_benchmark.csv",
         "cell2location": "Cell2location_self_benchmark.csv", "SPOTlight": "SPOTlight_self_benchmark.csv",
         "SpaDAMA": "SpaDAMA_self_benchmark.csv", "SpaJoint": "SpaJoint_self_benchmark.csv"}
CORE = list(FILES)[:6]

# (名称, 源文件, 命令行参数, 额外的逐字替换[(旧, 新, 说明)], 需要的方法)
JOBS = [
    ("ablation_leave_one_out", SNAP / "evaluation & visualization" / "run_ctwr_ablation_robustness_2000spots.py",
     [], [], list(FILES)),
    ("extended_spadama", SNAP / "evaluation & visualization" / "evaluate_spadama_ctwrf_extended_2000spots.py",
     [], [], list(FILES)),
    ("reliability_fusion_first", SNAP / "methods" / "Fusion" / "run_reliability_fusion_2000spots.py", [], [], CORE),
    ("cv_verify", SNAP / "evaluation & visualization" / "reliability_fusion_2000spots" / "figures"
     / "verify_cv_reliability_fusion_2000spots.py", [], [], CORE),
    ("global_stacking_cv", EXP / "global_stacking_cv.py",
     ["--base-dir", "{view}", "--out-dir", "{out}/results/CTWRF_GlobalStacking"], [], CORE),
    ("matched_fusion", EXP / "ctw_matched_fusion_comparisons_batch.py", ["--run"],
     [("if len(gt) != 2000 or gt.shape[1] != 19:", "if len(gt) != 2000 or sorted(gt.columns) != sorted('L' + str(i) for i in range(1, 27)):",
       "修正版数据为 26 类：核对标签集合恰为 L1–L26，预测列按名称对齐由 load_inputs 完成")], CORE),
    ("stacking_sensitivity", EXP / "ctw_stacking_sensitivity_batch.py", ["--run"], [], CORE),
    ("endecon", EXP / "ctw_endecon_aggregation_batch.py", ["--run"],
     [("if gt.shape != (2000, 19):", "if len(gt) != 2000 or sorted(gt.columns) != sorted('L' + str(i) for i in range(1, 27)):",
       "修正版数据为 26 类：核对标签集合恰为 L1–L26")], CORE),
]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    root, data = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    only = set(sys.argv[3:])
    view, out, patched = root / "view", root / "hist_outputs", root / "patched_scripts"
    (view / "predictions").mkdir(parents=True, exist_ok=True)
    patched.mkdir(exist_ok=True)
    have = []
    for m, name in FILES.items():
        acc = root / "batch_v1" / m / "accepted.json"
        if not acc.is_file():
            continue
        d = json.loads(acc.read_text(encoding="utf-8-sig"))
        src = acc.parent / d["attempt"] / "predictions" / d["file"]
        assert sha(src) == d["sha256"], "prediction changed: " + m
        dst = view / "predictions" / name
        if not dst.is_file() or sha(dst) != d["sha256"]:
            shutil.copyfile(src, dst)
        have.append(m)
    gt = view / "pseudo_spot_ground_truth.csv"
    if not gt.is_file():
        shutil.copyfile(data / "pseudo_spot_ground_truth.csv", gt)
    assert sha(gt) == sha(data / "pseudo_spot_ground_truth.csv")
    print("predictions available:", have, flush=True)
    log = []
    for name, source, argv, edits, needs in JOBS:
        if only and name not in only:
            continue
        if set(needs) - set(have):
            print("SKIP", name, "missing", sorted(set(needs) - set(have)), flush=True)
            continue
        marker = out / (name + ".done")
        if marker.is_file():
            print("DONE BEFORE", name, flush=True)
            continue
        text = source.read_text(encoding="utf-8")
        subs = [(OLD_BASE, str(view), "输入目录"), (OLD_ROOT, str(out), "输出根目录")] + edits
        for old, new, _ in subs:
            if old not in text and old != OLD_ROOT:
                raise SystemExit(name + ": 未找到待替换文本 " + old)
            text = text.replace(old, new)
        # 历史脚本与其依赖放在同一目录，保证 import global_stacking_cv 等解析到未改动的原件
        script = patched / (name + "__" + source.name)
        script.write_text(text, encoding="utf-8")
        env = dict(os.environ, PYTHONPATH=str(EXP), PYTHONUTF8="1", MPLBACKEND="Agg")
        cmd = [sys.executable, "-B", str(script)] + [a.format(view=view, out=out) for a in argv]
        (out / "logs").mkdir(parents=True, exist_ok=True)
        with (out / "logs" / (name + ".log")).open("w", encoding="utf-8") as h:
            h.write(subprocess.list2cmdline(cmd) + "\n")
            h.flush()
            code = subprocess.run(cmd, stdout=h, stderr=subprocess.STDOUT, env=env, cwd=str(patched)).returncode
        log.append({"job": name, "source": str(source.relative_to(CTW)), "source_sha256": sha(source),
                    "executed_sha256": sha(script), "returncode": code,
                    "substitutions": [{"old": o, "new": n, "why": w} for o, n, w in subs]})
        print("FINISHED" if code == 0 else "FAILED", name, "exit", code, flush=True)
        if code == 0:
            marker.write_text("ok", encoding="utf-8")
    rec = patched / "substitution_log.json"
    old = json.loads(rec.read_text(encoding="utf-8")) if rec.is_file() else []
    rec.write_text(json.dumps(old + log, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
