# 第二台电脑（无 Conda / Docker / WSL）的适配文件

2026-12-29 在笔记本上复验时使用。结果见 `../../experiments/records/2026-12-29_revalidation_laptop_results.md`。

| 文件 | 作用 |
|---|---|
| `local_env.json` | 本机解释器表：各 Python 方法的 venv、Rscript、独立 R 库目录、评分用的 Python |
| `make_runner_local.py` | 从 `kit/runner.py` 生成 `kit/runner_local.py`，只替换解释器定位、复用键和个别适配脚本的来源；每处替换要求原文恰好出现一次 |
| `conda_shim.cmd/.py`、`rscript_card.cmd` | 历史批处理脚本用 `conda run -n <环境> Rscript` 和独立 Rscript 调 R 方法，这里转给本机 Rscript |
| `gpu/` | cell2location 运行脚本的 GPU 版副本（只改 `accelerator` 一行）及其 SHA-256 |
| `s_step3_gpu_c2l.py` | 严格隔离组用 GPU 版 cell2location 的入口；六个原始脚本的 SHA-256 照常核对 |
| `f_fusion_suite.py` | 把历史融合层脚本原样执行在修正的 2000 伪位点上，只替换路径和“19 类”断言 |
| `s_calibration_vs_test.py` | 事后描述：冻结权重在校准与测试伪位点上的误差 |
| `collect_evidence.py` | 把结果表、审计和日志收进仓库证据目录 |
| `env_versions/` | 本机各环境的包版本、方法源码提交号 |

运行顺序（本机路径 `D:\ctwrf_reval`）：`portable_build.py` → `kit/runner_local.py one <方法>` ×8 → `runner_local.py score core|all` → `f_fusion_suite.py`；
`step1_build_fixed.py` → `step3_run.py S prep` → `step3_run.py S base`（cell2location 用 `s_step3_gpu_c2l.py`）→ `step3_run.py S eval` → `step4_report.py`。
根目录下的 `README_draft_1229.md` 是我在收到实验机交接说明之前写的 README，已被当前 `README.md` 取代，留作记录。
