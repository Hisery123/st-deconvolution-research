"""本机入口：与 step3_run.py 相同，只是 cell2location 的运行脚本换成 GPU 版副本。

历史脚本 run_cell2location_self_benchmark.py 写死 accelerator="cpu"。本机用 CPU 跑一次映射要二十多小时，
所以改用 local_laptop/gpu/strict 下的副本（只改那一行）。六个原始脚本的 SHA256 照常核对；
替换发生在核对之后，并写入 <结果目录>/local_deviation_cell2location_gpu.json。
"""
import hashlib, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import step3_run as s3                                    # noqa: E402
six = s3.six
info = json.loads((HERE / "gpu" / "README.json").read_text(encoding="utf8"))["files"][
    "local_laptop/gpu/strict/run_cell2location_self_benchmark.py"]
GPU = HERE / "gpu" / "strict" / "run_cell2location_self_benchmark.py"
_orig = six.runner_paths


def runner_paths(args):
    paths = _orig(args)                                   # 原件 SHA256 核对
    assert six.RUNNERS["cell2location"][1] == info["from_sha256"]
    assert hashlib.sha256(GPU.read_bytes()).hexdigest() == info["sha256"], "GPU 副本被改动"
    rec = {"method": "cell2location", "original": str(paths["cell2location"]),
           "original_sha256": info["from_sha256"], "executed": str(GPU), "executed_sha256": info["sha256"],
           "change": 'get_train_kwargs: "accelerator": "cpu" -> "gpu"; nothing else'}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "local_deviation_cell2location_gpu.json").write_text(
        json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf8")
    paths["cell2location"] = GPU
    return paths


six.runner_paths = runner_paths
s3.main()
