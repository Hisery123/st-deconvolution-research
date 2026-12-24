# PR-NNLS 方法论文 V2（英文完整稿，2026-12-25）

题目：PR-NNLS: Poisson-type reweighted non-negative least squares for efficient cell-type deconvolution of spatial transcriptomics

`main.pdf` 为成品（23 页），`main.tex` 为正文，`references.bib` 为文献。V1（`../manuscript_v1/`）未改动。算法和原始结果未改动，本稿没有新增反卷积实验。作者、单位、基金、利益声明为占位，由作者填写。

## 目录
- `figures/`：图 1–7、图 S1–S2，各有 PDF、SVG、PNG。图 1a 是示意图，其余由数据生成
- `tables/`：由脚本生成的表格行
- `data/`：从 `../records/2026-12-24_complete_experiments/` 重算的汇总数据；`data/external/` 是标准 Visium 条形码阵列坐标（取自 Bioconductor 包 SpatialFeatureExperiment）
- `scripts/`：全部统计、绘图、制表和核对脚本

## 重新生成
```
python scripts/analyze.py          # 汇总指标、计时、归档文件核对
python scripts/liver_audit.py      # 肝脏 AUPRC 重算、位点顺序检查、分区均值
python scripts/convergence.py      # 迭代间差异、空预测行、每位点类型数
python scripts/make_figures.py     # 可加图名只画一张，如 fig2
python scripts/make_tables.py
python scripts/check_numbers.py    # 核对正文中的主要数字
tectonic -X compile main.tex
```
依赖：Python 3.11、numpy、pandas、matplotlib；图中字体为 Arial。

## 名称对照
PR-NNLS = A5_A；仅重加权 = A4_simple；仅阈值 = A0_T；反平方权重 = DWLS_style（只改权重指数，不是 DWLS 原方法）。

## 核对结果
- 清单中的 527 个文件全部存在且哈希一致。其中 516 个只在统一或还原换行符（CRLF/LF）后一致，内容没有差别。
- 肝脏 AUPRC 用 Python 独立重算，与归档值相差不超过 1e-4。按条形码坐标检查，每张切片每种方法的相邻位点差异都小于 200 次行随机打乱的结果，支持预测行与位点注释顺序一致（间接证据）。
- **更正**：`RESEARCH_JOURNAL/2026-12-24_pr_nnls_experiment_checkpoint.md` 写反平方权重的 JSD 中位数为 0.060393，按 7 个场景重算应为 0.0756（0.060393 是排第三的值）。配对胜负数不受影响。论文用重算值。
- SpatialDWLS 在 4 个留出场景有全零预测行（小脑单核 186/692，皮层 5，海马 6，SCC 12），这正是 4 个相关系数为 NA 的原因。论文已写明。

## 尚未核实或缺少的证据
1. 皮层与黑色素瘤参考对象的默认表达层是否为原始计数：上游对象在外部，公开脚本看不出来。其余参考按公开预处理脚本为原始计数，未直接打开数据对象确认。
2. 肝脏失败归因于平台差异是推断，没有做平台校正或全细胞参考的对照实验。
3. 归档中没有模拟数据的逐位点真值，因此没有画模拟数据的真值空间图。
4. 没有运行 CSsingle、SpaCoDA、cell2location、CARD；对 CSsingle、SpaCoDA、FlashDeconv 的描述依据其摘要。
5. 计时主机的 CPU 型号未记录，投稿前宜补上。
6. 开发阶段的低比例假阳性统计（2,497/2,569）和少突胶质细胞检出数（22→20→18）来自 V1 的日志转录表，没有原始预测可复算。
