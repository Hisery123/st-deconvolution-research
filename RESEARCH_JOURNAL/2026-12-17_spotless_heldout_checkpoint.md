# 2026-12-17 日终检查点｜Spotless A5-A 六方法留出验证
日期：2026-12-17（Windows 用户日志本地 UTC+8）。状态：主线核心模拟实验 COMPLETED；真实数据、效率复测及最终对齐审计 PLANNED。用户手动执行，助手核查上传的三份结果表；不是助手远程操控 Windows。遵循项目总控、计算实验日志模板、RESEARCH_SKILL_V2.0。

## 1. 数据、代码和环境
- 官方 Spotless upstream https://github.com/saeyslab/spotless-benchmark commit a7a606695906147881661d5b0c77b8e098258824；Zenodo v7 standards.tar.gz，MD5 5021B79D59892DE76BFB1CFDEAE8A5E6（此前用户核验）。本地 D:/paper/spotless-benchmark；WSL /mnt/d/paper/spotless-benchmark，Ubuntu 26.04、Java 21.0.13.1、Docker 29.10.2、Nextflow 24.10.9（NXF_VER=24.10.9 ~/nextflow），WSL 12GB/8GB swap。此前容器 digest 如下（用户回传；本批未逐任务重新采集）：
  - sp_nnls sha256:3c742bfdd0332e71575a73ec167576810d847b6f73c011214a1751c3cdf8a826
  - sp_rctd sha256:d69decd8270909b27babb11b1383de0a2f075db3de1fe6eb51d0e9ba1f46d94a
  - sp_spatialdwls sha256:ae6df635b19b76a79db2197c6e6067c1d12879fa0ee16237379bb2dda1cb8772
  - sp_music sha256:ba37c905a44476bca7f88e1a52163aedb5644745bf042b2a85497862d5069b0f
  - sp_eval sha256:4e12e0e8ca38858fa6b8672b333b0e929f2db21901ba567086cc990a4222875f
  - sp_cell2location sha256:0b707fabd667fe8fc1aaba8619fa9ff23e399aab61539d4ad6ad2079d0ce7e82
  - seuratdisk sha256:180da9416f82d11bb40ca21490d2f3c230fc7740ad853cdbb343694002d5de84
- A5-A 冻结：原版 NNLS 参考谱和交集基因；NNLS 初始化后五轮预测均值加权，最终归一化；低于0.02的比例置0，再行归一化。以下是用户已回传的实际关键代码片段，不是完整本地文件：
```r
for (k in seq_len(5)) {
    mu <- as.vector(basis_matrix %*% x)
    sw <- 1 / sqrt(pmax(mu, 1))
    x <- nnls(basis_matrix * sw, each_spot * sw)$x
}
x/sum(x)
```
在预测矩阵写出前：
```r
stopifnot(all(is.finite(deconv_matrix)), all(deconv_matrix >= 0))
deconv_matrix[deconv_matrix < 0.02] <- 0
stopifnot(all(rowSums(deconv_matrix) > 0))
deconv_matrix <- deconv_matrix / rowSums(deconv_matrix)
```
本地实际文件 candidate_experiments/efficiency_pilot_v1/run_A5_A.R；A4_simple 在 candidate_experiments/A4_simple/run_A4_simple.R；完整文件尚未同步，不能宣称远端完整可运行。原版 NNLS 是 subworkflows/deconvolution/nnls/script_nf.R。经典重加权及阈值并非天然原创；轻量近邻审查不足以证明创新性，正式投稿前核查最近邻及许可。

## 2. 午后开发补充（日志转录，非原始 TSV）
S1-1 SpatialDWLS corr .944486624444828, RMSE .0401147648929266, F1 .889, JSD .0476757242243876。A0-T（原NNLS+2%过滤）S1-1 JSD .128428/RMSE .05715394/F1 .713；S1-4 .1342302/.05967007/.692；S5-1 .35869/.1283048/.514。A5-A 对应 .05029557/.03320271/.829，.04861382/.03248411/.822，.1530886/.06963066/.677。A0-T 肾脏误差轻微变差；A4与阈值贡献需结合已归档开发数据报告，不能将阈值当新发现。S1-8 A5-A Oligo 检出18/22，A4_simple 20/22；七个已检查rep1无真实(0,2%]丰度条目，不声称保护极低丰度。
S1-1 统一4核预算探索性效率（Nextflow realtime/peak_rss）：NNLS 52.7s/6.3GB；A5-A 58.1s/6.3GB；RCTD 187s/5.6GB；SpatialDWLS 274s/9.5GB；MuSiC 257s/10.6GB。NNLS/A5预测与旧版本最大绝对差0/1.054712e-15。此处各法单测，不替代后续留出验证。

