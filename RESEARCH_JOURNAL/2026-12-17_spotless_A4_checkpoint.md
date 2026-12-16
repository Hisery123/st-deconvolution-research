# 2026-12-16晚—2026-12-17凌晨｜Spotless正式开发样本与A4日终交接

用户决定今天停止，明天继续。最新研究状态：S4定向确认（A4通过单开发样本探索门槛）；不是独立验证、论文创新已成立或毕业论文已变更。CTW-RF、CARR-lite与其他仓库历史保持不动。依据用户贴出的Windows/WSL终端结果归档，未直接读取或上传本地原始文件；以下数值为原日志转录。助手未运行本地实验。

## 1. 环境与数据
- 官方 https://github.com/saeyslab/spotless-benchmark ，本地 D:\paper\spotless-benchmark，WSL /mnt/d/paper/spotless-benchmark。上游已读源码 commit a7a606695906147881661d5b0c77b8e098258824；本地完整git SHA及镜像digest待记录；Nextflow脚本revision d19a4fbc3a不是完整git SHA。仅本地rootdir配置适配，官方基线源码/评价不改。
- WSL Ubuntu 26.04、Java21.0.13.1、Docker Engine29.10.2、Nextflow 24.10.9（NXF_VER=24.10.9 ~/nextflow），Docker数据迁D盘。物理RAM 15.78 GiB；WSL初始7.6GiB/2GiB swap，后改.wslconfig memory=12GB,swap=8GB,swapFile=D:\\wsl-swap.vhdx；重启后free -h显示11GiB/8GiB。localhost代理警告不阻断当前计算。
- Zenodo v7 https://zenodo.org/records/11074215 ：standards.tar.gz 6,856,578,145 bytes，MD5 5021B79D59892DE76BFB1CFDEAE8A5E6 已由用户核对；解压6.9G，已有dataset_properties.xlsx未覆盖。
- 正式开发输入（全部方法同一份）：standards/reference/silver_standard_1_brain_cortex.rds；standards/silver_standard_1-1/brain_cortex_artificial_uniform_distinct_rep1.rds；annot celltype、sampleID none，18类，reference 5162 cells、17538 genes。此为单个官方模拟开发场景rep1，不是独立生物学重复或独立测试。官方标准文件及其他rep未用于当前方法选择。
- Quickstart四法完成，非正式精度复现：NNLS JSD .144312101760078 / RMSE .04581719151923；RCTD .0638978453335944 / .0360881714828721；MuSiC .125183611352673 / .0408896836253771；cell2location .618528399135634 / .100640618974859（仅build/fit各10 epoch冒烟）。

## 2. 全部正式指标（官方metrics.R原样输出转录）
表头遵循官方字段，不把prc/roc另作不同定义。缺失资源填NA。

|ID|corr|RMSE|accuracy|balanced_accuracy|sensitivity|specificity|precision|F1|F2|prc|roc|jsd|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|A0 NNLS|0.88590480218425|0.057328512915101|0.826|0.871|0.936|0.806|0.472|0.628|0.782|0.883773162149672|0.948401048616641|0.133245047253274|
|RCTD|0.962958564332731|0.0317984243870578|0.932|0.958|0.996|0.92|0.697|0.82|0.917|0.986925332257578|0.996451485489356|0.0379653880755639|
|MuSiC|0.942900517169828|0.0438536541090883|0.736|0.838|0.986|0.69|0.371|0.539|0.74|0.956084264072843|0.983950376211828|0.103424376269623|
|A1|0.881906867090289|0.0583844496959912|0.834|0.876|0.937|0.815|0.484|0.638|0.789|0.881668971827594|0.948594912101726|0.134197967282197|
|A2|0.828629343937018|0.0681106554813056|0.827|0.849|0.883|0.816|0.471|0.614|0.752|0.814374290971838|0.914745166706641|0.180054171765437|
|A3a|0.878484647760342|0.0606271967221752|0.829|0.872|0.933|0.81|0.476|0.63|0.783|0.879827388175365|0.946972832613848|0.136591755030143|
|A3a_sub|0.874294303702812|0.0619221297209641|0.838|0.876|0.931|0.82|0.49|0.642|0.789|0.876905009192091|0.945719291150735|0.137714117506673|
|A3b|0.878578409255801|0.0607891193326572|0.836|0.876|0.934|0.818|0.488|0.641|0.79|0.880982432807573|0.949185145586251|0.136248696440192|
|A4|0.95328893515819|0.0364413123080693|0.888|0.931|0.994|0.868|0.583|0.735|0.871|0.976683250541496|0.992941651198893|0.0564689823032004|

