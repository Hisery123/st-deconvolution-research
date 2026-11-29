# 硕士论文 V2 统一修订与补充材料交接（2026-11-29，人工通读阶段中途检查点）

## 0. Claude 接手顺序与边界
- 本页是 2026-11-29 当前修订意见和待整合资料的统一入口，和 [11月28日证据总索引](THESIS_EVIDENCE_INDEX_20261128.md)、[学术写作标准](ACADEMIC_WRITING_AND_CONTRIBUTION_STANDARD.md)、[六章蓝图](MASTER_THESIS_WRITING_BLUEPRINT_20261127.md) 一起使用。旧待实验计划不再是当前任务。
- 用户正在 Windows 上人工通读约79页的论文V1，并实际修改本地 TeX。Claude 恢复可用后，应以**用户最新人工修订的完整 LaTeX 工程**为底稿进行V2整合，不得使用旧V1覆盖人工修改。最新本地完整工程和最终编译产物尚未同步本仓库，本页不是源码提交，也不证明全部修改已保存/编译。
- 三项研究相关但独立；正文自然说明各自方法和设计，不把它们包装成端到端联用。保持证据边界、完整负结果及独立统计单位。暂不新增实验；遇到实质性科学错误才提出最小处理。不得以降低AI检测分数为目标，重点是自然、准确的学术表达。

## 1. 2026-11-29 人工修订清单
状态：已观察=截图可见本地源码或实际运行结果；建议=对话中已提出但未验证最终本地实现；待Claude=明确交付任务。行号仅为当时截图位置，接手时按章节/原句定位。

| ID | 位置 | 修订要求 | 状态 |
|---|---|---|---|
| TXT-01 | 封面 main.tex | 个人信息由作者填写；日期为普通文字，如 2026年12月1日（暂定，正式提交日期由作者核实）；删除误输入的导师职称后数字1；最终套校方模板 | 姓名等已在79页PDF显示；日期源码已修改；最终封面未验收，不在仓库记录姓名等个人信息 |
| TXT-02 | 中文摘要首段 | 删除“成熟方法的结果在什么条件下可信，以及如何提高其可靠性”式设问，明确三项研究内容；同步英文摘要，不额外声明结果 | 建议，最终文本待核对 |
| TXT-03 | 1.1 研究背景与意义 | 原项目符号、加粗设问和“回答这一问题具有两方面意义”改为自然段，按现有研究→具体技术问题→本文研究→研究意义组织 | 已观察本地源码替换，最终PDF未核验 |
| TXT-04 | 1.3 现有研究存在的问题 | 用“综上所述，尽管现有空间转录组分析方法已取得较多研究成果，但在多方法融合、稀有细胞识别与定量以及空间域识别的性能评价等方面，仍存在以下问题。”替换口语化引言；三点编号可保留；标题分别为多方法融合策略对细胞类型差异的考虑不足、稀有细胞的识别与丰度估计仍存在局限、空间域识别的性能评价体系有待完善。标题与缺口措辞必须经文献支撑 | 建议，待核对 |
| TXT-05 | 1.4 研究内容与技术路线开头 | 删除突兀的“需要说明”“并不构成一条端到端的计算流水线”等答辩式话语，自然介绍三研究方向及各自评价设计，保留图引用。方法章节应明确数据划分与单位，不能因删掉辩解句就暗示联用 | 建议，待核对 |
| TXT-06 | 1.4 研究一及全文 | 将“冻结的融合权重”改为“训练阶段获得的融合权重”“保持融合权重不变”；真实DLPFC切片用于考察实际应用可行性，不宣称真实比例定量准确性 | 已观察本地研究一源码修改，全文待统一 |
| NAME-01 | 缩略语、摘要、标题、正文、图注及图内文字 | 用户决定正式论文展示名称统一为 CARR-lite，不带 V2；删去“第二版轻量实现”“Lightweight Version 2”之类开发版本措辞。原实验实现、文件路径、代码、CSV、历史稿与仓库目录仍保留 CARR-lite V2，确保可追溯。不可全局无差别替换，需检查路径、引用键、历史标题 | 已提出仅限TeX的替换；截图显示搜索，未确认全部替换已完成 |
| NAME-02 | 缩略语及第四章首次出现 | 早期讨论中曾提出 Confusion-Aware Residual Refinement，但本次上传英文旧稿 CARRliteV2_Full_Manuscript_portable.tex 标题只写 CARR-lite V2: Leakage-Controlled Rare-Cell Calibration for Spatial Transcriptomics Deconvolution，未在本次核实到明确字母展开；全称必须查最早可靠命名记录并由作者确认，未确认不当作正式全称。中文可暂用“稀有细胞感知后校准方法” | 待确认 |
| FIG-01 | 图1-1，ch1_introduction.tex 内 TikZ | Claude 集中重绘，见下节 | 待Claude |