## 3. 留出协议（在这批结果产生之前选定）
固定五轮及2%阈值，主指标JSD，验收相比NNLS配对JSD相对降幅中位数>=5%，RMSE配对差中位数<=0，效率目标相对RCTD和SpatialDWLS至少2倍；早期探索性NNLS耗时增幅<=30%目标另保留。六方法：NNLS/A5_A/RCTD/SpatialDWLS/MuSiC/NLSDeconv_SLS。下列七个rep2来自不同参考组织/模拟条件，是留出模拟场景而非独立供体/生物学重复。先前未参与本次A5选型，现已见结果，今后不得作为新候选的独立测试。参考/目标细胞池重叠、真实供体独立性、行/标签顺序仍需最终审计。
|id|reference basename (.rds)|spatial relative path under standards|
|---|---|---|
|s1_2_rep2|silver_standard_1_brain_cortex|silver_standard_1-2/brain_cortex_artificial_diverse_distinct_rep2.rds|
|s2_4_rep2|silver_standard_2_cerebellum_cell|silver_standard_2-4/cerebellum_cell_artificial_diverse_overlap_rep2.rds|
|s3_7_rep2|silver_standard_3_cerebellum_nucleus|silver_standard_3-7/cerebellum_nucleus_artificial_dominant_rare_celltype_diverse_rep2.rds|
|s4_1_rep2|silver_standard_4_hippocampus|silver_standard_4-1/hippocampus_artificial_uniform_distinct_rep2.rds|
|s5_4_rep2|silver_standard_5_kidney|silver_standard_5-4/kidney_artificial_diverse_overlap_rep2.rds|
|s6_8_rep2|silver_standard_6_scc_p5|silver_standard_6-8/scc_p5_artificial_regional_rare_celltype_diverse_rep2.rds|
|s7_9_rep2|silver_standard_7_melanoma|silver_standard_7-9/melanoma_artificial_missing_celltypes_visium_rep2.rds|

## 4. 运行记录
用户确认14次NNLS/A5、21次RCTD/SpatialDWLS/MuSiC、7次NLSDeconv均成功，42/42评价完成。本地 base=candidate_experiments/heldout_v1，每个id下NNLS.tsv、A5_A.tsv、metrics_*.tsv、pilot.nf、trace.tsv、report.html、timeline.html、work；其他三法各在rctd/spatialdwls/music子目录。使用 efficiency_pilot_v1/pilot.config（Docker enabled、--cpus=4、local、terminate），process cpus4 maxForks1，OMP/OPENBLAS/MKL/BLIS_NUM_THREADS=1；RCTD --num_cores 4 --doublet_mode full，MuSiC --sampleID none，SpatialDWLS及MuSiC传rootdir。串行任务，基线按各自官方预处理，未用真值调参；Nextflow trace realtime包括输入读取、算法及写预测，不含独立metrics.R及容器启动外部时间，不是严格冷暖缓存配对。
官方评价 subworkflows/evaluation/metrics.R，参数 --props_file --sp_input --output。JSD及RMSE为逐spot统计后汇总，Pearson同理；PR/ROC扁平化连续比例；检出指标用官方 round(test_props,2)，真值>0，精确公式及缺失处理以固定上游源码为准。无ID预测TSV最终对齐需要核查，不改官方指标。SpatialDWLS s1_2/s3_7/s4_1/s6_8 的corr=NA，日志标准差为零警告；不要当0或静默删掉。

NLSDeconv: https://github.com/tinachentc/NLSDeconv commit 3bbe0a53a8b0f6798eacf7eab9f7298742fd27fd，官方 preprocess.py/deconv.py，CPU推荐SLS（不等同NLS）。沿用sp_cell2location容器Python3.7.12、torch1.11.0+cu113、scanpy1.8.2、scipy1.7.2，作者README Python3.11/torch2.0.1，环境不一致。初次GLIBCXX_3.4.26失败，使用 LD_LIBRARY_PATH=/opt/conda/envs/cell2loc_env/lib:/opt/conda/lib 后通过依赖及微型求解测试。官方SeuratDisk转换raw.var_names变数字；S1-1 X对齐原始RDS后不同条目0；原始计数重建AnnData。S1-1筛2343基因，811x18预测；JSD .4086011/RMSE .1269058/F1 .401；solver 9.2938s，preprocess+predict 14.3183s，不与Nextflow任务时间直接排名。Scanpy rank_genes_groups溢出/无效logFC警告保留，可能影响解释；未改原作者流程。
留出运行：先官方转换、导出MTX/genes/barcodes及原始RDS celltype labels；逐矩阵按名对齐，比较X，使用原始计数，校验注释；PYTHONHASHSEED=0，torch单线程，4 CPU预算，默认Preprocess与SLS，官方删除的少数类型补0并记录，检查预测有限、非负、行和1。程序位于 nlsdeconv_inputs/run_nlsdeconv.py；各id/nlsdeconv/含 NLSDeconv_SLS.tsv、metrics_NLSDeconv_SLS.tsv、run.log、runtime.json。用户确认7次成功；逐场景核验数值、警告、删除类型及计时文件未上传，不能断言所有X与原始计数相等或将时间纳入同口径效率排名。

