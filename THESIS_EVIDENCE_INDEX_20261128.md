# Claude 硕士论文资料入口（2026-11-28 最新补充已完成）

**状态：已开始论文写作，禁止把旧的“待实验”记录视为当前必须重跑。** 本页是资料导航，不是统计结论或正式发表证明。论文最新实验结果以本次上传的 CSV、原始代码和运行配置为依据；2026年早期稿件作为历史写作与方法出处。

## 请先读取（顺序）
1. [AGENTS.md](AGENTS.md)、[学术贡献与写作规范](ACADEMIC_WRITING_AND_CONTRIBUTION_STANDARD.md)、[硕士论文六章蓝图](MASTER_THESIS_WRITING_BLUEPRINT_20261127.md)、[PROJECT_STATE.md](PROJECT_STATE.md)。
2. 本页新增 CTW、CARR 原始结果与数据图；注意各图标注的评价单位。
3. 第五章独立资料在 [st-clustering-research](https://github.com/Hisery123/st-clustering-research)，不要强行把三项研究合成端到端流水线。

## 第三章 CTW-RF：最新原始数据
- [完整54行 held-out 结果](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/originals/heldout_metrics_by_scenario_pool.csv)
- [冻结细胞类型级融合权重](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/originals/frozen_weights_by_scenario_pool.csv)
- [六方法配置](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/originals/run_config_six_method.json)
- [DLPFC合成检查集指标（8行）](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/originals/synthetic_donor_holdout_metrics.csv)
- [DLPFC冻结融合权重](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/originals/frozen_fusion_weights.csv)
- [DLPFC应用配置](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/originals/run_config_DLPFC.json)
- [全六方法、细胞类型权重 SVG（新按CSV重绘）](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/figures/CTW_celltype_weights_full6_redrawn.svg)
- [DLPFC冻结权重及合成检查 SVG（新按CSV重绘）](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/figures/CTW_DLPFC_weights_and_synthetic_check_redrawn.svg)
- [原始指标审计交接](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/AUDIT_AND_HANDOFF.md)
- **已先前归档**：[DLPFC真实切片层级组成原始CSV、两张SVG、Matplotlib脚本及第3章拟插入文字](CTW-RF/experiments/thesis_figures/2026-11-28_dlpfc_layer_composition/README.md)。

科学边界：CTW的6组池/场景不是6个独立供体。JSD相对GlobalStacking六组优势，不意味着所有指标或所有对照均胜出。DLPFC真实Visium无每个spot真实细胞比例；合成检查集可计算误差，真实切片只能描述分布与层级趋势。合成检查集 CTW_SoftOpt JSD = 0.0226511254，GlobalStacking JSD = 0.0227180682；但对应 matrix_RMSE = 0.052555954 与 0.052471104，RMSE并未胜出。

## 第四章 CARR-lite V2：最新原始数据
- [RCTD：52视图 × 5配置 = 260行](CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/originals/RCTD_metrics_by_scenario.csv)，[RCTD配置](CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/originals/RCTD_run_config.json)
- [CARD：52视图 × 5配置 = 260行](CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/originals/CARD_metrics_by_scenario.csv)，[CARD配置](CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/originals/CARD_run_config.json)
- [13基础场景平均目标RMSE（新按CSV重绘 SVG）](CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/figures/CARR_13base_target_RMSE_redrawn.svg)
- [13基础场景AUPRC正负变化（新按CSV重绘 SVG）](CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/figures/CARR_13base_AUPRC_delta_redrawn.svg)
- [补充实验前的CARR中文论文原始TeX（历史稿，不可直接照抄旧实验数值）](CARR-lite-V2/manuscript/historical/CARR-lite_V2_Method_Paper_Chinese_2026_pre_supplement.tex)
- [52场景生成过程：来自用户亲自读取代码的可追溯方法说明](CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/SCENARIO_GENERATION_PROVENANCE.md)
- [已归档的CARR 52场景运行器](CARR-lite-V2/source-snapshot/CARR_lite_v2_52scenario/carr_lite_v2_52scenario.py)
- [MERFISH 5切片完整15行证据记录](CARR-lite-V2/experiments/records/2026-11-24_merfish_moffitt_all_15_fov_metric_rows_verified.md)
- [seqFISH+五FOV严格参考来源复核记录](CARR-lite-V2/experiments/records/2026-11-23_reference_only_seqfishplus_all_fov_paired_confirmed.md)

科学边界：13个基础条件×4深度=52个**配对模拟视图**，不等于52个独立生物样本。RCTD/CARD 13基础条件平均目标RMSE均有改善；balanced AUPRC的13条件中分别有10和9个改善，剩余负例应报告。两份run_config为 exploratory。新旧稿件中的 Tangram / RCTD / CARD不能被偷偷合并为同一模型或同一次独立测试。MERFISH 5 sections 来自同一动物；seqFISH+ 5 FOV 来自同一数据域。

## 2026-11-28 最终补齐归档：已上传且远端核验

本仓库已直接保存以下所有文件。原始图形文件均为 **从用户上传的原件按字节上传**，而非替代渲染；对应Git blob SHA已与本地源ZIP生成的SHA逐项比对。2026-11-28完整材料包内 **87个普通路径文件均完整提交**，唯一的CTW历史原始ZIP因直传限制拆为5个按顺序连续的原始二进制分片，附校验说明，未丢失原始字节。

- **第三章正式补图（原版PDF/PNG/SVG）**：[CTW权重图与DLPFC权重/合成检查图](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/figures/)。与旧历史图件分开；这两张新图用于补充2026-11月真实数据。
- **第四章正式补图（原版PDF/PNG/SVG）**：[CARR 13场景目标RMSE、AUPRC图](CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/figures/)。
- **完整科研绘图ZIP及可重复运行脚本**：[冻结绘图交付包](thesis_assets/2026-11-28_CTWRF_CARR_frozen_figure_bundle/README.md)，包括[原始压缩包](thesis_assets/2026-11-28_CTWRF_CARR_frozen_figure_bundle/ctw_carr_supplement_thesis_figures_20261128.zip)、[Matplotlib脚本](thesis_assets/2026-11-28_CTWRF_CARR_frozen_figure_bundle/make_thesis_figures.py)、[13场景派生表](thesis_assets/2026-11-28_CTWRF_CARR_frozen_figure_bundle/derived/CARR_13_base_scenarios_paired.csv)、原始CSV/JSON副本、校验和与审查说明。
- **CTW原始会议论文（历史写作材料）**：[原始TeX/PDF/Bib及配套历史配图](CTW-RF/manuscript/historical/2026_pre_supplement_original/)，另有[原始ZIP五分片及恢复说明](CTW-RF/manuscript/historical/2026_pre_supplement_original/archive_split/README.md)。历史稿件不证明已正式发表；必须使用2026-11月最新CSV作实验结论。
- **CARR补充实验前的原始论文**：[中文TeX](CARR-lite-V2/manuscript/historical/CARR-lite_V2_Method_Paper_Chinese_2026_pre_supplement.tex)、[PDF](CARR-lite-V2/manuscript/historical/CARR-lite_V2_Method_Paper_Chinese_2026_pre_supplement.pdf)。
- **本机真实源代码和原始场景证据**：[三份Python脚本、13基础场景审计、52份Tangram预测、清单及构建配置](CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/local_sources/)。具体包括 `build_rarecell_52scenario_suite.py`、`build_seqfishplus_rarecell_noleak.py`、`run_carr_lite_v2_seqfishplus_5fold.py`、52份`Tangram_self_benchmark.csv`、5份场景manifest/构建记录和13组基础场景细胞隔离记录。

**边界**：本次“资料已上传”只表示完整交付包涉及的代码、图件和汇总结果能够从GitHub读取，不代表不存在任何科学局限，也不代表整个原始表达矩阵、逐spot真实空间数据或学校最终论文模板都已上传。半模拟52视图仍是13个基础条件派生的配对设置，五FOV、五切片不得充当独立生物学重复。

## Claude 交付任务
1. 读取论文V1后，按章节追溯所有数据结论到上面的CSV；优先完成第三章CTW的冻结权重/合成检查以及第四章CARR RCTD/CARD 52视图的结果与消融分析，插入可编辑SVG并写规范图注。
2. 将第3章已归档的真实DLPFC层级组成图整合入3.4.6；说明没有原生真值，不宣称实际切片的定量准确性提升。
3. 旧CARR TeX只负责补充准确的三分支设计及历史Tangram/seqFISH+叙事；最新CSV优先，不可用论文旧摘要覆盖新增对照数值。
4. 负结果、局限、重复结构全部保留。文献与学校模板、封面等可暂缓，但不得杜撰引用或发表状态。
5. 编译大论文V2，逐项汇报已补/未补红色标记，并提供更新LaTeX和PDF供复核。所有科研结论仍须对应具体原始CSV/源代码；遇到历史稿和最新原始结果不一致，以最新原始结果为准，标记证据限制。