### 推荐正文（供对照最新人工稿，勿重复覆盖）
摘要首段结尾：针对上述问题，本文以提高空间转录组分析结果的可靠性为研究目标，在保留现有方法核心模型的基础上，从细胞组成解析与空间域识别两个层面开展研究，重点探索多方法融合、稀有细胞后校准以及空间聚类结果的影响因素与评价策略。

1.1 建议结构：现有解卷积方法因建模假设及数据处理差异，可能对细胞比例给出不同估计；低丰度及转录相似细胞增加估计难度；空间域识别受邻域尺度、聚类数及指标影响。随后介绍多方法融合、稀有细胞后校准及空间聚类评价三项研究。原对话中的具体自然段已由用户复制到本地稿，优先保留其版本；关于研究缺口和普遍性陈述须补经核实的引文，避免“完善性能评价体系”等过强贡献。

1.4 开头建议：针对上述问题，本文以空间转录组细胞组成解析与空间域识别为主要研究对象，围绕多方法融合、稀有细胞后校准和空间邻域表征三个方面开展研究。其中，细胞组成解析部分主要研究不同解卷积方法之间的预测差异及低丰度细胞类型的识别与定量问题；空间域识别部分主要分析邻域聚合尺度、聚类数及评价指标对空间聚类结果的影响。各项研究根据具体任务设计相应的实验方案，并通过数据隔离、多指标评价和分层统计等方式，对方法性能及其适用范围进行分析。总体技术路线如图\\ref{fig:roadmap}所示。

## 2. FIG-01 图1-1 重绘任务
用户明确要求后续由Claude集中修改图，不在人工阅读时逐个调TikZ。现图顶部“总问题：空间转录组成熟方法的结果在什么条件下可信？如何提高其可靠性？”及底部实验检查清单式表述不适合正式论文。建议：
- 顶部：空间转录组细胞组成解析与空间域识别研究（或与最终题目一致）。
- 三条并列分支，分别体现研究问题→方法/评价设计→数据与验证；CTW-RF：多方法预测差异 / 细胞类型级加权融合 / 半模拟数据、多方法对照、DLPFC真实切片；CARR-lite：稀有细胞识别与丰度估计 / 后校准 / 半模拟数据、seqFISH+、MERFISH；CellCharter：空间邻域表征与聚类评价 / 邻域尺度及聚类性能分析 / DLPFC切片、乳腺癌数据、空间边界评价。
- 底部：方法性能评价与适用性分析、总结与展望。数据隔离等原则放在正文方法中，不必作为整图的检查清单；不同任务的三条箭头应并列，不能暗示一个方法的输出作为另一个方法的输入。
- 三列等宽、对齐、字数适中、可印刷、保留可编辑TikZ或矢量源；保留图号/label与正文引用；不要改变实验结果。CellCharter为既有方法的研究对象，而非本研究新算法。
- 验收：重新编译检查溢出、断行、图注、页内布局和术语一致。当前只记录建议，未生成最终图。

## 3. 与昨日补充材料合并后的 V2 整合清单（无需重复上传已归档资料）
权威入口：[THESIS_EVIDENCE_INDEX_20261128.md](THESIS_EVIDENCE_INDEX_20261128.md)。以下均为已存在归档路径或其导航入口，不等于已经整合进论文。

### 第三章 CTW-RF
- [54行 held-out 指标](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/originals/heldout_metrics_by_scenario_pool.csv)、[细胞类型级权重](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/originals/frozen_weights_by_scenario_pool.csv)、[DLPFC合成检查](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/originals/synthetic_donor_holdout_metrics.csv) 与 [DLPFC融合权重](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/originals/frozen_fusion_weights.csv)。
- [新增两张权重/合成检查图](CTW-RF/experiments/thesis_evidence/2026-11-28_full_results/figures/)，[12张真实切片分层组成图与拟插入3.4.6文字](CTW-RF/experiments/thesis_figures/2026-11-28_dlpfc_layer_composition/README.md)，[历史会议稿资料](CTW-RF/manuscript/historical/2026_pre_supplement_original/)。
- 待整合：对照及类型权重、合成检查与真实切片分开叙述；JSD对GlobalStacking的优势不得外推为所有对照和所有指标均胜出，保留RMSE/等权反例。真实切片无比例真值。