## 5. 已上传且独立复算的原始证据
目录 [records/2026-12-17_heldout_v1](../Spotless-lightweight/records/2026-12-17_heldout_v1)：
- six_methods_metrics.tsv：42行、12指标、6方法x7，无重复键；corr四处NA，其余无缺失。SHA256 faa0c0c6c763c80d435c822a09955a27ef6f9d934d08183be1e7d67e833aa040；Git blob 4b1bd941c7dd9f77962adc69ffe8b124a91c0c58。
- six_methods_medians.tsv：6行；SHA256 6d71b1476269e6d13a7b4b60a189eaa8ccd8a6b7f5d75670a6d3f253ffd7537e；Git blob 1fe02dd179c21478129a81782c43e8b8fb65d503。
- five_methods_runtimes.tsv：35行；SHA256 a85cfde2c406a1bd541748ed60edcb2a52da923a2b5010368505771d6a0d2ee7；Git blob 0ddfe96ba64ad4a546beef3da0eaf681dedfcaf1。
原始三个上传文件字节哈希已与GitHub blob核验。尚未上传完整本地代码、每spot预测、各任务原始日志/报告或NLSDeconv runtime.json。不能将此次存档称为全部本地工程同步。

|method|median JSD|median RMSE|median Corr|median F1|sum realtime s|median paired time(method)/time(A5-A)|
|---|---:|---:|---:|---:|---:|---:|
|A5_A|.054959279|.063084028|.933142689|.787|166.4|1|
|RCTD|.061322255|.070650437|.892076249|.694|1246|10.000|
|SpatialDWLS|.102641820|.071688497|NA|.890|1223|5.793|
|MuSiC|.125322025|.080599030|.906620952|.502|1084.2|3.735|
|NNLS|.150737188|.088999069|.881813361|.600|104|.661|
|NLSDeconv_SLS|.256555025|.125880450|.694726513|.415|NA|NA|

A5 vs NNLS 七场景12指标全部改善；JSD相对降幅中位数57.85179%，RMSE41.57534%，F1绝对提升中位数.182。JSD各场景名次3,2,1,2,3,3,1，全部前三；JSD胜RCTD4/7、SpatialDWLS2/7；RMSE胜RCTD5/7、SpatialDWLS4/7；F1胜RCTD6/7、SpatialDWLS1/7。中位数最优不等于全面最优，不作统计显著性或SOTA宣称。速度比用每场景配对比值再取中位数，非总耗时比。相对RCTD范围4.24–16.94倍，SpatialDWLS5.14–18.04倍，MuSiC2.48–10.48倍。A5相对NNLS耗时中位数1.5135倍（+51.35%，早期30%目标FAIL），累计耗时+60%；黑色素瘤任务RSS 5.6 vs 4.5GB，不能声称全面省内存。五种方法同预算单次测量，RSS为任务估计，复测和计时边界审计仍需做。当前结论：精度目标PASS，复杂基线速度目标PASS（描述性）；算法本身原创性与发表仍待确认。

## 6. 明日接续及双线保护
主线保留冻结A5-A，停止新增模块/基线；先保全本地真实脚本和预测对齐证据（仅用户许可公开的文件），审计缺失corr、NLSDeconv日志及数据来源；再选择少量真实空间数据，区分有无组成真值；代表场景公平效率重复测量；图和论文依据真实TSV。原始数据留本地，不上传大矩阵或受限材料。不重跑42次已完成工作。优先毕业与普通SCI，不盲目追顶刊。
创新支线 research/spotless-innovation 仍在午间检查点 c24cbedf17fabeb2ad81ea8c1a7f098a60d07038，未移动；Claude 后续以主线最新存档为只读证据或经用户同意fast-forward，在独立分支开发。已经展示的rep2结果不得用于新候选的选择后再称独立测试；用原开发rep1小试，胜出后另定新未见测试，不能直接改主线。合并须用户审核。无增益保留负结果，不影响主线写作。
