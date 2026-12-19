# 2026-12-19 日终科研检查点｜PR-NNLS 本地恢复及 Gold standard 输入定位

状态：**READ-ONLY INVENTORY COMPLETED IN PART；NEW EXPERIMENTS NOT RUN**。用户明确决定今日停止、明日继续。第四篇 PR-NNLS（内部 A5-A）优先保障学位论文独立方法贡献，其次争取 SCI；不承诺毕业或发表。先读本日记录与 [12-18完整补实验清单](../Spotless-lightweight/PR_NNLS_EXPERIMENT_QUEUE_20261218.md)。2026-12-18的42行留出指标、35行trace与初稿不重复运行或覆盖。

## 1. 今日已核实的事实（用户 Windows/WSL 原始终端输出）
- 实验实际目录：Windows `D:\paper\spotless-benchmark`，WSL `/mnt/d/paper/spotless-benchmark`。`git rev-parse HEAD` 返回 **a7a606695906147881661d5b0c77b8e098258824**（本地 Spotless 上游工作目录版本，非本科研仓库的提交）。
- WSL 有 localhost 代理未镜像/NAT 的提示，但所有成功的本地只读盘点均正常返回；未调整代理、环境或依赖。首次 Bash for 循环因 PowerShell 引号传递失败，后用 `head -n 999` 成功读出脚本，不是算法失败。
- 三个脚本完整内容已在本轮用户终端输出中核对：`candidate_experiments/efficiency_pilot_v1/run_A5_A.R`（2428 B）、`candidate_experiments/A4_simple/run_A4_simple.R`（2159 B）、`subworkflows/deconvolution/nnls/script_nf.R`（2062 B）。**脚本实际文件哈希、完整原始文件同步仍待做**，不能用上游 Git HEAD 代替未跟踪候选脚本的版本。
- 三法共同：Seurat RNA assay，按 `par$annot` SplitObject 后 `GetAssayData` 默认数据逐基因 rowMeans 形成参考谱 B；空间对象如非 Seurat 取 `$counts`，否则 get counts；取交集基因；逐spot `nnls(B,y)$x`，归一化；清理/排序细胞类型名；写TSV不保存行名。原 NNLS 无额外处理；A4_simple在初值后五次 `mu=B%*%x; sw=1/sqrt(pmax(mu,1)); x=nnls(B*sw,y*sw)$x`；PR-NNLS与 A4_simple 相同，再检查有限性和非负，比例严格小于0.02置0，保证正行和后再归一化。与冻结初稿配置吻合。没有更改算法或阈值。
- 风险（尚未证实错误）：参考 GetAssayData 默认 slot/数值尺度与空间 counts 是否匹配；输出不带 spot ID、细胞类型清理是否冲突，评价按 ID/行列正确匹配及来源拆分仍须核查。注意 2% 阈值可误杀少量真实低丰度细胞；五轮并不等于已证明收敛。
- 已有 `candidate_experiments/heldout_v1` 实际存在，包含七个 rep2 目录 s1_2、s2_4、s3_7、s4_1、s5_4、s6_8、s7_9，六方法指标 TSV、五方法 trace TSV、中位数 TSV、NLSDeconv及强基线状态 CSV。s1_2_rep2内存在 A5_A.tsv、NNLS.tsv、对应metrics、pilot.nf、trace/report/timeline及music/rctd/spatialdwls/nlsdeconv目录。其他逐spot输出文件尚未逐一核对。不重跑这42次。
- `standards.tar.gz` 已存在（6856578145 B约6.86 GB），`standards` 已解压；不用再下载。顶层含众多 Silver 场景、reference、三个 Gold 目录。实际列出的 Gold RDS 15份：`gold_standard_1/Eng2019_cortex_svz_fov0..6.rds`（7）、`gold_standard_2/Eng2019_ob_fov0..6.rds`（7）、`gold_standard_3/Wang2018_visp_rep0410.rds`（1）；对应图像存在。reference 中有 `gold_standard_1.rds`、`gold_standard_2.rds`、`gold_standard_3_12celltypes.rds`、`gold_standard_3_19celltypes.rds`、`gold_standard_reference_metric.rds`。15文件不代表15独立供体。Gold 是真实成像空间来源的注释聚合比例评价，具体真值字段/聚合及生物学单位待实际读取官方脚本和数据确认；不是原生Visium比例真值。
- 官方 `scripts/1a_run_gold_standard.txt` 运行配置已读；`standards/standard.config` 设 `file_type=rds`、`annot=celltype`、默认 `sampleID=none`；Gold 3 匹配方案默认12类型 reference、`sampleID=donor`（实际匹配需要核查）。官方 Gold 的 seqFISH/STARmap 预处理及评价脚本、liver/melanoma Visium 配置已定位，尚未读取其完整内容。
- 已读旧 `candidate_experiments/heldout_v1/s1_2_rep2/pilot.nf`：Nextflow DSL2、`csangara/sp_nnls:latest`、cpus4、maxForks1、四个线程变量=1、NNLS/A5_A同一输入。官方 `subworkflows/evaluation/evaluate_methods.nf` 使用 `csangara/sp_eval:latest`，调用 `subworkflows/evaluation/metrics.R`。实际 metrics.R 内容和 Gold 专用评价/标签重映射尚待核对；今日未执行任何 Docker 或 RDS 读取命令。

