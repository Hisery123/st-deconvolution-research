# Claude 跨机接手顺序

先读本目录 README.md。私有包由用户另行传递，严禁提交其中的原始数据、第三方源码、环境记录或预测。仓库中只提供核验工具和步骤。

1. 先用 Python 3.10+、NumPy 和 pandas 运行 `python verify_transfer.py PATH_TO_CTW_PRIVATE.zip`。此检查不执行包内脚本。核对 ZIP、非 audit 文件摘要、三份来源指纹、过滤行、参考表达、注释、抽样清单、计数真值、比例和逐点表达。坐标只检查 ID、每点细胞数和数值有效性。原始三表行序对应仍是建库假设。核验不证明方法效果。
2. 将通过检查的包解压至仓库外新目录 P。CTW_DATA 指向 P/corrected，CTW_BASE 指向新的工作目录，CTW_CONDA 指向本机 Conda 根。使用当前 GitHub 的 kit/runner.py。P/windows_kit 是原机快照，路径与版本可能不同。不要直接运行历史入口。
3. 在工作目录新建 methods，复制 P/strict_methods 下的子目录到 methods。把 P/models/CellDART 复制到 methods/CellDART_original/CellDART，把 P/models/SpaDAMA 复制到 methods/SpaDAMA/SpaDAMA_github/SpaDAMA，CTW_METHODS 指向 methods，CTW_SPAJOINT 指向 P/models/SpaJoint。勿覆盖已有文件。先检查实际模块导入位置。CellDART 按 scanpy、tensorflow 顺序加载。
4. 参考 P/audit/env 和 versions.json 分环境准备依赖。不要把软件清单当成可直接安装的锁文件。原机 Tangram 解释器为 Python 3.7.12，只有 Conda 构建清单时需另查 pip 版本，不要套用 CARR 的 Tangram 版本。可在原机使用该环境的 python -m pip list --format=freeze 补出版本。记录 CUDA、R 包、解释器、方法参数及偏差，缺包先报告。对照 README 中的本机 Python 评分入口。
5. 会议共享池使用 P/corrected。P/historical 仅追溯，旧预测、旧真值和新输入不可混用。若手动使用原版回放脚本，先在临时目录并列放置 P/source 的三份 CSV 与 P/historical/self_benchmark_cortex_svz_2000spots 子目录。不要改写 P。
6. 学位论文补充实验须从修正参考重新划分和生成。逐项检查 P/audit/path_review，尤其 ctw_matched_fusion_comparisons_batch.py 与 ctw_endecon_aggregation_batch.py 固定了 19 类。改用当前数据的标签集合并严格检查列名及顺序，勿仅删除维度检查。区分共享池与严格隔离，EnDecon 和匹配对照不得沿用旧预测。逐一剔除池、三方法及六方法需另行运行。DLPFC 仅有目录清单，需另取数据才能复跑。报告已完成、失败、缺失及版本差异，禁止基于测试分数调参。