## 3. 资源与失败记录
|方法|任务realtime秒|peak_rss GB|peak_vmem GB|CPU%|流程总耗时|trace|
|---|---:|---:|---:|---:|---|---|
|NNLS|63|6.3|7.6|1121.3|72s|nnls_s1_rep1_trace.tsv|
|RCTD|654|6.0|9.9|2359.7|662s|rctd_s1_rep1_trace.tsv|
|MuSiC retry|354|10.5|12.6|1213.0|6m04s|music_s1_rep1_retry_trace.tsv|
|A1–A4|NA|NA|NA|NA|NA|未测|
MuSiC初次执行3次尝试exit137（work/33/ffdec1c74292c024f9813b260364e8），进入music_prop后Rscript Killed。未获取OOM内核日志，内存压力推断获得后续10.5GB峰值和扩容成功支持，非内核确认。扩容后不改参数成功（2026-12-16 23:21，ec/a032cf）。原NNLS/RCTD在旧内存配置；线程不同，暂不作正式效率排名。RCTD脚本Runtime:10.41s疑似difftime单位误标，使用Nextflow realtime 654s。RSS为任务追踪值，不是已核实的整容器峰值。A4须计入参考构建、筛选、fitBulk与求解；不可只比NNLS求解时间。

## 4. 实验树与真实决策
- A0 原版NNLS：直接平均表达谱、全交集、逐spot nnls后归一化。
- A1 parent A0：spacexr 2.2.1原版get_de_genes、process_cell_type_info、restrict_counts；CELL_MIN=5, UMI_min=100, UMI_max=2e7, counts_MIN=10, fc_cutoff_reg=.75, gene_cutoff_reg=.0002, MIN_OBS=3。成功复现18类各自基因数量与回归基因并集2229（A3再次setequal验证）。只限制原版NNLS基因，不替换表达谱。JSD/RMSE未改善，F1略升。
- A2 parent A1：相同原版NNLS随机从全部交集抽2229，seed42。比A1差；只一个随机抽样，不能外推。停止单独调筛选阈值。
- A3a parent A0：用RCTD每细胞UMI归一化后平均的谱，17538基因；A3a_sub parent A1：同谱2229；A3b parent A3a_sub：create.RCTD+fitBulk后校正谱2229。构建用seed42/max_cores=1，CELL_MIN_INSTANCE=5。原谱17538×18，校正谱4269×18（fc_cutoff=.5,gene_cutoff=.000125），回归2229。fitBulk未调用choose_sigma_c或fitPixels；用目标表达数据无监督估计全局比例，未使用组成真值。各spot均使用原始sp$counts按基因对齐，非RCTD过滤后的spot集合。归一化未提高主要指标，校正对A3a_sub仅小幅改善。
- A4 parent A3b：唯一求解改动，普通NNLS初始化后5次预测均值倒数加权，未复刻RCTD的完整概率模型；是简化Poisson型IRLS/NNLS，已有机制启发。实际本地脚本run_A4.R从run_A3.R派生。核心（根据已执行聊天命令重建，未逐字校验本地脚本）：

```r
w <- nnls(B, y)$x
for (k in seq_len(5)) {
    mu <- as.vector(B %*% w)
    sw <- 1 / sqrt(pmax(mu, 1))
    w <- nnls(B * sw, y * sw)$x
}
stopifnot(all(is.finite(w)), sum(w) > 0)
w / sum(w)
```

