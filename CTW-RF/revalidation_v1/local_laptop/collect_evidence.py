"""把本机复验的结果表、配置、审计记录和运行日志收进仓库的证据目录。只复制，不改动源文件。

用法：python collect_evidence.py <D:/ctwrf_reval> <仓库内目标目录>
不收：官方原始数据、修正版表达矩阵（可由 portable_build.py 重建）、基础方法工作目录里的输入副本。
基础方法预测和融合预测体积小，打成一个 zip 一并保存，便于他人重算指标。
"""
import json
import shutil
import sys
import zipfile
from pathlib import Path

SRC, DST = Path(sys.argv[1]), Path(sys.argv[2])
KEEP = {".csv", ".json", ".txt", ".md", ".log", ".py", ".R"}
SKIP_NAMES = {"pseudo_spot_expression.csv", "sc_reference_counts.csv", "truth.csv"}


def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def tree(src, dst, max_bytes=3_000_000, skip_dirs=()):
    n = 0
    for p in src.rglob("*"):
        if not p.is_file() or p.suffix not in KEEP or p.name in SKIP_NAMES:
            continue
        rel = p.relative_to(src)
        if any(part in skip_dirs for part in rel.parts) or p.stat().st_size > max_bytes:
            continue
        copy(p, dst / rel)
        n += 1
    return n


F, S = SRC / "F_conference", SRC / "S_thesis"
count = {}
# ---- 数据构建记录（不含表达矩阵）
for name in ("build_config.json", "filter_manifest.csv", "sc_reference_labels.csv", "spot_membership.csv",
             "pseudo_spot_ground_truth.csv", "pseudo_spot_locations.csv"):
    copy(SRC / "row_order_local_20261229" / name, DST / "data_build" / "shared_pool_2000spots" / name)
for name in ("audit_benchmark.json", "sc_reference_labels.csv"):
    p = S / "data" / "self_benchmark_cortex_svz_fixed" / name
    if p.is_file():
        copy(p, DST / "data_build" / "fixed_reference_independent_builder" / name)

# ---- F 组
runs = []
for acc in sorted((F / "batch_v1").glob("*/accepted.json")):
    m = acc.parent.name
    d = json.loads(acc.read_text(encoding="utf-8-sig"))
    attempts = sorted(x.name for x in acc.parent.iterdir() if x.is_dir())
    runs.append({"method": m, "accepted_attempt": d["attempt"], "seconds": d.get("seconds"),
                 "zero_columns": d["audit"]["zero_columns"], "all_attempts": attempts})
    copy(acc, DST / "F_conference" / "base_methods" / m / "accepted.json")
    for a in attempts:
        for log in (acc.parent / a).glob("run*.log"):
            if log.stat().st_size < 3_000_000:
                copy(log, DST / "F_conference" / "base_methods" / m / a / log.name)
(DST / "F_conference").mkdir(parents=True, exist_ok=True)
(DST / "F_conference" / "base_method_runs.json").write_text(json.dumps(runs, ensure_ascii=False, indent=2), encoding="utf-8")
for tag in ("score6", "score8"):
    for d in sorted((F / "batch_v1").glob(tag + "/*")):
        count[tag] = tree(d, DST / "F_conference" / tag / d.name,
                          skip_dirs=())
        for m in ("Tangram", "RCTD", "CellDART", "CARD", "cell2location", "SPOTlight", "SpaDAMA", "SpaJoint"):
            q = DST / "F_conference" / tag / d.name / (m + ".csv")      # 基础预测进 zip，不单放
            if q.is_file():
                q.unlink()
count["hist_outputs"] = tree(F / "hist_outputs", DST / "F_conference" / "hist_outputs", skip_dirs=("predictions",))
count["patched_scripts"] = tree(F / "patched_scripts", DST / "F_conference" / "patched_scripts")

# ---- S 组
count["S_three"] = tree(S / "results" / "S_three_method", DST / "S_thesis" / "S_three_method", max_bytes=3_000_000,
                        skip_dirs=("train", "test", "predictions", "derived_baseline_predictions"))
for q in (DST / "S_thesis" / "S_three_method").glob("*/test_prediction_*.csv"):   # 预测进 zip，不单放
    q.unlink()
count["S_six"] = tree(S / "results" / "S_six_method", DST / "S_thesis" / "S_six_method", max_bytes=2_000_000,
                      skip_dirs=("views",))
count["S_audit"] = tree(S / "audit", DST / "S_thesis" / "audit")
count["S_logs"] = tree(S / "logs", DST / "S_thesis" / "driver_logs")
if (S / "report").is_dir():
    count["S_report"] = tree(S / "report", DST / "S_thesis" / "report")

# ---- 预测打包
with zipfile.ZipFile(DST / "predictions_base_and_fusion.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in sorted((F / "view" / "predictions").glob("*.csv")):
        z.write(p, "F_conference/base/" + p.name)
    for tag in ("score6", "score8"):
        for d in sorted((F / "batch_v1").glob(tag + "/*")):
            for p in sorted(d.glob("*_oof.csv")):
                z.write(p, f"F_conference/{tag}/{p.name}")
    for p in sorted((S / "results" / "S_six_method" / "views").glob("*/*/predictions/*.csv")):
        z.write(p, "S_thesis/base/" + "/".join(p.parts[-4:-2]) + "/" + p.name)
    for pat in ("*/test_prediction_*.csv", "*/derived_baseline_predictions/*.csv", "*/*/predictions/*.csv"):
        for p in sorted((S / "results" / "S_three_method").glob(pat)):
            z.write(p, "S_thesis/three_method/" + str(p.relative_to(S / "results" / "S_three_method")).replace("\\", "/"))
    for p in sorted((S / "results" / "S_six_method").glob("fusion_predictions/**/*.csv")):
        z.write(p, "S_thesis/fusion/" + str(p.relative_to(S / "results" / "S_six_method" / "fusion_predictions")).replace("\\", "/"))
    for p in sorted(S.glob("results/S_three_method/*/ground_truth_and_membership/*.csv")):
        z.write(p, "S_thesis/truth_and_membership/" + p.parts[-3] + "/" + p.name)
count["zip_bytes"] = (DST / "predictions_base_and_fusion.zip").stat().st_size
print(json.dumps(count, ensure_ascii=False, indent=1))
total = sum(p.stat().st_size for p in DST.rglob("*") if p.is_file())
print("files", sum(1 for p in DST.rglob("*") if p.is_file()), "bytes", total)
