"""本机没有 Conda。历史批处理脚本用 `conda run --no-capture-output -n <环境> Rscript ...` 调 R 方法，
这里把这种调用转给本机 Rscript（独立库目录见 local_env.json），其余调用一律拒绝。"""
import json, os, subprocess, sys
from pathlib import Path
cfg = json.loads((Path(__file__).with_name("local_env.json")).read_text(encoding="utf8"))
a = sys.argv[1:]
if a == ["--version"]:
    print("conda-shim (no conda on this machine; Rscript " + cfg["rscript"] + ")")
    sys.exit(0)
if len(a) >= 5 and a[0] == "run" and a[1] == "--no-capture-output" and a[2] == "-n" and a[4] == "Rscript":
    env = dict(os.environ, R_LIBS=cfg["r_libs"])
    env["PATH"] = os.pathsep.join(cfg["r_path"] + [env["PATH"]])
    sys.exit(subprocess.run([cfg["rscript"]] + a[5:], env=env).returncode)
sys.exit("conda-shim: unsupported call " + repr(a))
