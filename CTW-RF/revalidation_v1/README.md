# CTW-RF 跨机复验交接

请 Claude 先读本页。目标是判断修正 seqFISH+ 输入后，类型特异融合能否优于最佳单方法和其他融合规则。保留所有历史结果，在新目录开展复验。请勿修改其他三项研究或依据旧数值调整参数。

## 已知证据与进度

- 实验机旧表的 836 行只有 204 种表达、19 个类别。以视野内 ID 作为全局 ID，且筛选后重置行号再取表达，会复现旧表达和标签，旧 ID 字符串未完全一致。此问题独立于是否要求来源隔离。
- 原机报告旧 2000 点的表达、真值计数、比例、坐标四项回放通过。按原始行序连接三个源文件并保留 source_row，过滤后得到 836 个不同表达、26 类、218 个空间箱。后续生成 2000 个合成点，16000 次有放回抽样。行序对应是待独立确认的假设，空间箱与合成点要区分。
- 原机 v1 修正 CellDART 导入顺序后八方法及 DockerFusion、Nextflow 预检通过。没有收到正式复验结果。此提交保留修正并新增路径配置与跨机入口。新机器需重新检查。未附原机生成的 CSV、运行环境、第三方模型包或论文。不得把模拟测试当作实验成绩。

## 另一台电脑从这里开始

1. 在本目录工作，先查 D:/carr_v3_work 下之前的 CARR 数据或从 [CaiGroup 官方仓库](https://github.com/CaiGroup/seqFISH-PLUS) 获取 sourcedata 和 cell type annotations。将 cortex_svz_counts.csv、cortex_svz_cellcentroids.csv、cortex_svz_cell_type_annotations.csv 放入任意本地源目录，可含子目录、单层 zip。保留原始字节。不要用 CARR 训练划分代替 CTW 数据。
2. 有 Python、NumPy 和 pandas 即可运行 `python portable_build.py SOURCE NEW_OUTPUT`。替换为源目录和不存在的新目录。脚本校验三项 SHA-256，调用实验机原版 ctwrf_rebuild_v1.py 的 prepare、draw 和 write_new，逐点回读核查。旧目录缺失时明确记录 old_replay=null。若持有旧数据，可另用原版入口挂载 /data 和 /out 执行完整历史回放。记录实际版本、清单及差异，跨机结果未比对前勿称逐字节一致。
3. 安装 SciPy 后在本目录运行 `python kit/score.py --test` 和 `python test_simulated.py`。后者模拟外部命令，测试六、八方法接口和异常拦截。实际环境另查。若该机仍无 Docker/WSL，不要照搬原机 run.ps1。可将 CTW_DATA 指向 NEW_OUTPUT，CTW_BASE 指向新的绝对工作目录，CTW_CONDA 指向本机 Conda 根，CTW_METHODS 指向基础方法源码目录，CTW_SPAJOINT 指向 SpaJoint 包目录。用 `python kit/runner.py one Tangram` 等逐个执行。先核对 runner.py 的 CONFIG、PACKAGES、R 路径和各环境名。one 面向 Windows，不调用 Docker。缺失模块要比对原机版本，记录差异。不要直接运行 kit/src 里写死原路径的历史脚本。
4. 基方法只用四个输入文件。禁止把真值或抽样清单作为特征。预测须通过 runner.validate，检查模型内部类别次序，记录全零列。原机用 kit 中的工作流评分。无 Docker 时设置环境变量 CTW_LOCAL_SCORE=1，使用安装了 NumPy、pandas、SciPy 的 Python 执行 `python kit/runner.py score all` 及 `python kit/runner.py score core`，分别评分八方法和六方法。只在该池所有预测合格后读取对应真值。保留各折预测、权重、时间、失败日志和版本。不要提交受限数据。
5. 完整方法清单、历史参数争议和原机用法见 [kit/README.md](kit/README.md)。CellDART 先导入 scanpy 再导入 tensorflow。RCTD 原日志为 doublet 单核，cell2location 暂按脚本先验 6，五月取值未证实。变化均列入报告。

## 全部 CTW 实验的任务边界

- 先冻结方法清单、折号、随机种子和评价规则。会议稿按原参考池共享、均衡抽样、每点 8 个细胞、种子 2026，分开报告六方法和八方法五折、五种融合策略。旧聚合 RMSE 约 0.725668 和 0.724314 仅作历史定位。19 类与 26 类不直接比较总和。重点比较每套输入内部相对优势、逐类胜数、平均逐类 RMSE、矩阵 RMSE、JSD。保留负结果。共享池实验不能证明新来源泛化。
- 补做候选池逐一剔除、权重和消融，核对 [历史评估目录](../source-snapshot/evaluation%20%26%20visualization/) 中 run_ctwr_ablation_robustness_2000spots.py 和 [融合目录](../source-snapshot/methods/Fusion/)。当前 kit 不自动执行逐一剔除。
- 学位论文第三章另做严格分离。逐项核对 [experiments](../experiments/) 中 ctw_cell_disjoint_reference_batch、ctw_six_baselines_cell_disjoint_batch、ctw_matched_fusion_comparisons_batch、ctw_stacking_sensitivity_batch、ctw_endecon_aggregation_batch 和 global_stacking_cv。先按原协议拆分校准、参考和测试来源，再生成伪位点。核查原始行号、FOV 与 Cell ID 联合键、表达跨集合重合。检查类别覆盖，基方法和融合规则使用相同划分。只在校准集学习参数，测试真值最后评分。按旧协议核对三方法、六方法、九配置及自然频率等实验，缺项要列明。旧脚本含原机路径，需要另行适配。不可拿共享池结果替代。
- DLPFC 采用其他来源，单独清点合成测试、切片应用及可追溯性。未发现关联前不因本次 seqFISH+ 错误盲目重跑。区分校准分数与独立测试，切片不等于独立动物。输出受影响表图清单和新旧结论对照，先报告证据再修改论文。
