# CARR-lite V2 52场景原始生成方法溯源（用户本机源码读取，2026-11-28）

## 证据性质
本说明来自用户在Windows PowerShell实际打印的两份Python源码与构建JSON/CSV；**不是由助手从GitHub取得的原始脚本文件**。定位路径和内容是用户提供的直接证据。脚本与运行输出是否绝对同版本尚缺原件哈希核验。

### 1. 构建总控
`D:\Research\STdeconv_benchmark\data\groundtruth\build_rarecell_52scenario_suite.py`
- Python源码头部明确描述：调用 `build_seqfishplus_rarecell_noleak.py`，按冻结配置批量构建13个基础场景，每个基础场景产生4档深度（1, .5, .25, .1）。
- BASE_CONFIGS：B01–B04 stable，目标 L1/L18/L16，背景类型3/5/8/12，参考比例.70；B05–B07 medium，目标 L2/L10/L20，背景5，参考比例.50/.70/.85；B08–B10 confusable，目标 L3/L5/L13，背景3/5/8，参考比例.70；B11–B13 lowref，目标 L18/L19/L23，参考比例.50/.70/.70，背景5/5/8。
- 每个基础场景构建1080伪spot，`target_umi=20000`，种子自20260721至20260802。
- 构建摘要 `suite_build_summary.json` 报告13/13任务返回码0，`n_bases=13`，`n_scenarios=52`，`n_spots_per_base=1080`。此为完成报告，不替代单项结果重算。

### 2. 底层构建器
`D:\Research\STdeconv_benchmark\data\groundtruth\build_seqfishplus_rarecell_noleak.py`
- 默认输入：`D:\Research\STdeconv_benchmark\data\seqFISH_PLUS_CaiGroup\sourcedata\cortex_svz_counts.csv`、`cortex_svz_cellcentroids.csv`、`celltype_annotations\cortex_svz_cell_type_annotations.csv`；按 `louvain` 映射到 `L{integer}`。
- `make_cell_uids` 用 FOV号与细胞ID组合唯一UID；`stratified_split` 按 cell_type 随机划分reference/test并检查**单个基础场景内部**的两个ID集合无交集。
- `make_test_profiles` 用 **test分区细胞** 文库归一化后按cell type求平均profile。伪spot模拟使用该test profile；reference分区计数及注释写到 `sc_reference_counts.csv` / `sc_reference_labels.csv`。
- `build_compositions`：三个目标类型与六档稀有水平 `[0,.005,.01,.03,.05,.10]` 轮转平衡；每spot 200个虚拟细胞单位，目标数为 `round(level*200)`；其余背景类型随机选取 `k` 种，Dirichlet权重后multinomial分配。**200是比例构造的虚拟单位，不是200个真实独立细胞观测。**
- `build_expression`：每spot `multinomial(20000, proportion @ test_mean_profiles)`；`save_outputs`：4档深度中，1.0为该全深度矩阵，.5/.25/.1分别对全深度矩阵用 `binomial(full_count, fraction)` 降采样；低深度视图共享同一基础组成和同一全深度表达来源。
- 输出 `pseudo_spot_ground_truth.csv`、`pseudo_spot_ground_truth_counts.csv`、`spot_metadata.csv`、`cell_split_manifest.csv`、`cell_split_summary.csv` 和4档表达矩阵；`pseudo_spot_locations.csv` 为人为网格坐标，不是生物实际空间位置。
- `build_config_and_audit.json` 包含source路径、seed、reference/test数、重叠、表达模型、深度等。

### 3. 52场景 CARR 评估
已归档运行器 `CARR-lite-V2/source-snapshot/CARR_lite_v2_52scenario/carr_lite_v2_52scenario.py` 读取 `scenario_views/scenario_view_manifest.csv`、真值、元数据、基线 `predictions/Tangram_self_benchmark.csv` 和表达矩阵。其训练采用13基础条件分折，整个基础条件的四档深度同时留出。

新增 RCTD/CARD 自身基础预测的评测结果和配置已上传：
- `CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/originals/RCTD_metrics_by_scenario.csv`
- `CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/originals/CARD_metrics_by_scenario.csv`

### 4. 严谨限定
- 单个基础场景的reference/test细胞ID互斥是源码可见机制，**但13基础场景反复对同一原始数据重新随机分割，不等于13个基础条件互为独立细胞/供体**。截至当前用户决定，先不开展更深入数据泄漏审查；论文必须避免声称已证明全场景源细胞严格独立。
- 原始计数、质心和注释的对齐：底层脚本检查行数相等、部分索引/UID一致性，但代码展示中未见完全独立的跨文件细胞配对真实性验证。
- 所有实验为半模拟：使用真实来源平均表达谱，多项抽样合成比例与表达。spot / depth / seed / base scenario 均不自动等价独立生物学样本。
- 正式方法与指标仍应在收到原始完整脚本/manifest后确认；不可据本摘要推断未知结果。
