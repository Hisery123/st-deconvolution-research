# 初稿自审（manuscript_v1，2026-12-18）

## 已核对
- **数字**：正文、摘要、表1、表S2–S3中的全部定量值由 `scripts/analyze.py` / `make_tables.py` 从原始TSV复算，与任务书给出的 .054959279 / .063084028 / 57.85% / 41.58% / +.182 / 10.00 / 5.79 / 3.73 / +51.35% 完全一致。表1、表S2、表S3由脚本直接生成，没有手抄数字。
- **文献**：35条期刊文献的作者、年份、卷期、页码与DOI经PubMed（esummary）或Crossref逐条核对；2本专著（Lawson & Hanson 1974；McCullagh & Nelder 1989）为标准书目，未经数据库核对。正文中所有 `\cite` 均存在于 `references.bib`，bib中无未引用条目。
- **交叉引用**：所有 `\ref` 均有对应 `\label`。
- **方法描述**：与Spotless官方 `nnls/script_nf.R`（commit a7a6066）和科研日记中回传的A5-A核心代码一致；评价指标定义依据官方 `metrics.R`（JSD逐位点平均、RMSE逐位点平均、存在性判断先四舍五入到两位小数）。
- **诚信边界**：未声称首创重加权或阈值化；未作显著性检验；七个场景写明非独立供体；SpatialDWLS的4个NA保留为NA；NLSDeconv不进入效率排名；NNLS耗时增幅超出早期30%目标、黑色素瘤场景内存更高、F1不如SpatialDWLS、AUROC/AUPRC不如RCTD、开发阶段RCTD更优、稀有细胞检出下降，均在正文中写明。

## 编译（2026-12-19）
- Tectonic 0.17.0（官方发布版，安装于 D:\tools\tectonic）编译成功：`tectonic -X compile main.tex`，XeTeX + BibTeX（unsrtnat）自动多遍运行，生成 `main.pdf`（20页）。实际日志见 `main.log`、`main.blg`。
- 最终日志：无未定义引用/引文、无 Overfull/Underfull 警告。仅剩两类无害提示：Fontconfig 默认配置缺失（Windows 下 Tectonic 常见），以及 `algorithm.sty` 第11行的非UTF-8字符（宏包自身注释）。
- 修复内容：结果章节改为“主结果（留出比较）→机制（消融）→诊断→存在性判断→效率”的顺序，图号随之与文件名一致（图2留出精度、图3消融诊断）；URL 断行（xurl）；补充表S4缩小字号后单页容纳；命题改为正体；取消误导性的章节页眉，改为页码页脚；补充材料图S1与表格位置调整，消除空白页。

## 理论推导与实际实现核对
| 论文表述 | 实际代码（科研日记回传，官方 script_nf.R 副本） | 结论 |
|---|---|---|
| 初值为普通NNLS，式(1) | `x <- nnls(basis_matrix, each_spot)$x` | 一致 |
| 权重 w_g = 1/sqrt(max(mu_g,1))，平方残差权重 1/max(mu,1) | `mu <- B %*% x; sw <- 1/sqrt(pmax(mu,1))` | 一致 |
| 加权NNLS，按基因逐行缩放 | `nnls(basis_matrix * sw, each_spot * sw)`；R 中矩阵乘长度为G的向量按列循环，即第g行乘sw[g] | 一致 |
| 固定 T=5，无收敛判据 | `for (k in seq_len(5))` | 一致 |
| 归一化 x/sum(x) | 原脚本保留 `x/sum(x)` | 一致 |
| 稀疏化 p<0.02 置零后行归一化 | `deconv_matrix[deconv_matrix < 0.02] <- 0; ... / rowSums` 及有限、非负、行和>0断言 | 一致（严格小于，与式(4)的“≥τ保留”一致） |
| 参考谱为细胞类型平均表达 | `GetAssayData(seurat_ct) %>% rowMeans`（默认数据槽） | 一致；**待核**：各参考 RDS 的默认数据槽是否为原始计数。若为归一化值，B 与计数尺度不对应，权重下限1的作用和命题1的解释都只是近似。正文已标注。 |
| 空间数据为原始计数 | `spatial_data$counts` | 一致 |
| 命题1（不动点满足约束泊松MLE的KKT条件） | 推导依赖 μ*≥1、迭代到不动点；实际固定5轮未检验收敛 | 推导本身成立；实现只是近似，正文已说明 |

注意：上表代码来自科研日记中用户回传的片段，完整本地脚本 `run_A5_A.R` 尚未同步，属于待核对材料。

## 作者重点审阅建议
1. 题目与方法名“PR-NNLS”是否采用。
2. 命题1（不动点 ↔ 泊松最大似然KKT）的表述与证明是否符合作者理解；正文已说明固定5轮与权重下限使其只是近似。
3. 表1（场景表）中的物种信息已删除；参考谱数据槽是否为原始计数需核对，需要对照Spotless原文补充。
4. 讨论第3段关于NLSDeconv的措辞（环境差异）是否足够审慎。
5. 是否在投稿前补做 MISSING_EVIDENCE.md 中A类实验（真实数据、未见场景、敏感性、重复计时）。
