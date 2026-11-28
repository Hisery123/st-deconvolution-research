# Claude 硕士论文资料入口（2026-11-28 最新补充归档）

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

## 已确认在用户 Windows 电脑，但**尚未作为文件上传 GitHub**（不要假称已同步）
- CTW早期会议论文原始ZIP/PDF/LaTeX（聊天已收到12MB ZIP，但本轮 GitHub 尚未保存原始二进制包；其发表元数据也未得到官方确认）。
- CARR早期中文论文的PDF：聊天已收到，TeX正文已归档；PDF原文件尚未同步。
- CARR 52场景**底层源代码文件**：
  `D:\Research\STdeconv_benchmark\data\groundtruth\build_rarecell_52scenario_suite.py`；
  `D:\Research\STdeconv_benchmark\data\groundtruth\build_seqfishplus_rarecell_noleak.py`；
  `D:\Research\STdeconv_benchmark\run_carr_lite_v2_seqfishplus_5fold.py`。
  用户在聊天中已粘贴前两份完整/主要源码供方法审查，但**GitHub没有这些原始文件字节版本**。代码与数据的精确版本须以后续原件为准。
- 本机另保存：13个基础场景的`base_build_manifest.csv`、`scenario_manifest.csv`、`suite_build_summary.json`、52视图清单`scenario_view_manifest.csv`，以及各视图`predictions/Tangram_self_benchmark.csv`（本机核对 52/52）。这些**尚未复制到GitHub**。
- 四张从完整材料包先前生成的原版SVG/PDF/PNG及 `make_thesis_figures.py` 原件尚未直接写入GitHub；此仓库新增的四张SVG是**依据原始CSV在远端重新绘制的可编辑数据视图**，绝非声称与本地原图字节一致。

## Claude 交付任务
1. 读取论文V1后，按章节追溯所有数据结论到上面的CSV；优先完成第三章CTW的冻结权重/合成检查以及第四章CARR RCTD/CARD 52视图的结果与消融分析，插入可编辑SVG并写规范图注。
2. 将第3章已归档的真实DLPFC层级组成图整合入3.4.6；说明没有原生真值，不宣称实际切片的定量准确性提升。
3. 旧CARR TeX只负责补充准确的三分支设计及历史Tangram/seqFISH+叙事；最新CSV优先，不可用论文旧摘要覆盖新增对照数值。
4. 负结果、局限、重复结构全部保留。文献与学校模板、封面等可暂缓，但不得杜撰引用或发表状态。
5. 编译大论文V2，逐项汇报已补/未补红色标记，并提供更新LaTeX和PDF供复核。若本页“尚未上传”文件影响方法证据，标记待核实，不得假装已阅读全文。