## 2. 状态和优先队列
| 任务 | 今日状态 |
|---|---|
| P0-1 本地版本、核心R脚本、历史产物目录定位 | 用户日志已证实；P0-1 PARTIAL，脚本哈希/完整材料归档未完成 |
| P0-2 参考与目标来源、表达尺度、ID及评价审计 | PARTIAL，风险定位而非已解决 |
| P1-1 Gold 定量 | 数据文件定位完成；预定 Gold1 FOV0 先小试（并非按结果筛选）；任何新预测与指标均未产生 |
| P1-2 Visium 空间图 | PLANNED；只定位官方案例脚本，未运行 |
| P2 独立/补充消融、权重特异性对照 | PLANNED，复用历史开发消融和已有 NNLS/A5 输出，不声称未做过任何消融 |
| P3 参数敏感性及新未见验证 | PLANNED |
| P4 效率复测与规模 | PLANNED |
| P5 最接近既有方法原创性审查与条件基线 | PLANNED；IRLS非首创 |
| P6 新稿 | PLANNED；保留v1 |

既有六法结果与负例、速度失败目标、相关性NA全部保留；不因Gold表现弱而删结果、不用已见rep2调参后再称独立测试。创新支线仍暂停，旧CTW/CARR/毕业论文不改。今日未生成任何新结果、未改变本地文件；原始数据继续留在用户电脑，不上传受限资料。

## 3. 2026-12-20 接续的唯一动作（NOT RUN）
直接从今日最后已给用户、尚无任何执行回执的命令开始。**无须重复今天的目录盘点，也不需要重新下载数据。** Windows PowerShell整段粘贴，使用已知NNLS Docker镜像且只读挂载本地仓库；不训练、不写预测、不自动拉镜像。预期显示 reference 维度/类型/metadata 字段、默认表达与counts一致性、空间对象class及结构。失败请贴完整输出，若未能读取镜像先检查本地Docker，不擅自安装。

```powershell
@'
library(Seurat)
ref <- readRDS("standards/reference/gold_standard_1.rds")
sp <- readRDS("standards/gold_standard_1/Eng2019_cortex_svz_fov0.rds")
DefaultAssay(ref) <- "RNA"
cat("=== Reference ===\n")
print(dim(ref))
print(table(ref$celltype))
print(colnames(ref@meta.data))
a <- GetAssayData(ref)
b <- GetAssayData(ref, slot="counts")
cat("Default expression identical to counts:", identical(a,b), "\n")
cat("=== Spatial data ===\n")
print(class(sp))
str(sp, max.level=1, vec.len=3)
'@ | wsl.exe -- bash -lc 'cd /mnt/d/paper/spotless-benchmark && docker run --rm --pull=never -i --entrypoint Rscript -v /mnt/d/paper/spotless-benchmark:/repo:ro -w /repo csangara/sp_nnls:latest -'
```

这仅是最低预检，`identical(a,b)` alone 不足以确定表达尺度或独立性；检查实值、层、spot IDs及官方Gold预处理/评价后，针对明确阻断最小化处理。确认输入与评价能公平匹配后，使用新目录、冻结方法、相同参考/共同输入/线程，先 Gold1 FOV0 NNLS vs PR-NNLS 冒烟定量；无论正负都记录。以后根据任务清单按实际预算扩大至Gold强基线、其余FOV及其他真实来源，非仅凭一个FOV得普适结论。  
