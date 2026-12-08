# 002 中英文摘要修订（待作者确认、集中编译）
范围：V3.0 PDF 第4–7页，作者两次提供的截图；源文件 chapters/abstract_cn.tex、chapters/abstract_en.tex，未受001影响。读项目总控、自然化润色Skill及原始两篇参考论文摘要（A中文2页英文2页；B中文1页英文2页），本轮不改全局字体、行距或关键词。
完整替换文件与补丁：
- abstract_cn.tex → chapters/abstract_cn.tex；基准 Git blob 9f453336c8a4bbb278f997ca6936453e84e45d3e；修订 719475600ed71cc51c9e478046db24f3d4f8307b。
- abstract_en.tex → chapters/abstract_en.tex；基准 Git blob 3ba0c89275e6efa77ab557089d7d2a76e7c06feb；修订 532fbe4c262795affb002e0adb4534b9cd4a6fd4。
- 002_abstract.patch（blob b772b3807279930a71686b7b3ba2e06a098be7dc）。远端读取验证：由删除行重建原文，Git blob 与实际V3基准一致；增加行与完整替换文件一致。完整替换和diff择一应用，不重复。
中文目标一页、英文允许两页，实际分页待最终编译。核心数值保留；CARR局部约束仅针对指定少数目标类型，明确MERFISH同一动物及singleton定义、平均AUPRC；DLPFC ARI 0.305→0.408明确参考类别数条件，非乳腺癌结果。权重保持不变，真实切片仅预测梯度。未重跑实验；核对的是V3结果段落及表格，不等于重新审计CSV；AP/AUPRC计算口径仍待方法/代码核查。未执行编译。
