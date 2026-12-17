# Claude 写作任务书｜Spotless A5-A 主线论文（2026-12-17）
用户最新决定：暂停 Claude 独立创新，直接撰写主线方法论文。优先完整初稿，不等待新实验，不重启历史研究。本任务书优先于 DUAL_TRACK_HANDOFF.md 中的创新安排。main 已归档42条指标和35条Nextflow trace；创新分支保持原状。论文采用独立新目录，保留所有历史稿件和科研原件。

## 任务
你是空间转录组方法论文的学术写作、绘图及排版负责人。基于已有真实实验撰写一篇完整的独立 SCI 方法论文，不是硕士论文改写或新增章节，也不是科研项目报告。普通SCI水准为工作量参考，不承诺发表或分区。暂定题名 Efficient Spatial Transcriptomic Deconvolution via Iteratively Reweighted Non-negative Least Squares；中文：基于迭代重加权非负最小二乘的高效空间转录组反卷积方法。A5-A为内部实验代号，正式名称可提出建议但不宣称新颖性由改名成立。默认先交中文完整稿，保留英文术语及题名，后续作者审阅后英文投稿；若作者另有语言要求以作者为准。

## 必读资料
1. https://github.com/Hisery123/st-deconvolution-research （main，主证据源）
   - AGENTS.md、PROJECT_STATE.md 顶部、RESEARCH_SKILL_V2.0.md
   - ACADEMIC_WRITING_AND_CONTRIBUTION_STANDARD.md（核心写作规范）
   - MASTER_THESIS_WRITING_BLUEPRINT_20261127.md、THESIS_REVISION_HANDOFF_20261129.md、master_thesis/final_integration_20261208/DAY_END_HANDOFF.md；已归档的 master_thesis/final_integration_20261208/master_thesis_v4_final_20261208.zip 供学术表达、图表与TeX参考；不覆盖、不照搬学位论文格式。
   - RESEARCH_JOURNAL/2026-12-17_spotless_heldout_checkpoint.md、2026-12-17_spotless_A5_dual_track.md、2026-12-17_spotless_A4_checkpoint.md（同目录）。
   - Spotless-lightweight/records/2026-12-17_heldout_v1/ 下 six_methods_metrics.tsv、six_methods_medians.tsv、five_methods_runtimes.tsv；Spotless-lightweight/records/2026-12-17_development_metrics_transcribed.tsv。日记为导航和日志转录，原始TSV优先。实际R/Python/NF完整本地文件、逐spot预测、NLSDeconv计时日志未全部同步，缺件单列，不捏造。
2. https://github.com/Hisery123/st-clustering-research ：读 AGENTS.md、PROJECT_STATE.md、ACADEMIC_WRITING_AND_CONTRIBUTION_STANDARD.md 及最新稿件和绘图入口，借鉴专业叙事和可编辑图风格。
3. https://github.com/Hisery123/AWCST-incremental-research ：读 AGENTS.md、PROJECT_STATE.md，借鉴科研审查、方法归属和证据管理，不重启实验。
以上第二、三仓及历史CTW-RF/CARR-lite/CellCharter只为写作、理论和图表参考，不能把它们的旧成绩拼接成A5-A的实验。实际读取官方Spotless及近邻论文/代码，核实 DOI、作者、年份和结论；没有访问原文不得假称已读。原作者贡献归属明确。

## 科学主线
空间转录组细胞组成估计的准确性与计算成本权衡；以成熟NNLS为母体，在原参考谱/交集基因上以非负最小二乘初始化，固定五轮预测均值重加权：mu=B x，w=1/sqrt(max(mu,1))，每轮求 min_{x>=0} ||diag(w)(y-Bx)||²，最终 x/sum(x)；低于0.02的比例清零再归一化。权重依赖预测而非真值；无神经网络、空间邻域或训练模块。以实际源码核对细节，不将Poisson型权重说成严格最大似然求解，不宣称重加权或阈值本身首创。A0/A0-T/A4_simple/A5-A为核心消融，开发与留出区分。
主证据：6方法（A5-A、NNLS、RCTD、SpatialDWLS、MuSiC、NLSDeconv-SLS）×7留出模拟场景。A5-A的JSD、RMSE中位数 .054959279/.063084028，在六法最低；相比NNLS配对JSD/RMSE相对降幅中位数57.85%/41.58%，F1绝对提升中位数.182；JSD每场景前3（第一2/7）。SpatialDWLS F1中位数.890高于A5-A .787。35条统一预算单次Nextflow任务trace：A5相对RCTD、SpatialDWLS、MuSiC配对加速中位数10.00/5.79/3.73倍，慢于NNLS（耗时中位数+51.35%），不是总耗时比。NLSDeconv SLS而非NLS，环境与原作者不同且有警告，时间不混入Nextflow比较。Corr有四个NA，不能填0；七个场景不是七个独立供体，不宣称显著性或全面SOTA。真实空间数据应用、复测、来源和对齐最终审计未完成；先写现有证据，不假设成功。重新计算原始TSV确认正文及图值，不照抄聊天或日记的四舍五入。

## 写作与作图
沿用毕业论文核心原则：内部严审、正式积极学术表达。科学问题→前作不足→实际策略→证据→适用范围。正文不是实验代号/终端/Git历史；结果小节从主要发现展开，解释性能权衡，不只罗列数字。拟结构：摘要、关键词、Introduction、Materials and Methods、Results、Discussion、Conclusion、Data and Code Availability、References、Supplementary Materials。引言重点是精度/成本，不把稀有细胞保护或超大规模Visium HD设为已证实结论；局限自然置于讨论。参考文献逐条核验，未知作者信息和致谢不编造。
图1：清晰可编辑的算法框架（参考毕业论文图风格，非原图复制）；图2：六方法七场景JSD/RMSE（点图/热图/配对图等），包含全部场景；图3：核心消融和假阳性诊断，依现有可追溯数据；图4：准确性-效率权衡、配对速度及内存（5方法，同口径）。实际空间比例图仅在真实预测与坐标可用时制作，否则单列待补，不生成伪预测。数据图来自真实TSV及可重复脚本；优先SVG/PDF、Matplotlib、可编辑流程图，避免生成式图像、装饰性配图、无数据误差条或星号。统一配色、术语、单位及图注，正式稿不夹内部审计清单。
先建立证据映射和图表设计，再直接撰写完整正文、生成图和编译；不要只交提纲，不因缺少非关键材料停止写作。缺失核心证据用内部待补清单标明，成稿对应结论收窄。不得新增训练、修改评估、选择测试结果优化算法；允许对现有结果做描述性复算和绘图。新的补实验提最小需求，由作者决定，Windows本人执行。

## 交付与验收
独立目录 Spotless-lightweight/manuscript_v1/（建议，勿覆盖历史），交付 main.tex、references.bib、各图源和PDF/SVG、plot脚本、编译README、CLAIM_EVIDENCE_MAP.tsv（结论-原始来源-单位-限制）、MISSING_EVIDENCE.md（必要缺口/建议最小补充）、MANUSCRIPT_REVIEW.md（自审）、完整ZIP、实际编译PDF（环境允许才标成功）。稿件应是可人工逐页审阅的完整初稿；检查参考文献、图表数字、公式、交叉引用、排版与真实编译日志。若不能编译，如实交付源码和命令，不造PDF。默认仅在新目录/独立写作分支提交，不动原始数据或创新分支，不擅自合并。公开仓库仅保存获准公开材料，不写入个人敏感信息或受限原始数据。作者保留署名、投稿、数据公开和最终结论决定；按目标期刊要求披露AI辅助。
