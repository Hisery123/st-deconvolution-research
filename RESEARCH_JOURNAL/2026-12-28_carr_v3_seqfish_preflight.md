# 2026-12-28 CARR V3 本机验证交接

用户决定暂停，先补实验，论文后写。以下本机状态据用户提供的 PowerShell 输出记录。

- 本地 main 从 f80ffdf 快进至 770c700。Windows + WSL + Docker，Nextflow 24.10.9，RTX 4070 Laptop，镜像 carr/tangram-gpu:v1。check 十项测试通过。
- smoke 在本机经 Nextflow 完成 9 个任务，耗时 1 分 23 秒，输出 D:\Research\carr_v3_runs\smoke\summary。B08 单次简化运行 primary_PASS=false，rare_quantification_claim_allowed=false，仅核验流程。
- 本机未跑 confirm，暂缓重复 32 组。开发机正式结果见 [RESULTS.md](../CARR-lite-V2/frontend_v3/RESULTS.md)，主对比通过，不等于本机复现或独立生物学验证。
- seqFISH+ 数据目录 D:\Research\STdeconv_benchmark\data\groundtruth\seqfishplus_cortex_real_spatial_noleak 下 held_out_FOV0 至 held_out_FOV4 共列出 30 个非空 CSV。只查了文件清单，尚未核实矩阵和标签。

## 下次第一步（未执行）

用户手动运行一次只读检查。工作目录挂载 D:\Research\st-deconvolution-research\CARR-lite-V2\frontend_v3，使用上述镜像的 carrfe.common.load_inputs，依次读取五个 FOV 的 sc_reference_counts.csv、sc_reference_labels.csv、pseudo_spot_expression.csv。输出矩阵维度、共同基因数、空点数及各类型参考细胞数，核查五折拆分可行性。预测前不读取测试真值。无需重做目录清点。

## 后续安排

冻结 V3 方法，先做 seqFISH+ 五个留出视野，再做 MERFISH 五切片、同输入 RCTD 对照，最后评估是否需要补敏感性与效率实验。复用已有工作流，适配真实数据的目标类型和评分须在查看测试真值前确定。视野与切片不视作独立动物。尚未启动新版真实数据实验。
