# 论文精修补丁归档

每轮一个独立目录，按 001、002、003 顺序累计，保留历史版本。每个目录保存完整替换文件与 unified diff（如适用），以及必要素材或素材来源说明。未验收的提案可提前归档，但不等于作者本地已经应用或已编译。以 revisions/ 对应记录和 THESIS_PROJECT_STATE.md 为准。作者确认后记录实际使用版本与验证结果，不覆盖历史基准 ZIP。

001_frontmatter_cover：封面、声明与授权书，作者报告已解压，未核验；最终集中编译验收。中文摘要另批修改。

## 累计补丁规则（2026-12-08）
以 V3.0 原始 ZIP 为唯一初始基准，按编号依次恢复已确认的修改。同一相对路径的后续补丁须基于前序修改结果；记录输入/输出哈希及依赖。保留完整替换文件以便复核，不将替换文件和同一轮 diff 重复应用。提案、作者确认及最终编译验收是不同状态。日常仅归档；全文完成后从干净副本汇总成独立 V4 候选，再集中编译。素材尚未同步时必须记录并在最终包中补齐。

- [002_abstract](002_abstract/README.md)：中英文摘要，完整替换文件及diff，已静态核验。
- [003_introduction](003_introduction/README.md)：绪论1.1–1.3，完整章节、diff、新增Spotless文献条目（追加到 refs/thesis.bib）。已静态核验；1.4、图1.1尚未改动。

## 合并排除项（2026-12-08）
`002_abstract/` 当前大幅压缩摘要的历史提案未获作者认可，禁止纳入最终汇总。后续仅格式与表达精修版本另存并明确取代关系。003绪论扩写和新增引用方案取消。不得以旧提案为后续摘要底稿；使用V3原文。以最新状态文件和修订日志为准。

## 最新合并索引（2026-12-08）
001_frontmatter_cover：保留，待最终编译验收；两张PNG依赖待补齐。
002_abstract：旧压缩稿，禁止应用。
002b_abstract_style：唯一有效的摘要候选修订，直接基于V3原摘要；完整TeX与diff二选一，不重复应用。
003_intro_style：原PDF第12–14页最小标点修订，基于V3原绪论；后续对同章编辑须继承此改动。
全局章标题间距待单独处理，未产生补丁。以上均不代表已经完成最终编译。

004_intro_foundations_style：继承003后的ch1，另修改原始ch2表2.2列格式及两个Visium防拆字。按顺序应用，换行归一化后核对原文锚点，最终集中编译验收。


005：仅审查记录，无补丁。006_ctwrf_results_style：ch3图3.2显示参数补丁，以V3原始ch3为基准；未来图3.1替换须继承本轮修改。原数据不变，未编译。

007_ctwrf_conclusion_style：继承006，ch3第363、372行两处措辞替换，图表及数据不变。未编译。旧003_introduction（含新增文献）与002_abstract均为明确排除项；仅用003_intro_style及002b_abstract_style。

008_carr_methods_style：ch4两处最小措辞修改，直接基于原V3 ch4，后续同章修改须继承；未编译。图4.1待单独整合。


008b_carr_framework：继承008，替换图4.1调用及图注，依赖 figures/carrlite_framework.pdf（已收到、未上传GitHub），最终须补齐，未编译。

009_carr_results_style：继承008、008b，ch4图4.3图注、图4.4显示参数和小结措辞；数据不变，未编译。

010_cellcharter_methods_style：基于原V3 ch5_cellcharter及ch5_part_methods，五行最小修改；零上下文diff需核对哈希并用git apply --unidiff-zero，已在原稿副本检查应用。图5.1后续替换须继承本轮修订，尚未编译。

011_cellcharter_results_style：继承010，三份ch5文件四处局部文字修改，原数据不变；按顺序核对原文后应用，未编译。最终检查原第64页孤行是否消除。

012_final_review：继承010、011，替换图5.1调用/图注，调整表6.1对齐。最终合并只使用 [MERGE_MANIFEST.json](../final_integration_20261208/MERGE_MANIFEST.json) 白名单；图3.1最终PDF及调用补丁尚缺，未编译。
