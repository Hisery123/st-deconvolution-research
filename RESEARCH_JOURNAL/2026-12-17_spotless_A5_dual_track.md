# 2026-12-17 午后｜Spotless A4_simple / A5-A 成果检查点与双线分工

状态：S4 定向确认完成当前一轮；候选保留，S5 正式协议尚未冻结。来源：用户 Windows/WSL 终端回传，非助手读取本地原始文件。历史 A0–A4（含负结果）见 [凌晨检查点](2026-12-17_spotless_A4_checkpoint.md)。12项指标转录见 [开发指标 TSV](../Spotless-lightweight/records/2026-12-17_development_metrics_transcribed.tsv)，15行含3条历史基线，A5-A及S1-8按R打印精度保存，不补造小数。原始预测、完整指标、trace、脚本仍在用户本地，待同步核验。

## 1. 算法与开发结果

- A4_simple（parent A0）：原版 NNLS 的 reference 平均表达谱及交集基因、原始空间 counts，逐spot NNLS 初值后五次预测均值倒数加权，最后按和归一化。删去 A4 的 RCTD 筛选与校正。权重下限1、迭代5轮固定，不声称是新数学机制。
- A5-A（parent A4_simple）：预测比例严格小于0.02置零，剩余比例除以行和。阈值为看过三个开发样本误差后选择，属于调参；不声称为独立测试。官方指标不改。
- A4_simple 对 NNLS：S1-1、S1-4、S5-1 三场景 JSD下降约56.83%、59.23%、56.18%，RMSE同时下降，通过此前 JSD降≥5%且RMSE不恶化的探索标准。
- A5-A 对 A4_simple：S1-1、S1-4、S5-1、S1-8 的 F1 变化 +.115/+.126/+.076/+.125，平均+.1105；JSD/RMSE 4/4降低，Recall分别降.008/.010/.019/.007（按官方三位小数）；达到此前 F1增≥.03、JSD不恶化、Recall降≤.02 三项开发护栏。未测A5端到端资源，不能说完整效率验收通过。PRC及ROC 4/4降低。RCTD在已有三场景JSD/RMSE均优于A5-A；A5-A F1仅在前两场景高于RCTD，肾脏.677 vs .679。S1-8没有NNLS/RCTD对照结果。
- A5-A固定阈值不是充分的原创性；A4_simple是Poisson型IRLS/NNLS，需审查经典恒等链接Poisson拟合及MuSiC/SpatialDWLS/NLSDeconv/FlashDeconv等最近邻。此前初筛不等于全面查新；不宣称新算法、SOTA或已足够发表。

## 2. A5-D0诊断（官方round(p,2)>0，真值>0）
列顺序：预测丰度 <1%、[1%,2%)、[2%,5%)、[5%,10%)、≥10%。单位为spot×cell type条目，不是独立重复。

|场景|FP各箱|TP各箱|FP总数|TP总数|FN总数|Precision|Recall|
|---|---|---|---:|---:|---:|---:|---:|
|S1-1|437,470,507,264,125|3,15,51,136,2065|1803|2270|13|.5573288|.9943057|
|S1-4|393,472,484,218,83|9,9,34,127,1722|1650|1901|10|.5353422|.9947671|
|S5-1|326,399,580,393,579|13,23,74,165,1501|2277|1776|75|.4381939|.9594814|

三场景预测低于2%且被官方判为阳性的条目中 FP2497/总2569（97.20%）；TP72。真实比例在(0,.02]的条目为零。肾脏另有579个≥10%的FP，阈值并不能解决全部问题。诊断与官方precision/recall一致至三位小数，但预测文件无spot ID，逐行身份仍须核验。初次诊断失败：readRDS bad 'file' argument（旧R factor路径），stringsAsFactors=FALSE及显式字符转换后成功。A4_simple首次Docker pipe连接失败，启动引擎后成功；均无算法改动。

S1-8 stress test（真阳性spot数/A4检出/A5检出）：
Astro 140/140/139; Endo 113/113/113; L23IT 127/127/127; L4 121/118/115; L5IT 78/74/71; L5PT 96/96/96; L6b 81/80/80; L6CT 71/69/67; L6IT 153/152/152; Lamp5 110/110/110; Macrophage 113/113/113; NP 89/89/89; Oligo 22/20/18; Pvalb 153/153/153; Sncg 122/122/122; Sst 90/90/88; Vip 115/115/115; VLMC 131/131/131. Oligo出现spot最少，漏检由2变4；不能宣称保护稀有/低丰度细胞。

额外只读真值检查：S1-7（677 spots/18类/1792阳性条目）、S5-8（782/16/1994）、S1-10（699/18/2386）的最小正丰度均.1，(0,.01]、(.01,.02]、(.02,.05]均0。前四性能场景的(0,.02]也均0。七个已检查rep1全部标为开发/已见，不用作最终独立测试。S1-10文件名real不意味着真实组织独立真值。停止寻找该问题数据；暂缓A5-B自适应筛选，未来支线需提出有数据支持的假设。其他未见rep亦可能共享参考/细胞池，不能当独立供体；先核查参考与生成池重叠、统计层级。不得用已知测试标签选阈值。

## 3. 资源（探索性，非公平加速比）
|场景|NNLS直接容器内子进程秒|A4_simple同计时秒|RCTD Nextflow task realtime秒|RCTD peak_rss GB|RCTD CPU%|RCTD workflow总秒|
|---|---:|---:|---:|---:|---:|---:|
|S1-1|NA|NA|654|6.0|2359.7|662|
|S1-4|47.8281900882721|79.6732752323151|833|6.1|2396.0|841|
|S5-1|14.4112598896027|35.5597324371338|720|3.3|2416.9|726|

