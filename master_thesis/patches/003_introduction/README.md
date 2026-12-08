# 003 绪论1.1–1.3修订（待作者确认、集中编译）
范围：V3.0 PDF第12–14页截图，另读取完整第一章以保留1.3跨页内容；1.4与图1.1保持原样，后续再审。未更改目录或其他章节。
- ch1_introduction.tex → chapters/ch1_introduction.tex，基准blob e48cb10451fc19367af8db62b363aebae46e1c13（原CRLF）；修订blob 3a29360151be03e3082a17a3138559dff437273e（CRLF）。
- sangaram2024spotless.bib：新增单条参考文献，追加到 refs/thesis.bib，不能覆盖完整文献库。原库SHA256 6cb5583ddfb66b3e79a7ce5a5e7e7debb4f756055310548d45417e327862433f；新key sangaram2024spotless；追加前检查未重复。
- 003_introduction.patch（blob 5fb73688420b5699fc491a202ba6d0d6f8299852）包含章节及BibTeX增量；章节部分为零上下文hunk并保留CRLF，若直接用git apply需 --unidiff-zero。优先使用完整TeX替换及BibTeX追加，勿重复应用。已从远端完整替换文件逆向重建原章节，原Git blob与V3实际文件一致；补丁正向新增行与远端替换文件相符；标签及既有引用键均保留，1.4逐字一致。未实际运行git apply或编译。
- 已核查原文/出版页：Li等2022 https://doi.org/10.1038/s41592-022-01480-9；Li等2023 https://doi.org/10.1038/s41467-023-37168-7 （18方法、50数据集及不同评价条件）；Tu等2023 https://doi.org/10.1093/bioinformatics/btac825（EnDecon共享权重、加权中位数）；Sang-aram等2024正式版 https://doi.org/10.7554/eLife.88431.3（eLife 12:RP88431，11方法、稀有/高丰度条件）；Varrone等2024 https://doi.org/10.1038/s41588-023-01588-4（CellCharter）。保留其余既有引用，未逐篇重新核对全部文献。新增Spotless作为已有稀有细胞评价工作，避免将稀有细胞评价本身包装为原创。未作系统创新性穷尽检索，不据此宣称首创。
- 绪论扩展具体方法及研究现状，避免无证据地说“研究仍较少”“主要由高丰度决定”等；1.3与摘要同步限制CARR局部约束、保留检测和定量差异，明确CellCharter现有方法评价及DLPFC分析条件。所有图表、实验数据、已有引用键未修改。原始结果核查仅依据V3正文，未重跑实验。
- 最终统一编译时必须运行 bibtex8 --8bit main 更新新增引文，并继续XeLaTeX至引用稳定；后续修改若涉及同一章节或文献库，基于本轮累计结果。