### 第四章 CARR-lite（实验归档名 CARR-lite V2）
- [RCTD 260行](CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/originals/RCTD_metrics_by_scenario.csv)、[CARD 260行](CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/originals/CARD_metrics_by_scenario.csv)、[13基础条件目标RMSE与AUPRC新图](CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/figures/)、[场景生成证据](CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/SCENARIO_GENERATION_PROVENANCE.md)。
- [历史中文TeX](CARR-lite-V2/manuscript/historical/CARR-lite_V2_Method_Paper_Chinese_2026_pre_supplement.tex)、[MERFISH 15行结果](CARR-lite-V2/experiments/records/2026-11-24_merfish_moffitt_all_15_fov_metric_rows_verified.md)、[seqFISH+ 五FOV配对记录](CARR-lite-V2/experiments/records/2026-11-23_reference_only_seqfishplus_all_fov_paired_confirmed.md)、[本地源脚本及52份预测归档](CARR-lite-V2/experiments/thesis_evidence/2026-11-28_full_results/local_sources/)。
- 待整合：三分支方法、简单校准对照、跨基础方法结果及负例、不同指标权衡。13基础条件×4深度=52配对视图，不是52独立生物样本；MERFISH五切片来自同一动物；seqFISH+五FOV同一数据域；不同模型/数据协议不混并。英文旧稿本次仅作为用户提供的本地附件阅读，未将它另行上传。
- [共同可编辑图包、Matplotlib脚本与派生表](thesis_assets/2026-11-28_CTWRF_CARR_frozen_figure_bundle/README.md)。

### 第五章 CellCharter
- 来源为独立 [st-clustering-research 仓库](https://github.com/Hisery123/st-clustering-research)。读取其最新 AGENTS / PROJECT_STATE / P1 稿及图源，核对实际编译状态、DLPFC供体/切片层级、邻域尺度、K选择、严格/容差边界评价和乳腺癌队列证据；不要根据本页推断P1已验收。
- 待整合：评价研究贡献，不声称提出CellCharter新算法；保持第三、四、五章独立任务关系。

### 全文最终待补/待确认
- 作者最新本地完整TeX工程（含人工改写、.vscode配置的必要部分），正式学校模板和封面/日期/专业等要求，导师确认；不把私人信息放入公共交接记录。
- 文献核验：现有方法缺口、最近邻集成与稀有细胞校准工作，参考文献真实元数据/引用对应关系、CTW发表/版权；两个网页条目已有 note 中的访问日期记录（应核实再填写 urldate，勿编造）；作者列表及学校格式待核对。
- 全文术语、中文和英文摘要、图表编号、参考文献、红色待补标记、表格溢出/断行、图1-1及其他后续发现的图表问题；逐项报告已补/未补。旧索引已明确不包含全部原始表达矩阵等数据，确有写作需要再定位缺件，不重复索要已归档数据。
- 验收：基于最新人工版生成新的V2 TeX和PDF；编译成功，目录、交叉引用、引用编号正常，检查全部图表和数字与原始证据相符；明确仍未确认事项，不以79页为固定目标。

## 4. 本地环境修复与已确认结果（非论文正文）
- TeXstudio 尝试后改用 VS Code + LaTeX Workshop；10.14.0 灰屏，关闭GPU加速未解决，降至10.13.1后截图显示PDF正常；保持现有可用版本，更新前先验证兼容性。SyncTeX 反向定位已由截图确认。自动编译设置为 never，手动 Ctrl+Alt+B；预览可能缓存旧版，关闭重开或手动刷新；实际磁盘PDF为准。
- ch4_carr.tex 柱状图原 groupplot 内 bar width=4pt 报错，改为 /pgf/bar width=4pt 后错误消失；不改变数值。refs/thesis.bib 第4行说明文字包含非法 @misc，去掉 @ 后 bibtex8 读库成功。不要将 % 注释单独视为修复。
- MiKTeX 26.5 / BibTeX 0.99e 运行 bibtex main 退出 -1073740940，空BLG；bibtex8 -8 main 读取 refs/thesis.bib 成功，余两个 empty urldate 警告。工作区 recipes 为 xelatex → bibtex8 -8 → xelatex → xelatex，保留 synctex=1。建议普通用户运行；管理员权限警告并非已证实根因。
- 用户提供的系统阅读器截图确认曾成功生成79页PDF，封面已更新且书签齐全；VS Code截图为0错误、3警告、47排版提示。之后仍在人工改写，不能把这次成功视作最新所有改动都已编译验收。
- 本轮仅存档修订任务和证据导航，无新实验、无新增科学结论、未重绘或修改远端论文TeX/数据，不声称本地文件已上传。执行本项目科研总控和存档Skill；未重新加载上游写作/作图Skill，后续实做时按需读取。

## 5. 下一步
1. 用户继续人工阅读第一章及后续章节，新增问题按 TXT / FIG / REF 编号追加本页；现阶段不用逐个处理图。
2. Claude 接手时取得最新人工TeX副本，先整合本页修订任务与昨日证据索引的第三、四、五章材料，完成图1-1重绘。
3. 编译V2并逐项验收，随后集中核验文献、统计、学校模板和导师要求。未取得最新版前，不从旧V1直接覆盖。