S1-4 RCTD task hash 5c/dc49e7, metrics ea/180db0; S5-1 ff/9b8133, metrics 4b/e89dea. RCTD trace 文件 rctd_s1_4_rep1_trace.tsv、rctd_s5_1_rep1_trace.tsv（报告/时间线同前缀）。S1-4 workflow completed 12:41:58；S5-1 13:00:41 (2026-12-17)。A4_simple缺峰值内存；A5-A未测完整耗时；线程/环境及计时边界不同，不据此宣称10–20倍正式加速或内存更低。

## 4. 本地文件及复现（尚未同步）
根 D:\paper\spotless-benchmark；WSL /mnt/d/paper/spotless-benchmark；官方上游已读commit a7a606695906147881661d5b0c77b8e098258824，本机完整SHA、镜像digest待核对；Zenodo v7（MD5见凌晨日志）。基线 outputs/results 与 deconv_proportions 及根trace（实际目录为 results/ 与 deconv_proportions/）。
- candidate_experiments/A4_simple/{run_A4_simple.R,proportions_A4_simple.tsv,metrics_A4_simple.tsv,proportions_S1-8_rep1.tsv,metrics_S1-8_rep1.tsv}
- candidate_experiments/A4_confirm/{s1_4_rep1,s5_1_rep1}/{proportions_NNLS.tsv,proportions_A4_simple.tsv,metrics_NNLS.tsv,metrics_A4_simple.tsv,runtime.tsv}
- candidate_experiments/A5_A/{proportions_S1-1.tsv,metrics_S1-1.tsv,proportions_S1-4.tsv,metrics_S1-4.tsv,proportions_S5-1.tsv,metrics_S5-1.tsv,proportions_S1-8_rep1.tsv,metrics_S1-8_rep1.tsv}
- 数据名（standards/）：silver_standard_1-1/brain_cortex_artificial_uniform_distinct_rep1.rds；1-4/brain_cortex_artificial_diverse_overlap_rep1.rds；1-8/brain_cortex_artificial_regional_rare_celltype_diverse_rep1.rds；5-1/kidney_artificial_uniform_distinct_rep1.rds（各目录完整前缀silver_standard_）。reference/silver_standard_1_brain_cortex.rds（18类）、reference/silver_standard_5_kidney.rds（16类）；annot celltype。
- A4_simple源代码由官方 subworkflows/deconvolution/nnls/script_nf.R 副本在 `x <- nnls(basis_matrix, each_spot)$x` 后插入下面5行逻辑（从已执行命令重建，未逐字核验本地文件）：
```r
for (k in seq_len(5)) {
    mu <- as.vector(basis_matrix %*% x)
    sw <- 1 / sqrt(pmax(mu, 1))
    x <- nnls(basis_matrix * sw, each_spot * sw)$x
}
```
  其余不改，保留原 x/sum(x)。完整生成及调用命令见凌晨日志第6节，已执行成功。
- A5-A后处理核心（按实际执行命令）：
```r
p <- as.matrix(read.table(pred, header=TRUE, sep="\t"))
stopifnot(all(is.finite(p)), all(p>=0))
p[p < 0.02] <- 0
stopifnot(all(rowSums(p)>0))
p <- p / rowSums(p)
stopifnot(max(abs(rowSums(p)-1))<1e-8)
write.table(p, props, sep="\t", quote=FALSE, row.names=FALSE)
```
  使用 csangara/sp_nnls:latest 运行原版及A4；csangara/sp_eval:latest 后处理及官方 subworkflows/evaluation/metrics.R --props_file ... --sp_input ... --output ...。官方 metrics.R 使用每spot RMSE再平均、每spot JSD再平均、分类先round(pred,2)，PRC/ROC使用连续比例。不改变官方评价。
- 文件清单用户回传：650个Silver模拟RDS、15个Gold空间RDS、12个reference目录RDS。不是650个独立生物学样本。

## 5. 用户决策：两条研究线
用户2026-12-17要求先GitHub归档并分成保底普通SCI原创方法目标与Claude主导的拔高研究。候选A4_simple+A5-A保留。具体任务和支线约束见 [双线任务书](../Spotless-lightweight/DUAL_TRACK_HANDOFF.md)。现有CTW-RF/CARR-lite及毕业论文历史不改变。普通SCI是目标不是承诺；创新性及未见正式结果可能否定方法稿。两线服务同一论文，不能把相同结果重复投稿。

主线唯一下一实验：SpatialDWLS 官方 S1-1 rep1（尚未收到任何运行日志，不标完成）。PowerShell：
```powershell
wsl -d Ubuntu --cd /mnt/d/paper/spotless-benchmark -- bash -lc 'NXF_VER=24.10.9 ~/nextflow run main.nf -profile local,docker --mode run_standard --standard silver_standard_1-1 -c standards/standard.config --sp_input standards/silver_standard_1-1/brain_cortex_artificial_uniform_distinct_rep1.rds --methods spatialdwls -with-trace spatialdwls_s1_1_rep1_trace.tsv -with-report spatialdwls_s1_1_rep1_report.html -with-timeline spatialdwls_s1_1_rep1_timeline.html'
```
成功则读取指标及trace，失败贴日志，不自行改依赖。此后审查最近邻及公平效率，制定冻结的独立正式评价协议；不要重跑已完成实验或等待支线才开始论文框架。
