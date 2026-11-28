# 本批新图说明
本目录4张新增SVG是直接使用2026-11-28上传的原始CSV数据在GitHub归档时重新构建的**可编辑数据视图**。它们与先前本地Matplotlib产生的四张SVG/PDF/PNG原图不是同一个文件；具体图形布局可以在Claude排版时调整，数据源与组均值须按原始CSV复核。没有生成式图片参与数据作图。

- CTW权重图：`scenario=balanced_celltype / cell_uniform`, `pool=full6`, `fusion_method=CTW_SoftOpt`，显示基础方法在细胞类型层面的冻结权重。
- DLPFC权重图：`fusion=CTW_SoftOpt` 的三个NNLS变体、7个细胞类型；表格含合成检查集CTW_SoftOpt / GlobalStacking JSD和matrix_RMSE。**不是12张真实DLPFC切片的误差。**
- CARR 两图：对每个 `held_out_base` 将4档depth取算术平均；比较`Original_RCTD`/`Original_CARD`与`HGBC_a30`。AUPRC delta是 `HGBC_a30 - Original`；13个base为13种设计条件，不是13个独立供体。
- 以上图形是分析辅助；论文最终统计单元、指标计算规则和原始结果必须以原始代码/CSV为准。
