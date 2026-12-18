# PR-NNLS 方法论文中文初稿 v1（2026-12-18）

题目：泊松方差重加权非负最小二乘：一种准确且轻量的空间转录组细胞类型反卷积方法
（PR-NNLS = 内部代号 A5-A；“仅重加权” = A4_simple；“NNLS+稀疏化” = A0-T）

## 目录
- `main.pdf` 编译成品（20页）；`main.log`/`main.blg` 实际编译日志
- `main.tex` 正文（ctexart，XeLaTeX）；`references.bib` 参考文献（37条，均经PubMed/Crossref核对DOI与页码）
- `figures/` 图1–4与图S1，各有PDF（排版用）、SVG（可编辑矢量，文字未转曲）与PNG预览
- `tables/` 由脚本从原始TSV生成的LaTeX表格
- `data/` 原始TSV副本（与 `../records/` 一致）、开发阶段日志转录表、复算结果 `numbers.json` 与 `derived_*.tsv`
- `scripts/analyze.py`（复算全部数字）、`make_figures.py`（全部图）、`make_tables.py`（全部表）
- `CLAIM_EVIDENCE_MAP.tsv`、`MISSING_EVIDENCE.md`、`MANUSCRIPT_REVIEW.md`

## 重新生成图表
```
python scripts/analyze.py
python scripts/make_figures.py
python scripts/make_tables.py
```
依赖：Python 3.11、numpy、pandas、matplotlib 3.x。

## 编译
Windows 已装 TeX Live/MiKTeX 时：
```
xelatex main
bibtex main
xelatex main
xelatex main
```
或使用 Tectonic 0.17（本稿实际编译方式）：`tectonic -X compile main.tex`，生成 `main.pdf`。文档类使用 `fontset=windows`（宋体/黑体），在 macOS/Linux 上请改为 `fontset=fandol` 或对应字体集。