B为RCTD校正矩阵的2229回归基因，y为空间spot原始计数，最后归一化，保持全部spot顺序及18列排序。五轮和下限1为助手提出的固定探索参数，不是RCTD默认值。
- A4门槛在评价前确定：JSD≤0.126583（比A0至少5%低）、RMSE≤0.057329。**PASS**；相对A0 JSD下降约57.62%、RMSE下降约36.44%；Corr .9533、F1 .735；仍弱于RCTD（JSD .037965、RMSE .031798、F1 .820）。A3b→A4支持加权求解在本配置下的收益。只有单个已见开发样本；没有速度、泛化、显著性或原创性结论。
- A4_simple parent A0：PLANNED，未运行。删除全部RCTD预处理，在原版NNLS全部交集和原版参考谱上直接加入同样五轮加权。优先比较A4/A0，若有信号再固定方案、统一资源条件、测端到端时间和内存，进行新开发样本及预先冻结的独立验证。不要把本样本称为独立测试。需要查近邻既有加权NNLS/Poisson/IRLS方法（包括MuSiC、RCTD、FlashDeconv等），找真正独立贡献，而不是仅改名。

## 5. 本地产物索引（未上传原文件）
- 官方基线：results/与deconv_proportions/中 metrics_<method>_brain_cortex_artificial_uniform_distinct_rep1 与 proportions_<method>_brain_cortex_artificial_uniform_distinct_rep1；根目录唯一trace/report/timeline保留。
- candidate_experiments/A1/{rctd_genes.txt,run_A1.R,proportions_A1.tsv,metrics_A1.tsv}
- candidate_experiments/A2/{random_genes.txt,run_A2.R,proportions_A2.tsv,metrics_A2.tsv}
- candidate_experiments/A3/{reference_profiles.rds,run_A3.R,proportions_A3a.tsv,proportions_A3a_sub.tsv,proportions_A3b.tsv,metrics_A3a.tsv,metrics_A3a_sub.tsv,metrics_A3b.tsv}
- candidate_experiments/A4/{run_A4.R,proportions_A4.tsv,metrics_A4.tsv}
- 预处理提取脚本之前通过Rscript stdin执行，不声称本地已另存文件；本记录保留配置和执行过程。明天必要时将本地原始脚本/日志/结果上传并核验，不重复已完成计算。

## 6. 明天唯一首要操作（用户今天无需运行）
A4-simple最简消融：在原版NNLS脚本副本插入与A4相同的5轮加权，使用现有sp_nnls镜像与同一开发样本；官方代码不覆盖。成功标志 A4 SIMPLE COMPLETED，报错贴完整日志。随后用sp_eval原版metrics.R评价。接续助手可给这一条PowerShell块：

```powershell
@'
dir.create("candidate_experiments/A4_simple", recursive=TRUE, showWarnings=FALSE)
src <- readLines("subworkflows/deconvolution/nnls/script_nf.R", warn=FALSE)
i <- grep("x <- nnls(basis_matrix, each_spot)$x", src, fixed=TRUE)
stopifnot(length(i) == 1)
src <- append(src, c(
    "for (k in seq_len(5)) {",
    "    mu <- as.vector(basis_matrix %*% x)",
    "    sw <- 1 / sqrt(pmax(mu, 1))",
    "    x <- nnls(basis_matrix * sw, each_spot * sw)$x",
    "}"
), after=i)
script <- "candidate_experiments/A4_simple/run_A4_simple.R"
writeLines(src, script)
status <- system2("Rscript", c(script,
    "--sc_input", "standards/reference/silver_standard_1_brain_cortex.rds",
    "--sp_input", "standards/silver_standard_1-1/brain_cortex_artificial_uniform_distinct_rep1.rds",
    "--annot", "celltype",
    "--output", "candidate_experiments/A4_simple/proportions_A4_simple.tsv"))
stopifnot(status == 0)
cat("A4 SIMPLE COMPLETED\n")
'@ | docker run --rm -i --mount "type=bind,source=D:\paper\spotless-benchmark,target=/benchmark" --workdir /benchmark --entrypoint Rscript csangara/sp_nnls:latest -
```

研究策略：先确认加权本身的贡献，再讨论速度和创新。今天已经有真实积极信号，停止操作休息。明天不要从Quickstart、下载数据或A1重新开始。
