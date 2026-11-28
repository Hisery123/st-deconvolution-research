# CTW-RF / CARR-lite V2 原始结果审计与硕士论文交接（2026-11-28）

## 文件来源与核验范围

- 本包原始文件由用户在2026-11-28直接从Windows科研电脑上传；重命名仅用于区分重复文件名，未修改其内容。
- CTW：54行方法/采样/池汇总，1392行冻结权重；DLPFC合成检查集8行指标、66行冻结权重。
- CARR：RCTD 260行、CARD 260行，共520行（各52视图×5种配置）；两个run_config明确指出 `status=exploratory`。
- 通过的检查：关键列非空，核心组合去重；CTW两份权重在每组及细胞类型内求和为1；CARR同一52视图、每视图5配置匹配。
- 检查**没有涵盖**原始spot级预测、输入真值、训练脚本、随机数状态、场景生成流程或跨动物独立性；不能据此判定数据来源和拆分完全可靠。

## 第三章：CTW-RF

- CTW-SoftOpt对GlobalStacking的spot平均JSD获胜 `6/6`，对EqualWeight获胜 `5/6`；唯一EqualWeight反例为 `cell_uniform/strong2`。
- 矩阵RMSE对GlobalStacking获胜 `4/6`；细胞类型聚合RMSE对GlobalStacking获胜 `4/6`。这些6组来自同一来源，不是6个独立生物学重复。
- `CTW_figA_full6_celltype_weights`：两种采样场景full6中19个细胞簇ID与6种基础方法的冻结权重；**L数字不是皮层L层标记**。
- 若原始训练伪spot中有未出现的细胞类型，其冻结权重不能被解释为该类可靠性的实验证据，正式论文须与来源细胞分布对照。
- DLPFC合成检查集（200合成spot）JSD：SoftOpt=0.022651、GlobalStacking=0.022718，绝对差=0.000067；差异很小。
- 同一合成检查集矩阵RMSE：SoftOpt=0.052556、GlobalStacking=0.052471，SoftOpt略差。真实DLPFC切片没有真值，不能外推性能增益。
- `CTW_figB_DLPFC_weights_synthetic`：包含七类细胞×三NNLS基础方法的冻结权重以及四策略的合成检查集JSD；真实12张切片只用于数值部署及分布描述。

## 第四章：CARR-lite V2

- **RCTD**：Gate a30目标RMSE `0.057889 → 0.030963`（下降46.5%）；平衡AUPRC `0.544822 → 0.557102`。目标RMSE改善 13/13基础场景（52/52视图）；平衡AUPRC改善 10/13基础场景（39/52视图）。
- **CARD**：Gate a30目标RMSE `0.037203 → 0.031372`（下降15.7%）；平衡AUPRC `0.552306 → 0.555613`。目标RMSE改善 13/13基础场景（52/52视图）；平衡AUPRC改善 9/13基础场景（37/52视图）。
- 对两基础方法都必须保留AUPRC下降的场景，不得用52视图当独立动物样本进行显著性检验。
- `CARR_figA_13_scenario_target_RMSE`：按基础场景先汇总四档深度后做同场景对照（原始、AbundanceOnly、Gate a30）。
- `CARR_figB_13_scenario_AUPRC_delta`：Gate a30与原始方法的平衡AUPRC差值，显示下降的负结果。
- 现有配置列出了52个基础方法预测文件路径和固定参数，但**没有给出场景生成数据的原始来源/采样算法/深度扰动细节**；对应论文待补标记未解决。
- `HGBC_a30`只是实验CSV使用的配置代码，写正式稿时应核实与论文称为Gate a30的实现一致，不能仅凭命名推断。

## Claude可执行的论文整合动作

1. 以CSV为唯一数值依据，在第三章补充合成检查集（含JSD和RMSE方向）和两组权重图；不要覆盖此前已补的DLPFC皮层分层图。
2. 在第四章加入逐基础场景RMSE、AUPRC双图；检查正文V1中表4-1的52视图均值和负结果是否与本批CSV一致。
3. 完善图题、图注、图号及引用，保持研究主线和成熟学术写作口吻，不按实验运行次序叙述。
4. 继续标记尚未解决的：CARR场景生成的原始来源与算法、CARR完整方法稿、Tangram 52场景原始结果及seqFISH+评价指标计算脚本；文献/学位模板待后期。
5. 论文整体仍在独立LaTeX压缩包中；这些图与数据仅在GitHub/本交付包归档，不代表PDF已更新。

## 图件清单

- `figures/*.svg`：可编辑矢量图；同名PDF适合插入LaTeX；同名PNG仅为预览。
- `make_thesis_figures.py`：无需重训、从冻结CSV重建所有图和派生CSV。
- `originals/`：用户原始数据及配置（因名称冲突做明确重命名）；`SHA256_ORIGINALS.txt`记录哈希。
