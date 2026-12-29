# 2026-12-29 CTW-RF 修正数据复验完成（第二台电脑）

**2026-12-30 检查点（统一比较 COMPLETED）**：按运行前提交的协议（bb7d5f1，`CTW-RF/revalidation_v1/unified_v1/`）在第三章严格隔离 seqFISH+ 基准上运行 NNLS 与 PR-NNLS，[结果记录](CTW-RF/experiments/records/2026-12-30_unified_comparison_results.md)。两者的 JSD 都低于六种基础方法和六方法融合（PR-NNLS 对 cell2location −3.3%/−6.8%，对 CTW-RF −3.7%/−7.4%）；PR-NNLS 相对 NNLS 的差别很小且 JSD 方向不一；矩阵 RMSE 最低的仍是学习权重的融合。把 PR-NNLS 加入候选后融合变好，CTW-RF 对全局加权仍一低一高。CARR 未纳入。论文 V5 已于同日全文完善（131 页起）。

[日记](RESEARCH_JOURNAL/2026-12-29_ctwrf_revalidation_laptop.md)、[结果与历史对照](CTW-RF/experiments/records/2026-12-29_revalidation_laptop_results.md)、[原始结果](CTW-RF/experiments/thesis_evidence/2026-12-29_revalidation_laptop/)。修正数据（836 细胞、26 类）上：共享参考池的会议稿结论成立且更强（CTW-RF 平均逐类 RMSE 比最好的单方法低 22.6%/23.8%）；**严格细胞隔离后第三章主要结论不成立**（对全局加权的 JSD 4 组小幅更好、1 组未见差别、1 组更差；对最好的单方法只有 1 组更好；仅对等权平均 6/6 更好）。旧数字 0.724/20.1% 及表 3.3–3.7 旧值不再引用。本机未收到 CTW_PRIVATE.zip，方法源码取官方仓库，cell2location 改用 GPU，差异见记录第 4 节。DLPFC、CARR、PR-NNLS、LMSD 未动。2026-12-30 作者决定：以本机官方仓库版本的结果为准，不再与实验机版本比对，私有包核对取消。

# 2026-12-28 Windows 归档入库

[实验包与还原脚本](CARR-lite-V2/frontend_v3/records/windows_experiments/README.md)已分三卷归档，875 项清单核验通过。用户已确认此前核对过跨机数据，本轮不重复核查。下步补训练量匹配消融（单次 2000 对已有五折每折 400），随后有限参数敏感性分析。下文为历史记录。

# 2026-12-28 CARR V3 评分完成

[本机结果与下一步](RESEARCH_JOURNAL/2026-12-28_carr_v3_windows_results.md)。seqFISH+ 和 MERFISH 各 95 行评价，RCTD 8 组均完成。MERFISH 的 AUROC 下降，模拟对照两机输入待核。已保存终端结果摘要，用户终端确认本机 `D:\Research\carr_v3_runs\CARR_V3_archive_20261228_044257.zip`（清单 875 个文件，26.2 MB）通过 ZIP 完整性检查，压缩包未上传。下一步先核对两机作为输入的文件和逐点评价设计，再做训练量匹配消融和有限敏感性分析。以下为历史检查点。

# 2026-12-28 CARR V3 本机进度更新

已完成拉取、check 和 Nextflow smoke（9 项任务成功）。暂缓本机 confirm，先补实验再写论文。seqFISH+ 五个 FOV 已清点，**下次从只读输入兼容性检查开始**，尚未执行。详见[交接记录](RESEARCH_JOURNAL/2026-12-28_carr_v3_seqfish_preflight.md)。以下旧检查点的运行计划以本条为准。

# 2026-12-28 最新检查点｜CARR 前端 V3：方法固定，四个确认场景主对比通过

**下一步：用户在 Windows 上拉取仓库，运行 [frontend_v3 README](CARR-lite-V2/frontend_v3/README.md) 第 2 步 `run.ps1 check`。** 依次读 [结果](CARR-lite-V2/frontend_v3/RESULTS.md)、[协议](CARR-lite-V2/frontend_v3/PROTOCOL.md)、[新颖性核查](CARR-lite-V2/frontend_v3/LITERATURE_AND_NOVELTY.md)、[日记](RESEARCH_JOURNAL/2026-12-28_carr_frontend_v3.md)。

- [COMPLETED] 第一阶段 B08 筛选 **FAIL**，A/B/C/BC/P/PC 无一达标。第二阶段（B02、B06、B09、B12 × 2 深度 × 2 种子）主对比 **PASS**：可检出 AUROC .686→.732（+.046，区间 +.031 至 +.061），目标 RMSE −9.5%，矩阵 RMSE −8.1%，JSD −18.1%。由 Claude 在另一台开发机运行，待用户复现。
- [DECISION] 方法固定为：Tangram 类型谱映射 + 点余弦 + 可靠性权重 + 5 折交叉拟合 CARR。条件数选基因（B）舍弃。最强证据是交叉拟合（+.025 至 +.028）；权重增益小（+.011）。
- [NEGATIVE] 与 NNLS + 同样的 CARR 持平；CARR 的作用是校准数值，合并检出不变；易混淆类型未解决；B09、B12 的丰度定量不如常数预测，不得笼统宣称定量有效。
- [WARNING] 旧 CARR 在 B08–B13 的目标 RMSE 不低于常数预测（0.0346），学位论文相关表述需要核对。旧结果文件未改。
- [PLANNED] 用户复现 → 参数不动做 seqFISH+、MERFISH 外部验证 → 公平条件下的 RCTD 对照。Nextflow 流程尚未实跑，备用运行器已实测。

---

# 2026-12-25 最新检查点｜PR-NNLS 论文 V2（英文完整稿）完成

**下一步：作者通读 [V2 PDF](Spotless-lightweight/manuscript_v2/main.pdf)，填写作者信息并选定期刊。** 复现步骤、核对结果和未核实事项见 [V2 README](Spotless-lightweight/manuscript_v2/README.md)。

- 完整描述 PR-NNLS 全流程（参考谱、初始 NNLS、五轮重加权、归一化、2% 阈值、理论、复杂度、伪代码），汇总留出模拟、消融、权重形式、敏感性、seqFISH+、肝脏 Visium 和重复计时。算法与原始结果未改，无新增实验，V1 未动。
- 归档 527 个文件哈希全部核对一致。更正日志一处：反平方权重 JSD 中位数应为 0.0756，不是 0.060393。
- 负结果全部保留：F1 低于 SpatialDWLS；反平方权重多数场景略优；耗时约为 NNLS 的 1.5 倍，未达 30% 目标；肝脏单核参考下失败。
- 未核实：皮层与黑色素瘤参考的表达层、肝脏失败的原因、计时主机 CPU 型号。

---

# 2026-12-24 最新检查点｜PR-NNLS 补实验归档

**下一步：同步本地原始材料并核验，不重复已完成实验。** 先读[最新实验总结](RESEARCH_JOURNAL/2026-12-24_pr_nnls_experiment_checkpoint.md)。Gold、肝脏、消融、权重、敏感性及规模实验已有回传结果；完整重复计时与规模表待原始trace核对。冻结算法不变，保留负结果，暂不新增未见模拟场景。原始脚本、预测、CSV、trace及来源哈希待同步；公开仓库仅上传许可允许的材料。随后进行对齐、来源、计时及创新性审计和论文v2。旧稿及其他专题不改。

---

# 2026-12-19 日终最新检查点｜PR-NNLS 本地恢复，Gold 数据定位完成，明日续做

**2026-12-20 唯一下一步：执行 [今日检查点与下一条命令](RESEARCH_JOURNAL/2026-12-19_spotless_pr_nnls_gold_preflight_checkpoint.md) 第3节只读 Docker/RDS 预检（命令已给用户、尚无执行回执）。** 不重复今天的盘点、不重新下载数据、不重跑旧42次。[12-18完整实验任务清单](Spotless-lightweight/PR_NNLS_EXPERIMENT_QUEUE_20261218.md) 仍为整体执行顺序，本日状态覆盖其中过时的第一步。

- [USER_WINDOWS_VERIFIED] 本地 Spotless HEAD `a7a606695906147881661d5b0c77b8e098258824`，路径 `D:\paper\spotless-benchmark` / `/mnt/d/paper/spotless-benchmark`。三R脚本完整内容、heldout_v1七目录及代表预测/trace均经终端盘点，脚本实际哈希及完整原始文件同步仍待做。PR-NNLS冻结五轮权重及2%阈值与代码一致，A4_simple无阈值，原NNLS无两项。首次命令仅引号错误，后续纠正。
- [USER_WINDOWS_DATA_LOCATED] Gold1 seqFISH+ cortex-SVZ 7 FOV、Gold2 OB 7 FOV、Gold3 STARmap VISp 一份RDS及相应reference存在；standards压缩包及解压目录已在本地。官方Gold配置、历史NNLS pilot和评价workflow已读，实际Gold数据对象/参考层、ID、标签评价与数据来源仍待核实；15份不能视作15独立供体。Gold1 FOV0 预先指定，先作NNLS vs PR-NNLS小试，不后验挑选，不改参数。
- [STATUS] P0-1、P0-2 PARTIAL；P1-1定位完成但预测评价未运行，P1-2 Visium、P2消融/机制、P3敏感性及新未见验证、P4重复效率、P5比较查新、P6新稿仍PLANNED；旧开发消融已做部分。用户今日休息，**无新增实验、无新指标、无本地文件修改**。
- [BOUNDARY] 优先学位论文独立方法贡献，其次SCI；保留所有负结果与旧效率FAIL（相对NNLS+51.35%）及NA，不声称创新已证实、全面胜出或统计显著。创新支线暂停，旧稿和既有CTW/CARR不改。Windows由用户操作，一次一条命令，公仓不上传受限原始数据。

---

# 2026-12-18 日终最新检查点｜PR-NNLS 初稿已上传，恢复最小必要补实验

**明日（12-19）只做第一步：核实已有本地完整R脚本、heldout_v1目录和Git版本（只读盘点，用户手动操作）。** 最新 [实验任务清单](Spotless-lightweight/PR_NNLS_EXPERIMENT_QUEUE_20261218.md) 与 [今日科研日记](RESEARCH_JOURNAL/2026-12-18_spotless_pr_nnls_checkpoint.md) 优先于下方历史待办。
- [GITHUB-VERIFIED] 论文初稿已推送 main，提交 d8f9597bf2f520e52d7e8c4a0a5f94f1a8bb4563；[TeX/PDF及证据](Spotless-lightweight/manuscript_v1/)。20页编译、42指标与35trace复算为初稿报告；本日未重新编译/运行。
- [REVIEWED] 已读正文、缺失证据、自审和证据清单。核心缺口：真实Gold/Visium数据与预测图，消融仅开发3场景且原始TSV部分缺失，敏感性/收敛、独立新增确认、效率复测/规模、数据来源及ID/参考谱尺度核查、近邻对照。IRLS并非首创。
- [DECISION] 用户决定归档并明天继续。A5-A=PR-NNLS冻结五轮重加权+2%阈值。优先P0证据核查→P1真实数据→P2消融/权重公平对照→P3敏感性及未见确认→P4效率→P5必要强基线/近邻→P6论文v2。全部新增实验PLANNED；不重跑已有42次、不依据已见rep2选型再称独立测试。不改算法/旧稿及CTW/CARR/CellCharter；创新分支继续暂停。
- [BOUNDS] 七场景非独立供体；JSD/RMSE中位数0.054959279/0.063084028为现有描述性结果。SpatialDWLS F1更高；NNLS额外耗时+51.35%未达旧30%目标、低丰度检出下降、四个Corr NA及其他负结果必须保留。完整本地脚本/预测尚待核对同步。用户执行Windows命令；只归档可公开资料，不自动控制电脑。

---

# 2026-12-17 晚间最新用户决定｜暂停创新，优先主线论文初稿

**唯一当前重点：让 Claude 根据已有实验与毕业论文写作规范撰写 A5-A 独立方法论文。** [Claude 写作任务书](Spotless-lightweight/CLAUDE_MANUSCRIPT_HANDOFF_20261217.md) 已归档，优先于历史双线任务。主线算法冻结；不安排新的候选、训练或批量实验。创新分支 research/spotless-innovation 保留但暂停，未移动。先完整初稿、可重复生成图、证据表与编译稿，再根据实际缺口由用户决定最小补实验。真实空间应用、效率复测、对齐/来源审计尚未完成，不写成已完成。旧学位论文及CTW-RF/CARR-lite/CellCharter/AWCST不改、不混用实验成绩。

---

# 2026-12-17 日终最新检查点｜A5-A 主线六方法留出验证完成

先读 [今日科研日记](RESEARCH_JOURNAL/2026-12-17_spotless_heldout_checkpoint.md)、[原始42行指标](Spotless-lightweight/records/2026-12-17_heldout_v1/six_methods_metrics.tsv)、[35行Nextflow trace](Spotless-lightweight/records/2026-12-17_heldout_v1/five_methods_runtimes.tsv) 和 [六方法汇总](Spotless-lightweight/records/2026-12-17_heldout_v1/six_methods_medians.tsv)。本检查点覆盖下方历史待办；不重跑已完成实验。

- [COMPLETED] A5-A冻结五轮重加权及2%阈值；7个rep2模拟场景×6方法=42次运行及评价全部成功。JSD/RMSE中位数 .054959279/.063084028，在六法中最低；相比原NNLS配对JSD/RMSE降幅中位数57.85%/41.58%，F1+.182，12指标七场景全改善。JSD各场景排名3,2,1,2,3,3,1；SpatialDWLS F1中位数.890优于A5的.787；Corr四个NA须保留。不是独立供体重复或统计显著性结论。
- [RESOURCE] 35条同4核预算Nextflow单次trace：A5相对RCTD/SpatialDWLS/MuSiC配对加速中位数10.00/5.79/3.73倍；相对NNLS耗时+51.35%（早期<=30%目标未达到），黑色素瘤RSS较高。NLSDeconv计时口径不同，排除于效率排名；Python/torch与作者不同、预处理警告需核查。NLSDeconv SLS已运行，不再增加主线基线。
- [ARCHIVED] 三份上传TSV逐字节核验Git blob，已提交；午后开发结果及运行配置见日记（部分为日志转录）。完整本地R/Python/NF脚本、逐spot预测、原始日志/报告及NLSDeconv runtime.json未同步。公开仓库不上传受限数据。
- [NEXT] 先保全实际脚本、核查行/列对齐、来源与缺失corr，再少量真实空间数据应用及代表场景效率复测，随后论文图表和写作。不盲目增模块；轻量近邻审查不足以证明原创性，投稿前最小必要核验。毕业优先，普通SCI目标非发表保证。
- [BRANCH] main保底线冻结A5-A；research/spotless-innovation仍在午间c24cbedf17fabeb2ad81ea8c1a7f098a60d07038，未移动。七个rep2现已见结果，不得用于Claude选型后的独立测试。创新线仅用原开发场景小试，胜出再预定新未见测试，未经用户同意不合并或移动分支。历史CTW-RF/CARR-lite/毕业论文不变。

---

# 2026-12-17 午后最新检查点｜Spotless 双线科研启动

用户决定归档当前成果、保底主线与Claude创新支线并行。先读 [双线任务书](Spotless-lightweight/DUAL_TRACK_HANDOFF.md)、[最新科研日记](RESEARCH_JOURNAL/2026-12-17_spotless_A5_dual_track.md)、[开发指标表](Spotless-lightweight/records/2026-12-17_development_metrics_transcribed.tsv)。以下凌晨待办已完成，不重跑。
- A4_simple三场景对NNLS显著描述性改善（JSD降56%以上）；A5-A固定2%阈值四场景F1/JSD/RMSE均改善，F1平均+.1105，Recall/PRC/ROC下降。RCTD三场景JSD/RMSE均更好，A5-A F1两胜一负；速度仅探索性。七个已检查rep1没有真实(0,2%]丰度条目，暂缓A5-B。所有已见数据不当独立测试，原创性未成立。
- main：用户+ChatGPT推进普通SCI方法型论文目标；保留候选，补最近邻对照（下一步官方SpatialDWLS S1-1）、简单替代与消融、公平效率、冻结协议和正式测试、写作。不等待Claude。创新支线 research/spotless-innovation 独立研究；通过审核才合并，不承诺发表。
- 原始本地脚本、预测、TSV及trace尚未上传；远端是用户日志转录与机制说明。本仓库公开，不上传私密/受限原始材料。既有CTW-RF、CARR-lite和毕业论文历史不变。

---

# 2026-12-17 凌晨最新检查点｜Spotless A4通过开发门槛，今日停止

**接手先读 [完整科研日记与接续命令](RESEARCH_JOURNAL/2026-12-17_spotless_A4_checkpoint.md)、[共享科研Skill v2.0](RESEARCH_SKILL_V2.0.md)。** 用户决定今天存档、明天再做。下方12-16待下载、待Quickstart等旧状态已被本检查点覆盖，不重跑。已有CTW-RF/CARR-lite及论文历史不变。

- [USER_WINDOWS_COMPLETED] 官方Zenodo v7已下载、MD5核验、解压；Quickstart四法完成；正式开发样本 silver_standard_1-1/brain_cortex_artificial_uniform_distinct_rep1，5162参考细胞、17538基因、18类。三正式原版基线及六候选/对照（A1、A2、A3a、A3a_sub、A3b、A4）共9组指标已回传。完整12字段见日记。
- [RESULT] JSD/RMSE：NNLS .133245/.057329；MuSiC .103424/.043854；RCTD .037965/.031798；A1 .134198/.058384；A2 .180054/.068111；A3a .136592/.060627；A3a_sub .137714/.061922；A3b .136249/.060789；**A4 .056469/.036441**。A4为RCTD校正参考谱+2229回归基因+NNLS初始化后5次Poisson型加权NNLS（sw=1/sqrt(max(mu,1))）。比原NNLS JSD低57.62%、RMSE低36.44%，通过预设JSD≤.126583及RMSE≤.057329探索门槛。比RCTD仍差。归一化、单独筛选与校正未改善A0主指标，负结果完整保留。
- [RESOURCE] MuSiC首次exit137、扩容WSL后原参数成功；WSL新上限12GB/8GB swap（free显示11GiB/8GiB）。基线任务realtime NNLS63s/RCTD654s/MuSiC354s，peak_rss 6.3/6.0/10.5GB；资源配置不同，A4未测效率，不宣称加速。原始本地脚本、预测、指标、trace仍在 D:\paper\spotless-benchmark；远端归档是回传日志转录与代码机制，不是原文件同步。
- [DECISION] S4定向确认，不再盲目增模块；**明天首步 A4_simple（PLANNED，未执行）**：在原版NNLS全基因与原谱上只加相同五轮加权，命令见日记第6节，随后官方metrics.R评价。若有信号再查最近邻方法、完整端到端资源、其他开发场景和冻结独立验证。不将单个开发样本当独立验证，不声称原创性或速度优势。
- [ENV] Windows由用户手动操作，WSL /mnt/d/paper/spotless-benchmark，Docker数据已迁D盘，Nextflow固定24.10.9。现有容器csangara/sp_nnls、sp_rctd、sp_eval，spacexr 2.2.1。无需安装新平台。

---

# 2026-12-16 新研究起步检查点

- 当前行动：依共享科研规范 v1.5.1，先按 [Spotless 官方 Quickstart](https://github.com/saeyslab/spotless-benchmark) 下载并运行原版单方法示例。保留官方数据、代码、参数与评价流程，不自行重建 Benchmark。尚未收到本地 clone 或运行日志。
- 备选研究问题：面向个人电脑和 Visium HD 等大规模空间数据的高效反卷积。在精度接近成熟基线（例如 RCTD 或 cell2location）的条件下，探索约两倍运行速度或约一半内存占用的可行性。仅为待探索目标，非已验证性能或已确定创新点；暂不启动专门实验，不改变当前 Spotless 起步任务。
- 先积累真实官方运行结果，再决定具体优化路线。CTW-RF、CARR-lite 和此前空间聚类实验历史不变。

---

## 2026-12-08 日终最新检查点
V4 Windows编译73页，三张框架图齐全；最新完整附件已核验，ZIP待网页上传。明天仅优先用Codex/PPT原生形状重绘三图并验收，保留现有V4。详情见 [日终交接](master_thesis/final_integration_20261208/DAY_END_HANDOFF.md)。以下旧实验/编译状态不得覆盖本检查点。

# 2026-11-29 人工通读中途检查点｜硕士论文修订与补充材料统一交接

- 最新入口：[THESIS_REVISION_HANDOFF_20261129.md](THESIS_REVISION_HANDOFF_20261129.md)，合并今日文字修订、CARR-lite正式命名、图1-1重绘任务、昨日已归档补充材料及编译修复记录。与[证据索引](THESIS_EVIDENCE_INDEX_20261128.md)配合阅读。
- 用户继续人工阅读；Claude接手须以最新本地人工修订TeX工程为底稿（完整工程尚未同步），不得覆盖用户改动；不重复实验或索要已经归档的资料。曾成功编译79页，后续改动尚未全部验收。正式名称CARR-lite，历史实验路径保留V2。

---

# 2026-11-28 日终存档｜最新用户决定：暂停Claude，先人工通读大论文V1

**下一次接续先做这一件事：** 用户计划在2026-11-29开始从**第一章**通读大论文V1，按自己理解修订不自然、重复、逻辑不清的表述；需要帮助时按章节逐段解释原意、校验科研准确性和润色。不是为追求AI检测分数做机械同义替换。优先保持数值、公式、指标、实验条件与引用准确，不要提前删除尚未完成整合的待补标记。**这段时间不安排实验、不重复寻找或上传已归档的资料。**

- 用户表示Claude额度预计到2026-11-30（周一）恢复；**此为用户告知的计划，恢复与否未由本项目核验**。届时Claude应继续现有79页左右、六章的大论文V1并整合V2，避免重新起草、重复实验。
- **已完成的GitHub证据归档**：主仓库 `Hisery123/st-deconvolution-research` 的最后核验提交是 `661fe0d1887315f78520798a2a1bd184434b06ec`；权威资料索引 [THESIS_EVIDENCE_INDEX_20261128.md](THESIS_EVIDENCE_INDEX_20261128.md)。已有CTW原始CSV/权重和12张DLPFC分层图、CARR共520行RCTD/CARD结果、13×4场景记录、52份Tangram预测、三份脚本、四张新科研图SVG/PDF/PNG、旧稿TeX/PDF、历史CTW论文及归档图包；第五章CellCharter源材料在独立仓库 `Hisery123/st-clustering-research`。材料完备供写作使用，**不等于硕士论文V2已完成或科学问题全部解决**。
- 目前Claude尚未完成V2 LaTeX修改、实际编译及PDF验收；当前V1是旧版本，部分新增CTW/CARR数据还未入正文。参考文献全面核验、学校正式模板与封面信息仍按用户要求暂缓。
- 用户安排：**先自行通读，用自己的理解表达；周一恢复额度后再交Claude整合和生成V2。** 如用户明天开始，请协助阅读第一章（以用户提供的最新V1页/源码为准），不要再次建议上传现有GitHub资料，也不要假称已获得新V2。
- 本次仅进行**科研状态、科研日记与协作规则存档**；未运行任何新实验、未修改本地V1论文，也未在GitHub做新的数据或绘图更改。

[今日完整科研日记](RESEARCH_JOURNAL/2026-11-28.md)。

---

# 最新检查点｜2026-11-28：第三、四章CTW/CARR科研资料已经完整归档GitHub

**下一位撰稿Claude必须先读：[THESIS_EVIDENCE_INDEX_20261128.md](THESIS_EVIDENCE_INDEX_20261128.md)。** 2026-11-28本轮实际上传并经远端Git树/哈希核验：CTW六方法54行held-out测试指标、类型级冻结权重、DLPFC合成检查与12真实切片分层组成数据；CARR RCTD/CARD各260行52视图指标、三份本机Python脚本、52份Tangram预测及13场景构建/审计文件；新增4张论文图各SVG/PDF/PNG、可复现Matplotlib脚本、原始绘图ZIP及派生表；CARR旧中文论文TeX/PDF；CTW旧会议论文TeX/PDF/Bib/历史图件。12 MB CTW历史原始ZIP的原始字节经GitHub按5分片保存，可按附带README恢复并核验SHA-256。最终完整交付包内87个普通文件均以与源包一致的Git blob SHA入库；额外5分片的Git blob SHA也逐个验证。**材料归档不是论文正文已更新，不代表论文已正式发表、没有来源重叠、或者学校模板和文献已经核验。**

**下一步**：Claude以最新实验CSV和代码为优先证据，结合历史论文方法稿，把第三章CTW与第四章CARR图表/结果整合进大论文V2，并如实保留负结果；第五章从独立st-clustering-research仓库读取。历史日志中“原始脚本/预测未上传”属于此前状态，已经由本次补齐归档覆盖。暂缓文献和学校正式模板。

---

# 最新权威检查点｜2026-11-27：进入硕士学位论文写作阶段（覆盖下方旧实验待办）

> **新开对话先读本段及 [AGENTS.md](AGENTS.md)、[学术写作标准](ACADEMIC_WRITING_AND_CONTRIBUTION_STANDARD.md)、[三专题论文蓝图](MASTER_THESIS_WRITING_BLUEPRINT_20261127.md)。本文件此前采取逆时序记录，所有旧的“待运行”实验步骤仅为历史。**

## 1. 用户最新决策与论文目标

- 用户2026-11-27明确：“开始大论文写作；第一篇和第二篇的补充工作已经做完；要求学术化、非流水账地凝练研究贡献。”这属于**用户的当前阶段决策**；逐项原始结果完成的范围仍以实际实验日志/源文件为准。**不要据旧计划要求继续重训已完成批次**。
- 当前优先级：**硕士论文总纲/研究贡献矩阵→三个独立章节正文→可编辑科研图与统一术语→学术规范、统计、近邻文献、学校模板及导师要求集中审查**。实验只在真实关键缺口影响核心结论时明确讨论，不无限追加。
- 已新建 [学术叙事与贡献凝练标准](ACADEMIC_WRITING_AND_CONTRIBUTION_STANDARD.md) 和 [总论文六章结构蓝图](MASTER_THESIS_WRITING_BLUEPRINT_20261127.md)；根目录`AGENTS.md`、`README.md`已增加强制入口。**内审保留审计与负结果，对外正文按研究问题→方法/评价设计→实证发现→意义组织。** 普通SCI四区是参考水准，不是正式学位认可或顶刊创新门槛。

## 2. 已有真实实验基础（不等于当前远端拥有所有本地原始CSV）

- **CTW-RF**：2026-11-24用户Windows成功完成严格来源cell-ID互斥的六原始方法24/24任务、2场景×3 pool形成54条held-out指标行；已披露JSD相对GlobalStacking六组优势，但EqualWeight有1/6反例、RMSE有2/6反例；DLPFC12真实切片应用不同于伪spot的组成比例定量真值。参考[2026-11-24科研日记](RESEARCH_JOURNAL/2026-11-24.md)、[原六方法批次记录](CTW-RF/experiments/records/2026-11-24_six_original_baselines_cell_disjoint_batch_completed.md)、[用户CSV配对对照](CTW-RF/experiments/records/2026-11-24_six_original_baselines_heldout_full_comparison_from_user_csv.md)。24/24是方法运行，不是24个独立供体。
- **CARR-lite V2**：已记录seqFISH+的reference-only五FOV、旧52scenario和2026-11-24 Moffitt MERFISH新数据来源五切片的Tangram/AbundanceOnly/Gate三臂15行测试；MERFISH新批五切片均为**1只动物**的section，1750 spot-like spatial bins与作者注释推得真值，并非五只动物或原生Visium比例真值；AbundanceOnly与Gate在JSD和singleton RMSE的胜出不同，应同时写。参考[MERFISH五切片真实完成](CARR-lite-V2/experiments/records/2026-11-24_merfish_moffitt_five_section_external_carr_run_completed.md)、[完整15行记录](CARR-lite-V2/experiments/records/2026-11-24_merfish_moffitt_all_15_fov_metric_rows_verified.md)。
- **第三专题CellCharter**：权威资料另在[st-clustering-research](https://github.com/Hisery123/st-clustering-research)，此前有P0科学修订/P1学术写作稿，旧检查点显示P1实际编译尚未确认；不能由本仓库推断2026-11-27最新编译状态，需查看对方最新状态。空间域聚类与细胞组成反卷积是不同任务，写作统一主线不等于统一算法。
- CTW会议论文是否已正式发表、是否可直接复用文字图件/期刊扩展及引用、CARR完整源结果、两仓库最新版论文稿、学校模板与导师意见需在正式撰稿时逐项核对，不能因开始写大论文而伪称这些已获验收。

## 3. 唯一下一阶段行动（当前不是Windows实验命令）

- **先以 [MASTER_THESIS_WRITING_BLUEPRINT_20261127.md](MASTER_THESIS_WRITING_BLUEPRINT_20261127.md) 为底稿确定整篇论文总题目、六章研究故事和“主张→最新CSV/图→独立单位→反例/限制”证据矩阵，再写章节。** 现有源材料足以开始搭骨架；缺少校方模板不阻止内容初稿，但不能称最终格式合格。
- 助手可直接读GitHub开展结构和写作审稿；若需用户本机提供最新未上传的学位模板/研究材料，每次只问关键一件。默认不再让用户重跑已有CTW/CARR补充实验。

---

## 2026-11-24 CARR MERFISH完整逐切片15行已由Windows读取并严格归档，正式停止重训转入论文写作

- [USER_WINDOWS_ALL_15_CSV_ROWS] 用户已从`CARR_MERFISH_Moffitt_sections_20261124_v1\all_fov_metrics.csv`完整返回五切片×Tangram/AbundanceOnly/Gate_a50的原始四指标15行，并按原样复制至[15行原始对照与各折改进表](CARR-lite-V2/experiments/records/2026-11-24_merfish_moffitt_all_15_fov_metric_rows_verified.md)。这是已经完成的`BATCH FINISHED 5 FOV`数据，不新增训练。
- [ALL_FIVE_FOLD_DIRECTIONS] **五折中CARR AbundanceOnly与Gate_a50各自均（5/5）较Tangram有更低的JSD、matrix RMSE和singleton RMSE，更高的singleton AUPRC。** AbundanceOnly各fold JSD相对降低2.45%,7.09%,12.55%,5.10%,0.83%；Gate相对降低1.44%,4.81%,10.30%,4.15%,0.55%。各折效应大小不均匀，FOV4最弱。负对照：Gate相对AbundanceOnly **5/5 JSD更差但5/5 singleton RMSE更低**，AUPRC Gate仅在FOV4较高。
- [FIVE_FOLD_DESC_MEANS] Tangram/Abundance/Gate JSD 0.305458545/0.288138806/0.292346808；singleton AUPRC .384522493/.435846992/.434309241；均为用户五折数据之算术描述均值，不构造p值。**同一只Moffitt动物的5切片、每切片350个作者注释来源空间bin**，绝非5生物重复；预处理161genes非RNA raw-count，训练参考与测试切片按Bregma隔离但不是在旧seqFISH+训练模型后直接跨平台迁移。
- [DECISION] 用户此前要求完成实验、最后统一科研审计：**CARR这批外部验证锁定，不再挑阈值、重训Tangram或增加同源重复来追求更好结果**；现有CTW六法细胞无交叉24/24+12张DLPFC真实应用以及CARR52scenario、seqFISH+5FOV、MERFISH5fold，都已具备写初稿的量化材料。下一阶段先从证据矩阵/论文结构/原始数据可编辑科研图开始，两篇论文分别撰写Methods和Results；投稿前统一集中核实创新性、统计独立单元、资料溯源与负结果。不要宣称两篇已经具备被录用的充分证据。 
## 2026-11-24 Moffitt MERFISH CARR外部来源跨切片5/5全部跑完：15真实测试行、正负指标同报，进入写作准备

- [USER_WINDOWS_COMPLETED] `carr_reference_only_seqfishplus_batch.py --run --resume --density-prior uniform`在Moffitt MERFISH的5个预定section holdout上成功`BATCH FINISHED 5 FOV; 15 held-out method/FOV metric rows`，新结果目录`D:\Research\STdeconv_benchmark\results\CARR_MERFISH_Moffitt_sections_20261124_v1`；**完整原始终端及均值归档**[2026-11-24外部CARR完成](CARR-lite-V2/experiments/records/2026-11-24_merfish_moffitt_five_section_external_carr_run_completed.md)。之前CPU Tangram FOV0中断已恢复，**无需重跑**。
- [DESCRIPTIVE FIVE-FOLD MEANS] Tangram / CARR AbundanceOnly / CARR Gate_a50: mean_spot_JSD **.305459/.288139/.292347**（Abundance比Tangram相对低5.670%，Gate低4.293%）；matrix_RMSE **.137903/.132678/.133457**；singleton_RMSE **.102149/.094206/.091722**（Gate最好）；singleton_vs_zero_AUPRC **.384522/.435847/.434309**（Abundance最好，较Tangram绝对提高.051325）；singleton_AUROC .724787/.749590/.750083（Gate最好）；zero_prediction_mean .048470/.046960/.047932。**Gate并非全面优于Abundance：Gate JSD/RMSE/AUPRC略差**，结果全部保留。
- [FOLD HETEROGENEITY] 用户已贴FOV1–4各自的JSD和singleton AUPRC，均正向；FOV0单折数值尚未逐项贴出，不能直接断言五折全部单折优于Tangram。需一次只读输出`all_fov_metrics.csv`/paired差异后归档每折反例，非重复审计。
- [EVIDENCE SCOPE] 新独立研究和MERFISH成像技术、同source训练参考与测试section互斥，1只动物上5sections、每张350个按真实原位细胞坐标生成的spot-like空间bins；预处理float32非raw count，作者15确信类别不含Ambiguous，真值是按标签构造、仅在确信细胞内部归一化的annotation-derived proportions。**不是跨动物生物重复，也不是把seqFISH+训练的模型跨平台迁移**。本5fold共享训练切片且同1只动物，禁止以折数作独立生物样本p值或夸大普适验证。
- [NEXT PRIORITY] 不再追加盲目重训/重新挑阈值/改变bin；一次PowerShell只读输出每折`all_fov_metrics.csv`用于表格/作图，随即基于已完成CTW24/24+12真实DLPFC应用、CARR52场景+5FOV原source+新MERFISH5fold开始论文Methods和Results、图表与最后集中审计。用户明确GPU仅为未来真正有必要重训的cell2location服务，Tangram其余保持CPU。
## 2026-11-24 用户明确更正GPU策略：只给cell2location未来新训练用GPU，Tangram及其他算法一律保持CPU/旧环境；当前MERFISH直接CPU断点恢复

- [USER_DIRECTIVE] 用户明确说“我们只给最耗时间的那个cell2用gpu，其他的实验并不用gpu啊”。**取消此前提出的Tangram-GPU环境搭建、GPU torch迁移及其他环境CUDA盘点**；这不是本次MERFISH实验的必要前置步骤。已有CTW24/24任务冻结不重跑，cell2location GPU仅用于将来确有新训练任务时单独准备，不能声称已启用。
- [CURRENT MERFISH] Moffitt CARR 5fold CPU Tangram FOV0 train遇`KeyboardInterrupt`；外部评测尚0/5。根据已检查`carr_reference_only_seqfishplus_batch.py`，现有原输出文件夹有`run_config.json`及`tangram_python_runtime.json`且两次运行均使用相同Python解释器和参数，**应该使用`--run --resume`**保留并恢复；未完成FOV0 Tangram训练从头开始该map，已完成源文件与输入无须重建。提醒用户不要按Ctrl+C、不要删除旧目录；如再无进度，查看日志而非擅自改变500 epochs。 
- [NEXT ONE COMMAND] `& "D:\ProgramData\miniconda3\envs\cell2loc_env\python.exe" "D:\Research\st-deconvolution-research\CARR-lite-V2\experiments\carr_reference_only_seqfishplus_batch.py" --run --resume --data-root "D:\Research\STdeconv_benchmark\data\external\MERFISH_Moffitt_2018\carr_sections_v1" --out-dir "D:\Research\STdeconv_benchmark\results\CARR_MERFISH_Moffitt_sections_20261124_v1" --tangram-python "D:\ProgramData\miniconda3\envs\Tangram\python.exe" --density-prior uniform`; 成功时5FOV、15heldout行，失败贴trace/log。
## 2026-11-24 MERFISH外部CARR首折CPU Tangram中断后的GPU根因已由Windows证实；下步盘点现有Torch GPU环境

- [USER_WINDOWS_GPU_DIAG] 当前`D:\ProgramData\miniconda3\envs\Tangram\python.exe`：Python **3.7.12**、`torch 1.13.1+cpu`、`torch.version.cuda=None`、`torch.cuda.is_available()=False`；Windows`nvidia-smi`实测`NVIDIA GeForce RTX 4070 Laptop GPU, driver 616.56, 8188 MiB`。因此Tangram映射用CPU的原因是CPU-only PyTorch build，**不是GPU硬件不兼容、模型OOM或数据加载错误**。Moffitt外部CARR正式五折尚0/5，FOV0第一张Tangram train在loss.backward因KeyboardInterrupt中止，原CPU日志完整保留。
- [ENV STRATEGY] 尽可能先在已有Conda env中查找CUDA-enabled torch+Tangram可运行性；若无，用**全新隔离Python3.10 CUDA版PyTorch+Tangram-sc环境**，GPU smoke和语义一致性预检后才启动正式Moffitt验证。**不得在旧Python3.7/Torch1.13.1+cpu Tangram env内直接升级替换，旧CTW/CARR结果需可复现**。PyTorch官方 Windows目前支持Python3.10+，公开可选Torch2.5.1+cu121构建；与旧Tangram版本是否完全兼容，尚需实际测试，不声称已成功安装/加速。
- [OUTPUT PROVENANCE] 本次CPU失败的输出目录`D:\Research\STdeconv_benchmark\results\CARR_MERFISH_Moffitt_sections_20261124_v1`已有`tangram_python_runtime.json`冻结旧Tangram Python，`--run --resume`**不能直接切换为新GPU解释器**（runner会拒路径不一致），避免混合解释器来源；GPU正式任务应写新的`..._gpu_v1`结果目录，原旧目录不删除；同5折/seed/500epochs/400train/密度uniform等对照协议冻结。
- [NEXT ONE STEP] Windows一条只读PowerShell枚举`D:\ProgramData\miniconda3\envs\*\python.exe`，报告Python版本及torch/cuda可用性，存在GPU且tangram可用者优先复用；不要直接启动另一轮CPU完整训练。
## 2026-11-24 最新 MERFISH CARR 首次正式运行：FOV0 train Tangram CPU计算被KeyboardInterrupt中断，需先检查GPU可用性

- [USER_WINDOWS_RUNTIME_LOG] 首次`carr_reference_only_seqfishplus_batch.py --run`输出`TANGRAM SUBPROCESS PYTHON D:\ProgramData\miniconda3\envs\Tangram\python.exe`，`START FOV 0`后在`train_tangram.log`中确认`n_training_genes = 160`,`device = cpu`,`num_epochs = 500`,`mode = cells`,`density_prior = uniform`,训练Score连续`0.692 → 0.952 → 0.953`，随后`loss.backward()`内发生`KeyboardInterrupt`；用户上层栈在`subprocess.run`的`WaitForSingleObject`也收到`KeyboardInterrupt`。**这不是CUDA OOM证据，也没有任何外部5折完成或成绩**；原因仅能确定训练进程收到中断信号，不能假定用户按了Ctrl+C。
- [LAST_PREFLIGHT] Tangram Python先前实际`CUDA False`，所以当前映射走CPU。不应在首次map完成前声称完成或给耗时估计。第0折最初生成/准备子目录可能已存在，现有`--run --resume`设计能复用完整预测和不中断其余脚本，未完成的第0折训练需重跑。
- [NEXT] **先单条只读PowerShell诊断真实Tangram Python/Torch/CUDA build与NVIDIA驱动/显卡**，决定是否安全在该Python3.x环境单独安装匹配的GPU PyTorch或新建隔离env，保留目前CPU原runner和已有CTW结果；不要立即重跑CPU或改500epochs公平预算。若CUDA合适，优先在正式新5折开始前固定新环境路径、全5折同一GPU运行设置并记录；否则CPU中断可`--run --resume`恢复。
## 2026-11-24 MERFISH CARR外部批：用户Windows 5/5 dry-run PASS、Tangram CUDA False，正式模型仍未执行

- [USER_WINDOWS_PREFLIGHT] 在`cell2loc_env`调用`carr_reference_only_seqfishplus_batch.py --dry-run --data-root ...\MERFISH_Moffitt_2018\carr_sections_v1 --out-dir ...\CARR_MERFISH_Moffitt_sections_20261124_v1 --tangram-python ...\envs\Tangram\python.exe --density-prior uniform`：`TANGRAM_IMPORT_PASS D:\ProgramData\miniconda3\envs\Tangram\python.exe CUDA False`；`PLAN 5 held-out FOV x 2 Tangram fits = 10 new Tangram maps`；train 400 synthetic spots/fold；5fold皆`CHECK`通过（每折350 target bins/161 genes、生成池674/673/673/673/670、mapping池1011/1010/1008/1008/1006、15类别）；`DRY RUN PASS — no files written`。
- [BOUNDARY] 5折仅同一动物五切片，非5个生物学重复；预处理MERFISH X非raw counts，基线Tangram选`density_prior=uniform`，不运行RCTD/cell2location；Tangram当前CUDA不可用，正式10次将CPU执行，无可靠完成时间估计。
- [NEXT ONE USER WINDOWS STEP] 同一上次命令的全部选项，只把`--dry-run`变为`--run`：`& "D:\ProgramData\miniconda3\envs\cell2loc_env\python.exe" "D:\Research\st-deconvolution-research\CARR-lite-V2\experiments\carr_reference_only_seqfishplus_batch.py" --run --data-root "D:\Research\STdeconv_benchmark\data\external\MERFISH_Moffitt_2018\carr_sections_v1" --out-dir "D:\Research\STdeconv_benchmark\results\CARR_MERFISH_Moffitt_sections_20261124_v1" --tangram-python "D:\ProgramData\miniconda3\envs\Tangram\python.exe" --density-prior uniform`。外部实验尚未真正训练/评估，正式完成目标`BATCH FINISHED 5 FOV; 15 held-out method/FOV metric rows`，若中断请保留日志和目录，后续`--run --resume`。
## 2026-11-24 MERFISH新来源5个真实空间测试切片输入：用户Windows正式--prepare成功，下一步CARR只读预检

- [USER_WINDOWS_PREP_COMPLETED] 已运行`prepare_merfish_moffitt_external_sections.py --prepare`并实际返回`PREPARATION FINISHED 5 held-out sections`、`NO MODEL TRAINING DONE`；输出`D:\Research\STdeconv_benchmark\data\external\MERFISH_Moffitt_2018\carr_sections_v1`。5fold固定测试Bregma -29/-14/-4/11/26，每折1676–1685参考细胞、350目标空间bin、15有确信类别；合计1750 bins均属**同一动物**。详见[用户本机准备成功实录](CARR-lite-V2/experiments/records/2026-11-24_merfish_moffitt_section_inputs_prepared_complete.md)。
- [IMPORTANT] 之前用户一次`--prepare`碰到目标目录已有文件而拒覆盖；本次最新Windows标准输出明确成功，以最新原始实录为准，不猜测原因。MERFISH只有一个Animal_ID，未跨动物；表达来自预处理非raw整数counts，剔除Ambiguous后annotation-derived composition truth仅限确信细胞；**本次真正Tangram/CARR预测任务仍0/5**，无JSD/AUPRC。
- [NEXT ONE WINDOWS COMMAND] `& "D:\ProgramData\miniconda3\envs\cell2loc_env\python.exe" "D:\Research\st-deconvolution-research\CARR-lite-V2\experiments\carr_reference_only_seqfishplus_batch.py" --dry-run --data-root "D:\Research\STdeconv_benchmark\data\external\MERFISH_Moffitt_2018\carr_sections_v1" --out-dir "D:\Research\STdeconv_benchmark\results\CARR_MERFISH_Moffitt_sections_20261124_v1" --tangram-python "D:\ProgramData\miniconda3\envs\Tangram\python.exe" --density-prior uniform`。只读预检5fold CSV与真实Tangram运行环境，并检查原CARR代码存在，预期`DRY RUN PASS — no files written`；有错误后再修复，不直接启动长训练。别改已完成CTW24/24结果。
## 2026-11-24 MERFISH跨切片独立来源外部试验：5/5 Windows dry-run PASS，下一步仅--prepare数据、不训练

- [USER_WINDOWS] 73,655细胞、1动物、12 Bregma、16类别(含9,282 Ambiguous)的Moffitt预处理H5AD完成本机跨切片dry-run；固定留出第0/3/5/8/11个Bregma（-29/-14/-4/11/26），每折1676–1685训练切片参考、350真实坐标格网分箱、15有确信类别，未知Ambiguous在这些bin中分别544/340/331/398/418；`DRY RUN PASS — no files written; no model training`。严格外部**独立来源**但非跨动物重复，1750个bins不能当1750个生物学重复。详见[预检终端归档](CARR-lite-V2/experiments/records/2026-11-24_merfish_moffitt_single_animal_section_holdout_preflight_pass.md)。
- [NEXT ONE STEP] Windows使用已经拉取的`CARR-lite-V2/experiments/prepare_merfish_moffitt_external_sections.py --prepare`写五组`held_out_FOV0..4` CSV至`D:\Research\STdeconv_benchmark\data\external\MERFISH_Moffitt_2018\carr_sections_v1`，仅备数据；**尚无真正外部模型训练、预测或指标**。生成成功后再配置沿用CARR reference-only训练命令（预处理MERFISH优先`--density-prior uniform`，单独output目录并先dry-run）。不得删除已成功CTW24任务或将PREP通过误认实验完成。
## 2026-11-24 MERFISH独立来源下载实测：仅一个Animal_ID，不可跨动物；CARR真实空间跨切片留出输入生成器已提交，Windows待dry-run

- [USER_WINDOWS_SOURCE_INSPECTION] Moffitt2018 Squidpy 73,655cells×161genes MERFISH H5AD已下载、`SOURCE INSPECTION PASS`；`Animal_ID unique 1` (73655个都为1)、`Bregma unique 12`、`Cell_class unique16`含`Ambiguous`9282 cells、`SPATIAL 73655/73655 finite XY`；**无法使用该H5AD进行跨动物独立验证**。12个Bregma为一只动物的不同section，不等价独立供体。
- [NEW CODE NOT RUN] [Moffitt MERFISH外部真实空间bins生成器](CARR-lite-V2/experiments/prepare_merfish_moffitt_external_sections.py) 和 [完整冻结方案](CARR-lite-V2/experiments/records/2026-11-24_merfish_moffitt_single_animal_section_holdout_preparation_ready.md)已提交。按固定Bregma序号0/3/5/8/11作5个外层leave-one-section-out测试，参考只取其它11sections且每已知细胞类上限120；bin网格宽度仅从训练切片细胞(x,y)密度估算，目标切片bin选择只用所有细胞的坐标/占据数而非标签；真值是作者已确信细胞类的空间bin计数占比，Ambiguous排除且逐fold记录未知细胞量；预处理`adata.X`求和不声称raw RNA counts。
- [CARR BACKWARD-COMPATIBLE PATCH] 已完成seqFISH+的`carr_reference_only_seqfishplus_batch.py`新增可选`--density-prior uniform`，默认仍为旧RNA-count-prior，不修改历史已完成结果。预处理MERFISH不能直接以X totals代替真实分子数估计Tangram空间密度；后续若开展外部CARR，将统一设uniform并清楚标为另一数据域。
- [IMPORTANT] 用户贴日志未包含`EXPRESSION`抽样或`layers/raw`字段；新源只标为preprocessed，未证原始counts；**外部5切片CARR新实验尚未开始**。该数据属于新的研究及成像技术来源，但只有1个animal，定量结果将是annotation-derived spatial aggregate的探索性测试，不能冒充多动物泛化。
- [NEXT SINGLE WINDOWS STEP] git pull更新后 `& "D:\ProgramData\miniconda3\envs\cell2loc_env\python.exe" "D:\Research\st-deconvolution-research\CARR-lite-V2\experiments\prepare_merfish_moffitt_external_sections.py" --dry-run`，预计SOURCE/X SAMPLE、5FOLD READY、DRY RUN PASS。若预处理X为负/不合适、特定section无法形成足够空间bins则报告失败且不强行处理。用户想先完成验证最后集中审计，不重跑此前CTW 24基线。
## 2026-11-24 当前唯一待做：第二独立数据来源 Moffitt 2018 真实MERFISH首次下载/预检（尚未运行）

- [PUBLIC_VERIFIED] Squidpy官方预处理MERFISH mouse hypothalamus，`73,655 cells × 161 genes`，动物ID、空间(x,y)、Cell_class、Bregma与批次信息已由官方文档公开说明；来源Moffitt et al. 2018（Dryad`10.5061/dryad.8t8s248`），Squidpy/figshare公共直链`https://ndownloader.figshare.com/files/28169379`约49.2MB。**原Dryad数据的部分表达单位是cell-volume-scaled density/fluorescence，不可推定为原始count**，必须先看到h5ad表达layer及抽样值，不直接强行喂入RCTD/cell2location。
- [CODE_READY_NOT_RUN] 新增[MERFISH自动下载/检查脚本](CTW-RF/experiments/external_merfish_moffitt_source_inspection.py)与[实验选择/边界/设计记录](CTW-RF/experiments/records/2026-11-24_external_merfish_moffitt_source_selected_pending_windows.md)。Windows用户只需一次`git pull`+使用已存在`D:\ProgramData\miniconda3\envs\cell2loc_env\python.exe`运行`--download`，保存独立数据在benchmark外部目录并输出`source_inspection.json`、动物数/类分布/raw count风险；无模型运行。**还没有获取、解析或评测新MERFISH数据**。
- [DESIGN_NEXT] 如果多个动物有足够标签分布，则独立按Animal_ID留出测试动物，reference与calibration animals不交叉；测试动物每张切片按真实空间坐标bin合成spot并用源作者cell labels构造annotation-derived composition。重点是CARR reference-only rare metrics的独立外部验证；CTW若做则训练本数据匹配方法池并冻结权重。不能重复上一批24任务，也不能混淆不同论文/真值来源；主要缺项从原先算法CPU重训转为外部定量验证及最终统计/创新性审查和写作。
- [NEXT POWERSHELL] `git -c http.proxy=http://127.0.0.1:7897 -C "D:\Research\st-deconvolution-research" pull --ff-only; if ($LASTEXITCODE -eq 0) { & "D:\ProgramData\miniconda3\envs\cell2loc_env\python.exe" "D:\Research\st-deconvolution-research\CTW-RF\experiments\external_merfish_moffitt_source_inspection.py" --download }`; 预期`SOURCE INSPECTION PASS`且无任何方法训练。用户仍Windows手动运行，ChatGPT不控制本机。
## 2026-11-24 最新：CTW原六方法无来源细胞重叠54行指标已由用户Windows读取关键24行，主对照结果固定

- [USER_WINDOWS_CSV_READOUT] `heldout_metrics_by_scenario_pool.csv` **TOTAL METRIC ROWS:54**；按每场景×方法池，用户报告EqualWeight/GlobalStacking/CTW_SoftOpt及同池按测试JSD最低选出的单方法共24行。真实原数、六组百分比及明确负结果见[完整对照记录](CTW-RF/experiments/records/2026-11-24_six_original_baselines_heldout_full_comparison_from_user_csv.md)；助手尚未下载全部54行源CSV。
- [RESULT] CTW SoftOpt JSD对GlobalStacking **6/6组合更低**（改善1.772%、4.869%、4.749%、2.175%、4.113%、3.715%），对同池测试JSD最佳单方法**6/6更低**，但测试后选最好单方法仅做描述性oracle基准。对EqualWeight **5/6**，负例`cell_uniform/strong2` EqualWeight .177836177 优于CTW .178680319。CTW matrix RMSE 对Global **4/6**更低（balanced/strong2、balanced/full6略差），aggregated-celltype RMSE亦4/6（balanced/strong2及cell_uniform/strong2略差）。
- [BEST IN THIS SUITE] natural cell_uniform/full6 CTW SoftOpt JSD .139747598, matrixRMSE .062084694，Global JSD .145139861，Tangram JSD .144008665。balanced expanded4 CTW JSD .210974484优于balanced full6 .213509624，更多方法未必更好。
- [INTERPRETATION LIMIT] 样本为同一cortex-SVZ来源的严格ID-disjoint synthetic train/test，不是独立动物/供体/技术平台；6组共享训练/测试与来源细胞，**6/6不能作为6个独立生物重复统计检验**，没有p值或普适优越性证明。以前旧6法同细胞重叠数据和DLPFC真实无比例真值不混入。完成24/24原始算法任务，结果冻结，不在当前测试上再调参。
- [NEXT] 按用户要求先补实验、最后统一审计。后续优先找另一个具备明确空间单细胞类型/真值的独立平台用于CARR与CTW适当验证，避免将`simMERFISH`当真实新平台。必要时一次性列出本地`data\MERFISH`/`data\seqFISH+`等目录；不要重新跑六法这一大批。
## 2026-11-24 CTW原六方法严格细胞来源隔离重跑：Windows正式全部完成，24/24成功、54测试结果行已生成

- [USER_WINDOWS_COMPLETED] `ctw_six_baselines_cell_disjoint_batch.py --run`：两场景balanced_celltype/cell_uniform×train/test×Tangram、RCTD、CellDART、CARD、cell2location、SPOTlight共24方法任务全部`DONE`，随后三方法池strong2、expanded4、full6×两场景全`EVALUATED`，最终终端：`BATCH FINISHED 2 scenarios, 24/24 base method runs, 6 matched pool evaluations; 54 held-out metric rows`。结果目录`D:\Research\STdeconv_benchmark\results\CTWRF_six_method_disjoint_20261123_v1`。逐项耗时/六组真实SoftOpt JSD [完整归档](CTW-RF/experiments/records/2026-11-24_six_original_baselines_cell_disjoint_batch_completed.md)。
- [6 SOFTOPT JSD] balanced: strong2 .225140 / expanded4 .210974 / full6 .213510；cell_uniform: strong2 .178680 / expanded4 .150113 / full6 .139748；六组SoftOpt optimizer fallback全部0。balanced中expanded4 JSD比full6低，自然频率中full6比expanded4低，不能宣称越多法越好。
- [DATA BOUNDARY] 419独立ID mapping reference、204 train donor、213 test donor，1,200 train/800 test伪spots/场景，六原始方法均重新实际运行且历史同源细胞重叠预测未混入。本批仍同一cortex-SVZ来源且伪spot重复取样donor细胞，**不是独立生物学重复或跨平台外部测试**。完毕后冻结测试结果、禁止后验调参。
- [NEXT ACTION] 用户Windows**只读**输出`heldout_metrics_by_scenario_pool.csv`的全部54行最基本scenario/pool/method/JSD/matrix_RMSE以与GlobalStacking、EqualWeight、单方法进行实际对照；本文件虽已生成，但助手尚未见具体内容，**不得臆造比较者分数/显著性**。不再重跑24任务。按用户意愿其余实验先完成、最终Claude系统审计。
## 2026-11-23 最新：原六方法严格来源细胞无交叉batch已在Windows完成全面dry-run（6/6 ENV PASS），正式24任务待用户执行

- [USER_WINDOWS_DRY_RUN] 两情景均`SOURCE READY`（1200train/800test spots, 419 reference,19 types），六算法原始runner SHA256全部PASS。绝对解释器环境：`ENV Tangram PASS`, `ENV RCTD PASS`, `ENV CellDART PASS`, `ENV CARD D:\R\R-4.5.1\bin\Rscript.exe PASS`, `ENV cell2location PASS`, `ENV SPOTlight PASS`；`DRY RUN PASS — no experiment outputs written`。详见[预检实测归档](CTW-RF/experiments/records/2026-11-23_six_original_baselines_dry_run_all_pass.md)。
- [ACTUAL RUN STATE] **24原始基础方法任务尚未启动，实测指标不存在；不得宣称六法重跑已完成**。下一用户唯一PowerShell命令`python "D:\Research\st-deconvolution-research\CTW-RF\experiments\ctw_six_baselines_cell_disjoint_batch.py" --run`，将按顺序进行两场景×train/test×六法，真正全部成功才3方法池评测并期望54 rows；`cell2location` 4×20000 map epochs CPU开销大，不预言时间；每任务状态自动存`baseline_task_status.csv`，失败保留log和workspace、后续`--run --resume`。遵从用户“先实验、最后集中审计”。
## 2026-11-23 最新：用户实际独立R 4.5.1已证实CARD/MuSiC/Matrix全TRUE；六法runner改为CARD直接Rscript，待最终Windows dry-run

- [USER_WINDOWS_DIRECT_R] `D:\R\R-4.5.1\bin\Rscript.exe`实际返回`R_VERSION=4.5.1 CARD=TRUE MuSiC=TRUE Matrix=TRUE`；伴随`RcppML::nmf`与`NMF::nmf`导入替换warning，但此probe退出成功，不能误当CARD包缺失。
- [CODE_COMMITTED_NOT_WINDOWS_RUN] [六基线批处理](CTW-RF/experiments/ctw_six_baselines_cell_disjoint_batch.py)新增`--rscript-card`默认该绝对路径，用独立R解释器probe + 运行原CARD泛用runner，其余五法环境及全部训练协议不变；run_config记录该路径以便恢复。具体记录[独立R环境及修复](CTW-RF/experiments/records/2026-11-23_card_standalone_R451_environment_repaired.md)。
- [NEXT ONE ACTION] Windows同步GitHub并`--dry-run`，查看CARD以独立R脚本出现PASS且其他五法也PASS，最终`DRY RUN PASS — no experiment outputs written`。正式原六法严格细胞无交叉24任务尚为0/24；不提前宣称安装或训练成功。用户要求先跑实验再系统审计。
## 2026-11-23 最新：六原始方法严格无交叉批dry-run环境错配；直接Python解释器补丁已提交，待Windows再次预检

- [USER_WINDOWS] 六runner hash与两场景来源输入均PASS，但env probe：RCTD/SPOTlight PASS；Tangram用`conda run`未导入tangram，CellDART缺keras，默认CARD/Cell2location虚拟环境名不存在。最新`conda env list`找到`Tangram`, `CellDART-GPU`, `cell2loc_env`, `RCTD`, `SPOTlight`，没有`CARD`命名环境。用户R包输出`CARD=FALSE MuSiC=FALSE`，对应检测环境行没贴全，不臆测另一R环境也缺包。
- [CODE_PATCH_NOT_RUN] [六法batch](CTW-RF/experiments/ctw_six_baselines_cell_disjoint_batch.py)已改：三个Python runner改用真实env下绝对python.exe（避免`conda run`与外层venv冲突），`cell2loc_env`和`CellDART-GPU`改为默认env名称，Conda程序改绝对路径，仍对全部六法进行导入预检；CARD缺失仍会明确失败，绝不跳过或假冒六法全成。[完整环境修复记录](CTW-RF/experiments/records/2026-11-23_six_methods_environment_repair_direct_interpreters.md)。
- [NEXT ONE COMMAND] 用户Windows `git pull --ff-only`后再次`python ...ctw_six_baselines_cell_disjoint_batch.py --dry-run`，直接报告6条ENV PASS/FAIL，**正式新六法仍0/24**。不安装或擅自启动训练。
## 2026-11-23 六原始baseline无细胞重叠批：Windows环境预检失败（正式24任务尚未启动）

- [USER_WINDOWS_STDOUT] `ctw_six_baselines_cell_disjoint_batch.py --dry-run`确认两情景1200 train + 800 test、419 reference、19类别，六个runner的SHA256均`PASS`。
- [ENVIRONMENT] 显式Conda路径修正之后环境probe：`RCTD RCTD PASS`、`SPOTlight SPOTlight PASS`；`Tangram Tangram FAIL: ModuleNotFoundError: No module named 'tangram'`（曾有**直接调用**`D:\ProgramData\miniconda3\envs\Tangram\python.exe`成功导入tangram的用户日志，需检查`conda run`与绝对解释器差异）；`CellDART CellDART FAIL`在`C:\Users\Hisery\CellDART\da_cellfraction.py`导入keras失败；`CARD CARD FAIL: EnvironmentLocationNotFound`；`cell2location Cell2location FAIL: EnvironmentLocationNotFound`。实际已启动六方法24任务=0，不能把源数据预检视为运行完成。
- [NEXT ACTION] Windows一条只读PowerShell输出所有Conda环境及Tangram绝对Python import，帮助定位CARD/cell2location是否在别的现有环境，不安装不动现有实验文件；然后再改批处理执行器/预检逻辑，不强行`--run`。按用户要求先解决运行阻塞、完整研究审计仍后置。
## 2026-11-23 新阶段：CTW六种原始baseline runner源码已收齐，严格source-cell-disjoint 24任务batch已提交，Windows仍未运行

- [USER_UPLOADED_SOURCE_READ] 用户实际Windows`CTW_six_method_runners.zip` (30387 bytes)已上传、解压、读取；确定六种实际runner入口都支持同一`--base_dir`输入契约：Tangram/Python、RCTD/R、CellDART/Python、CARD/R、cell2location/Python、SPOTlight/R。六个实际runner上传源码SHA256冻结在新batch`RUNNERS`中；旧52scenario wrapper仅用于理解参数，不被误当主方法。
- [CODE_READY_NOT_RUN] 新建[ctw_six_baselines_cell_disjoint_batch.py](CTW-RF/experiments/ctw_six_baselines_cell_disjoint_batch.py)和[冻结协议/上传源码证据](CTW-RF/experiments/records/2026-11-23_six_original_methods_cell_disjoint_runner_ready.md)。以**此前已完成**`CTWRF_cell_disjoint_20261123_v1`作为唯一来源，复用严格reference419/train donor204/test donor213、均衡vs自然频率两个场景1200 train/800 test；将每场景×train/test的四种纯输入CSV复制进**新独立结果目录**，六方法全部重新预测=24基础任务；全部成功后拟合3方法池strong2/expanded4/full6的五种固定融合控制，测试来源细胞不重叠共54持出测试metric rows。绝不混用旧重叠参考预测；不声称新结果已生成。
- [AUTO PREFLIGHT] `--dry-run`检查源细胞不重叠、真实input manifest与用户ZIP源码hash、6个Conda环境真实导入Tangram/spacexr/CellDART/CARD/MuSiC/cell2location/SPOTlight，**无需人手逐文件审核**；无输出写盘，缺包/错误环境名直接报告；`--run`执行、`--run --resume`断点续跑，逐method日志、无效输出隔离留档。**预计最大的计算开销来自cell2location原版CPU四次20k mapping epoch**，不要给运行耗时承诺。
- [NEXT ONE COMMAND] Windows PowerShell：`git -c http.proxy=http://127.0.0.1:7897 -C "D:\Research\st-deconvolution-research" pull --ff-only; if ($LASTEXITCODE -eq 0) { python "D:\Research\st-deconvolution-research\CTW-RF\experiments\ctw_six_baselines_cell_disjoint_batch.py" --dry-run }`。若`ENV FAIL`请贴日志，勿安装软件或直接run。用户要求先补实验再系统审计。六法全跑通前状态为NOT_RUN。
## 2026-11-23 最新：CTW DLPFC 12片真实应用正式完成，全部96种slice-method预测已生成

- [USER_WINDOWS_RUN] 以`--dry-run --resume`及`--run --resume`正式完成12/12张DLPFC Visium切片，终端`BATCH FINISHED 12 DLPFC slices; 96 slice-method prediction matrices`，输出`D:\Research\STdeconv_benchmark\results\CTWRF_DLPFC_multislice_20261123_v1`。完整实测[12切片分项记录](CTW-RF/experiments/records/2026-11-23_dlpfc_12slice_batch_complete.md)。
- [COVERAGE] 原H5 spots共47681，实际有539共有基因可预测47679（151508、151510各零表达spot 1个被明确排除及写入文件），其中层标签匹配47327；3NNLS+5融合/控制共96个预测矩阵；人工marker20面板zero NNLS于571个spot（~1.20%可预测spots）回退NNLS_all；top300回退0。synthetic calibration SoftOpt optimizer fallback0。
- [BOUNDARY] 该批只是一套参考+NNLS3基础策略+融合5策略的真实Visium切片**外部应用**，**绝无真实细胞组成比例真值**，所以不能报告真实spots的JSD/RMSE或称验证定量准确度；现有DLPFC层标签只能做生物合理性/层富集描述性比较。不是原来6方法都重新在12张切片跑。12张切片不是12独立供体。
- [LOCK] 12片完成，暂不重跑、不后验调参，用户要求先实验后综合审计。下一项候选优先**原CTW六基础法严格参考/伪spot来源细胞隔离下的重训**；若旧5法runner和R/Python依赖缺失，则必须坦诚报告无法全量复跑，再推进另一独立有真值的数据集或mouse Visium外部应用。
## 2026-11-23 DLPFC12切片批：151507完成，151508因1个共享基因零表达spot中断，补丁已提交待恢复

- [USER_WINDOWS_RUN] 首次修复NNLS_marker20低信号回退后，DLPFC synthetic calibration完成SoftOpt fallback0；151507实测`COMPLETED SLIDE 151507 spots 4226 labeled 4221 marker_fallback 69 top300_fallback 0 seconds 0.586`；仅151507已完成，**12切片批尚未完成**。
- [ERROR] 151508于`read_selected_h5`报`Zero shared-gene total for 1 spots`，说明539共有基因的测得表达某一spot总量为0，不能生成有依据的细胞比例。
- [CODE_COMMITTED_NOT_RUN] 新补丁在读H5后自动将零共有基因总量spot从预测中排除，在`zero_shared_gene_excluded_spots.csv`记录barcode/原因；`slide_summary.json`新增总spot、有效预测spot、排除spot数量。原H5不改，已完成151507结果不改。dry-run新增3spot人工零行冒烟验证；run_config不变可`--run --resume`。具体见[失败与恢复记录](CTW-RF/experiments/records/2026-11-23_dlpfc_151508_zero_shared_genes_resume_fix.md)。
- [NEXT SINGLE ACTION] 用户Windows同步git后`--dry-run --resume`通过才`--run --resume`，应打印`REUSE COMPLETED SLIDE 151507`，151508排除1spot后继续。无需删除结果、也无需另起重复实验；最终审计后置。
## 2026-11-23 最新：DLPFC 12片正式首跑在151507的NNLS_marker20零解中断；已提交固定fallback补丁待Windows恢复

- [USER_WINDOWS_RUN_STDOUT] 合成train/check阶段成功，终端`CALIBRATION synthetics checked; SoftOpt fallback 0`；`START SLIDE 151507`随后在`nnls_predict`报`ValueError: NNLS zero solution: NNLS_marker20, spot AACTTTCTCGATCATG-1`。**真实Visium 12片推断尚未有任何完成切片**，不得归档为已完成。
- [CODE_FIX_COMMITTED_NOT_RUN] [DLPFC多切片batch](CTW-RF/experiments/ctw_dlpfc_multislice_application_batch.py)修复有限marker/top300面板zero NNLS的处理：固定使用同spot的全539共有基因`NNLS_all`作为有限面板回退；若全基因也零则保留失败。每spot诊断输出`nnls_panel_fallback_spots.csv`，每片输出fallback总数及按方法拆分；新增`--dry-run --resume`强制silent-marker smoke测试不写盘，不改run_config可恢复首次中断数据。未在Windows执行补丁，真实fallback频次未知。[失败+方案记录](CTW-RF/experiments/records/2026-11-23_dlpfc_first_run_marker20_zero_fallback_fix.md)。
- [NEXT SINGLE ACTION] Windows一条PowerShell先git pull成功再`--dry-run --resume`；dry-run成功时同命令继续`--run --resume`。原输出目录保留，不删数据不覆盖旧研究；若失败贴完整异常继续定位。研究者要求先完成实验，最后集中审计。
## 2026-11-23 最新下一批：CTW DLPFC 真实多切片外部应用脚本已创建GitHub，等待用户Windows同步/预检

- [USER_WINDOWS_DIRECTORY_LIST] `D:\Research\real_DLPFC\candidate_inputs`现有reference_70_expression_logcounts/labels与真实Visium候选表达/metadata；`D:\paper\ST_Benchmark_Planning\mvp\data`已显示151507/151508/151509/151510的filtered_feature_bc_matrix.h5及manual_layer_annotations/spots_aligned；其它8张有无必须由新脚本自动发现，**不得预称12张均存在**。
- [CODE_COMMITTED_NOT_RUN] [CTW DLPFC多切片batch](CTW-RF/experiments/ctw_dlpfc_multislice_application_batch.py)、[冻结实验方案](CTW-RF/experiments/records/2026-11-23_dlpfc_multislice_external_application_protocol.md)已提交。支持`--dry-run`预检全部实际发现切片H5、sc参考ID/共有基因、分层覆盖与小型NNLS冒烟，无盘写；`--run`先按类拆source-cell-profile/train donor/check donor，固定三种reference-only NNLS基线及GlobalStacking/CTW三种类别级权重，再统一应用全部DLPFC实际切片、导出完整spot×type预测和L1–L6/WM分层汇总；`--resume`按run_config匹配保护文件。
- [BOUNDARY] 此批不是历史6基础方法在12张切片的新训练；只是三NNLS变体+5汇总/融合策略，真实Visium没有composition真值，不能报道真实spot的JSD/RMSE；只有从同一sc来源生成的内部留出synthetic spot计算对应指标，明确synthetic-only。用户强制“先跑完，最后审计”，不做碎片审查。
- [NEXT SINGLE WINDOWS COMMAND] `git -c http.proxy=http://127.0.0.1:7897 -C "D:\Research\st-deconvolution-research" pull --ff-only; if ($LASTEXITCODE -eq 0) { python "D:\Research\st-deconvolution-research\CTW-RF\experiments\ctw_dlpfc_multislice_application_batch.py" --dry-run }`，预期`PREFLIGHT`、SLIDE记录、SMOKE PASS、DRY RUN PASS；缺依赖或输入不符直接保留异常以便修复，**正式运行尚未发生**。
## 2026-11-23 最新：CTW cell-disjoint补充实验正式运行完成，锁定结果并推进DLPFC批应用

- [USER_WINDOWS_RUN] `ctw_cell_disjoint_reference_batch.py --run`：836 cells、10000 genes、19 types，reference419/train donor204/test donor213，5类L12/L16/L17/L4/L8在train/test无成员。balanced与cell_uniform各重跑Tangram train/test（四次映射均DONE），16 method-scenario评测行全成功，SoftOpt fallback 0，结果`D:\Research\STdeconv_benchmark\results\CTWRF_cell_disjoint_20261123_v1`。[全部原始终端表与负结果](CTW-RF/experiments/records/2026-11-23_cell_disjoint_3baseline_full_run_completed.md)。
- [BALANCED] SoftOpt JSD .254912/matrixRMSE .083280/aggRMSE 1.348836；GlobalStacking .263915/.084946/1.420992；**InvRMSE_p2 JSD .249645 优于SoftOpt**，应保留反例。
- [NATURAL] SoftOpt JSD .143227/matrixRMSE .062353/aggRMSE .959604；Global .146024/.062554/.966025；Tangram JSD .144009，SoftOpt优势仅0.000782，避免夸大。
- [LIMITATION] 新实验只重新运行Tangram/NNLS_500/NNLS_marker20三个基础方法，**不是旧6法全部去重叠重跑**；来源细胞组互斥，但均同一cortex-SVZ样本/域，不能称独立生物学复现。伪spot内部及组内可重复抽细胞。
- [USER_WORKFLOW] 先完成实验再集中审计，不在本批测试上重复调参或做碎片审查。下一批转向**CTW DLPFC 12切片应用**，优先找已存在的`D:\Research\real_DLPFC`和`D:\paper\ST_Benchmark_Planning\mvp\data`里可复用的输入及脚本，再创建一键批处理；尽量把检查集成dry-run，用户Windows一次一个短步骤。无真实组成真值的切片不计算反卷积RMSE/JSD。

## 2026-11-23 下一批已写好：CTW-RF细胞ID三组隔离的补充3基线实验（未运行）

- [USER_DIRECTIVE] 先跑完实验再系统审计。按此要求直接编写并提交[CTW reference-cell-disjoint补充batch](CTW-RF/experiments/ctw_cell_disjoint_reference_batch.py)和[冻结协议](CTW-RF/experiments/records/2026-11-23_cell_disjoint_3baseline_supplementary_batch_protocol.md)，**Windows还未同步/预检/运行，绝对没有此批新指标**。
- [PROTOCOL] 从`data\groundtruth\self_benchmark_cortex_svz`原始single-cell引用按类别拆成互不交叉的mapper reference/train donor/test donor；balanced_celltype与cell_uniform两个场景，每场景1200个train+800个test合成8细胞spot；用同一reference重新训练Tangram（专用Conda Python3.7，500epochs/3000genes，每场景train/test分别拟合）和参考式NNLS_500/NNLS_marker20；训练折真值训练GlobalStacking/CTW_SoftOpt/HardSelect/InvRMSE，独立来源细胞的test spot上评估，共3基础+5融合=8方法×2场景16行。测试cell IDs与reference及训练伪spot donor互斥，组内spot重复使用细胞，非独立生物重复。
- [LIMITATION] 此实验**不等于旧六种反卷积基础法的完全无交叉重跑**，因为研究仓库没有保存其余5法完整run入口。旧6法重跑和新平台外部验证仍留队列；不能拿旧预测与新无交叉参考混合比较或声称已经解决全6法问题。
- [NEXT SINGLE ACTION] Windows用一条PowerShell拉GitHub后立即执行`ctw_cell_disjoint_reference_batch.py --dry-run`，检查Tangram导入、数据拆分、两种采样内存冒烟与NNLS，不写盘；通过后下一轮再单条`--run`批量运行四次Tangram和所有对照。若报错保留日志。
## 2026-11-23 最新：Visium四份CSV已读两行，mouse-brain外部应用候选（完整对齐待核）

- [USER_WINDOWS_READONLY] `data\visium\sc_mousebrain.csv` 2081.93MB：cell×12819genes、第一列5705STDY8058285_...；`sc_celltype.csv` 1.77MB标注`annotation_1`首例Astro_AMY；`st_count.csv` 161.12MB：gene×2576spots（需要转置）；`st_location.csv`约0.07MB列为spot ID、row、col。共享基因前两行可见Xkr4/Gm1992，但**完整集合、spot对齐和真值尚未验证**。[逐文件证据与外部来源线索](CARR-lite-V2/experiments/records/2026-11-23_visium_external_dataset_schema_first_read.md)。
- [EXTERNAL_SOURCE_HYPOTHESIS] cell2location官方小鼠脑教程使用相邻切片snRNAseq/Visium，BayraktarLab Github discussion列有5705STDY8058285样本；因此本地sc ID与公开cell2location数据存在强线索，但**本地Visium空间数据对应哪张具体切片尚不能据此断定**。
- [NEXT SINGLE ACTION] Windows只读、内存友好检查：仅读取sc_mousebrain的表头（2GB矩阵不全载）、st_count的第一列和表头、坐标文件和细胞标签文件；报告gene交集、spot/coords匹配、重复ID、标签类别数。进一步设计跨平台外部应用前先确认定量真值是否存在，不能用模型输出当真值。
## 2026-11-23 最新：CARR reference-only 5FOV完整逐折结果+全部负指标已经核对

- [USER_WINDOWS_CSV_SUMMARY] 用户贴出`all_fov_metrics.csv`15行、`paired_fov_differences.csv`10行，已逐项转录为[五FOV全部配对证据记录](CARR-lite-V2/experiments/records/2026-11-23_reference_only_seqfishplus_all_fov_paired_confirmed.md)。不是助手实际读取本地CSV字节。
- [RESULT] Gate_a50对同一reference匹配的Tangram：singleton-vs-zero AUPRC **5/5 FOV改善**、matrixRMSE **5/5改善**、mean_spot JSD **4/5改善**（FOV0 +0.000109微幅恶化）、singleton RMSE **2/5改善**（FOV0 +.003153、FOV2 +.000895、FOV4 +.004211恶化）。
- [SIMPLE_BASELINE] AbundanceOnly同样有JSD **5/5改善**、matrixRMSE **5/5改善**、singleton AUPRC **5/5改善**，singleton RMSE仅2/5改善；Gate a50的JSD仅FOV1优于AbundanceOnly，在其余4个FOV更差；门控分支不能被称为全部增益的必要原因。
- [METHOD_BOUNDARY] 5FOV不等于5独立供体；70spots是位置引导细胞聚合而非物理测得spot；singleton_vs_zero_AUPRC不等价所有rare-positive检测；参考训练来自同源seqFISH+单细胞，不是独立scRNA测序平台。不得就相关FOV直接做独立生物重复显著性宣称或挑选性报结果。
- [NEXT] 用户要求先完成剩余研究实验、Claude最终集中方法/论文审计；**当前reference-only FOV结果固定，不再此数据集反复尝试调参**。下一步应盘点可用于真正外部验证的现存独立数据（有实际参考、组成真值和跨类型基因支持时才能定量验证），或CTW真实切片定性泛化，不能臆造数据/实验结果。无需重新跑已完成的CARR12、CTW36/9、EnDecon和本批5FOV。

## 2026-11-23 最新：CARR reference-cell-only 5FOV整批全部成功，性能增益有限且有负指标

- [USER_WINDOWS_RUN_LOG] 使用Tangram专用Python3.7 CPU环境、CARR主Python3.10完成`carr_reference_only_seqfishplus_batch.py --run --resume`；终端`BATCH FINISHED 5 FOV; 15 held-out method/FOV metric rows`，结果位于`D:\Research\STdeconv_benchmark\results\CARR_reference_only_seqfishplus_20261123_v1`。[真实汇总和FOV2–4日志](CARR-lite-V2/experiments/records/2026-11-23_reference_only_seqfishplus_batch_complete.md)。
- [RESULT] 5FOV等权均值 Tangram_reference_matched JSD .431365/matrixRMSE .099243/singleton_RMSE .131094/singleton_vs_zero_AUPRC .227871/AUROC .644309；CARR_reference_only_Gate_a50 分别 .423617/.097243/**.132314（恶化）**/.261662/.668072；AbundanceOnly .422088/.097947/.131216/.259739/.667002。零位点预测均值Tangram .035435、Gate .035628（略恶化）、AbundanceOnly .035054。Gate JSD改善约1.8%，AUPRC相对提升约14.8%，但比AbundanceOnly JSD稍差。需要保持所有负结果和对照公平性解释。
- [PENDING_READ] FOV2/3/4 Gate JSD和AUPRC改善，**FOV0和FOV1逐折原始CSV尚未读取**；不能声称5/5 FOV全部方向一致。下一步单条Windows只读命令读取`all_fov_metrics.csv`和`paired_fov_differences.csv`，确认逐折负结果和方向计数。
- [BOUNDARY] 本次参考细胞来自seqFISH+相同数据来源，测试70spots为spatially-informed pseudo-spots，非独立真实捕获spot；5FOV不等于5独立供体，400合成训练spots也非独立生物样本；与旧五FOV使用其它FOV目标真值训练的实验存在参考拆分及Tangram重训练等多处变量差异，不用旧绝对均值作唯一因素因果推断。
- [WORKFLOW] 初次因`.venv`缺tangram失败，修复专用解释器后成功；保留此前失败日志。用户仍计划先补完实验后交Claude集中审计；后续优先新外部验证及独立来源，不重新跑CTW36/9及CARR12已完成批次。

## 2026-11-23 最新：CARR reference-only新实验首次FOV0因Tangram导入失败中断，独立解释器/恢复补丁已提交

- [USER_WINDOWS_ERROR] 初次`--run`在`START FOV 0`后，Tangram子进程导入阶段报`ModuleNotFoundError: No module named 'tangram'`。实际子进程错误使用`D:\paper\ST_Benchmark_Planning\mvp\.venv\Scripts\python.exe`，非Tangram专用环境。尚未完成任何映射训练或5FOV评价；保留已生成的FOV0合成spot数据和`run_config.json`。
- [USER_WINDOWS_CHECK] 用户在Windows明确运行`D:\ProgramData\miniconda3\envs\Tangram\python.exe`并得到`Tangram import PASS; CUDA: False`，可以单独用于Tangram子进程，但该环境当前看起来只运行CPU（不保证GPU）。[失败记录与修复](CARR-lite-V2/experiments/records/2026-11-23_reference_only_first_run_python_environment_failure.md)。
- [CODE_COMMITTED_NOT_USED] 对[CARR批处理脚本](CARR-lite-V2/experiments/carr_reference_only_seqfishplus_batch.py)增加`--tangram-python`，将CARR主环境与Tangram子解释器分离；允许`--dry-run --resume`对现有run_config检查解释器依赖，`--run --resume`时单独记`tangram_python_runtime.json`以保护既有run_config、拒绝未知环境混用。修复提交已在GitHub，**尚未在Windows同步/运行修复版**，不宣布修好或完成结果。
- [NEXT SINGLE ACTION] Windows一条PowerShell先Git pull成功后执行`--dry-run --resume --tangram-python "D:\ProgramData\miniconda3\envs\Tangram\python.exe"`；若成功下一轮再`--run --resume`，不删除目录或重跑旧已完成实验。
- [SCIENCE] 既有5 FOV/70 spots源于同源seqFISH+空间单细胞重构，非独立生物学重复；本次实验状态FAIL/REPAIR_PENDING，无可用新性能结果。

## 2026-11-23 最新：CARR五FOV reference-cell-only训练批处理已创建GitHub，等待Windows预检

- [USER_PASTED_SOURCE] 用户提供`D:\Research\STdeconv_benchmark\methods\Tangram\run_tangram_self_benchmark.py`完整源码，确认Tangram的实际4文件输入及`map_cells_to_space`调用、3000基因选择和现有预测输出接口。见[新方案说明](CARR-lite-V2/experiments/records/2026-11-23_reference_cell_only_5fov_batch_protocol.md)。
- [CODE_COMMITTED_NOT_RUN] 新建[CARR参考细胞合成训练→留出seqFISH+五FOV批处理](CARR-lite-V2/experiments/carr_reference_only_seqfishplus_batch.py)：每outer fold参考细胞按类拆成generator与mapping细胞不重叠，固定400个6–12细胞训练伪spots（自然/稀有富集各50%），用相同mapper分别对训练伪spot与留出目标FOV重跑Tangram（总计划10次Tangram映射），用原CARR三分支12特征+HGBC固定marker40/confusion3/Gate_a50训练和推理。测试FOV真值仅在三种预测输出后用于评价；每FOV单独日志和结果，非空输出目录禁止覆盖，可--resume。
- [SCIENTIFIC_BOUNDARY] 这里的“reference-only”不等同独立scRNA测序平台，因为参考细胞仍来自seqFISH+来源；测试70spot仍为按真实空间单细胞网格汇聚的pseudo spots，不是物理捕获spot；5 FOV不等于5独立供体。原始旧CARR FOV基线参考设置与新matched Tangram不完全相同，不直接用旧baseline效应比较归因。训练400伪spots复用generator细胞，是合成增强并非独立样本。
- [STATE] 新批脚本仅提交GitHub，**Windows尚未git pull/--dry-run/--run；没有任何新CARR reference-only真实数据泛化实验结果**。不推断新实验改善，静态语法也需通过用户预检确认。
- [NEXT SINGLE ACTION] Windows一条PowerShell先`git pull --ff-only`，拉取成功则执行`python ...\CARR-lite-V2\experiments\carr_reference_only_seqfishplus_batch.py --dry-run`。通过后再单条`--run`批量完成5折；失败贴原始日志，保护已有CARR/CTW结果。
- [WORKFLOW] 用户已决定批量做完计划实验，最后由Claude集中全面审计；当前保留必要数据/标签边界和失败记录。

## 2026-11-23 最新：已收到完整seqFISH+ CARR五FOV runner，reference-only训练仍缺Tangram生成接口

- [USER_PASTED_SOURCE] 用户已上传本地`run_carr_lite_v2_seqfishplus_5fold.py`完整`Get-Content -Raw`结果；在助手容器提取shebang至if-main并`compile()`语法检查PASS。完整来源与C3实施方案见[源码阅读与下一批实验计划](CARR-lite-V2/experiments/records/2026-11-23_seqfishplus_runner_source_received_deployment_plan.md)。
- [METHOD_FINDING] 原runner的外层FOV留出，是**从其它FOV已知目标组成标签构造训练候选**，不是原计划C3的reference-only单细胞模拟伪spots训练。必须另造训练伪spot并为它生成同协议基础Tangram预测后才能训练CARR。原runner读取现成`predictions/Tangram_self_benchmark.csv`，不包含Tangram计算代码；不可用理想预测+加噪/NNLS代替并宣称同基线公平。
- [NEXT SINGLE ACTION] Windows一条只读PowerShell`Get-Content -LiteralPath "D:\Research\STdeconv_benchmark\run_tangram_seqfishplus_5fold.py" -Raw`取得当前Tangram生成代码，再一次性编排5个holdout FOV的模拟spot参考训练和测试。**尚未提交/运行reference-only新实验**；旧FOV批结果不要覆盖、旧模拟CTW/CARR不重跑。
- [BOUNDARY] 参考细胞来自seqFISH+同域已有数据，不等于独立外部scRNA-seq平台；5FOV/70人工聚合spots不是5独立供体/70生物学样本。用户决定最终Claude集中审计，现阶段维持输入/标签隔离后优先实验。
## 2026-11-23 最新：EnDecon聚合核心权重与三种简单对照已从Windows CSV读取，准备CARR真实FOV下一批实验

- [USER_WINDOWS_CSV_SUMMARY] EnDecon聚合移植的`endecon_weights_by_pool.csv`、`ensemble_metrics_by_pool.csv`、`endecon_diagnostics_by_pool.csv`由用户Windows命令读出。详见[完整权重、指标和诊断记录](CTW-RF/experiments/records/2026-11-23_endecon_weights_aggregation_console_results.md)。
- [FINDING] strong2的cell2location权重为**0.880797**（CARD仅0.119203），二基线加权中位数直接输出cell2location预测，JSD **0.098996**、RMSE **0.056752**；**这不是带来额外改善的新融合**。expanded4 CARD权重0.480304、cell2location 0.287698；full6方法权重均较分散、最大RCTD0.228215。
- [REAL_NEGATIVE] full6的EnDecon移植版JSD **0.233707**、RMSE **0.073754**，不如普通坐标中位数**0.216576/0.070923**，也不如等权均值**0.160047/0.058340**；这说明该实现对当前基础池可能很敏感，但具体原因未经逐celltype复核，不可作为算法普遍劣势。三个pool均3轮收敛（lambda347.666/1120.918/1384.483）；移植版聚合运行仅0.0078–0.0229秒、不含基线训练。
- [METHOD_BOUNDARY] CTW SoftOpt与EnDecon存在监督信息不对称：CTW使用fold训练真值，EnDecon使用全体spot预测无监督聚合；本次并未运行EnDecon作者完整R管线。用户另行贴出`E4_GITHUB_URL`指向`Hisery123/st-clustering-research`，这是不同项目，不要混为本研究数据。
- [NEXT SINGLE ACTION] 为继续用户指定**CARR scRNA-only参考构建伪spot训练→留出seqFISH+ FOV验证**路线，需要先读取用户Windows本地尚未归档的`D:\Research\STdeconv_benchmark\run_carr_lite_v2_seqfishplus_5fold.py`当前源码（单条只读PowerShell）；拿到之后直接准备可批处理脚本，避免再做模拟参数扫与反复全面审计。

## 2026-11-23 最新：EnDecon聚合核心移植版3池正式运行完毕，下一步读权重/无监督简单对照

- [USER_WINDOWS_STDOUT] 已正式运行`CTW-RF/experiments/ctw_endecon_aggregation_batch.py --run`，算法自检和输入检查通过；strong2、expanded4、full6均显示3轮迭代收敛，调度器`BATCH FINISHED 3 method pools x 3 ensemble variants; 18 CTW reference comparisons`。[本地运行原文](CTW-RF/experiments/records/2026-11-23_endecon_aggregation_run_results.md)。Python移植作者核心，不是官方R软件。
- [REAL_NUMBERS] strong2 EnDecon JSD .098996、matrixRMSE .056752；expanded4 .119340/.051988；full6 .233707/.073754。相比既有CTW SoftOpt的strong2 3seed均值JSD .114850/RMSE .052449、expanded4 .110677/.044521、full6 .101723/.041453：EnDecon在strong2的JSD优于CTW，RMSE劣于CTW，4池/6池则两项均落后。不能宣称CTW无例外全面领先；全6池大幅恶化原因仍待实际读取权重。
- [READ_PENDING] 本机`D:\Research\STdeconv_benchmark\results\CTWRF_EnDecon_aggregation_20261122_v1\endecon_weights_by_pool.csv`、`ensemble_metrics_by_pool.csv`、`endecon_diagnostics_by_pool.csv`尚未直接读取。strong2的EnDecon JSD几乎等于历史cell2location JSD仅提示权重可能集中，**非已经确认**。
- [NEXT SINGLE ACTION] Windows一条只读Python/PowerShell命令汇总三个CSV，展示每池权重分配、三种无监督聚合对照指标和迭代lambda/收敛状态；不重跑旧模拟实验。继续安排CARR真正跨数据集或CTW DLPFC泛化的整批实验，最终综合审计交Claude。
- [COMPLETED] CARR12、CTW GlobalStacking36配置、CTW主方法同折9配置和本次EnDecon3池聚合均完成，所有状态均来自用户Windows终端而非助手在其本地代跑。相关种子/方法池不是独立生物重复。

## 2026-11-22 最新：CTW完整配对指标已有数值，EnDecon作者融合核心3池批处理脚本已提交待运行

- [USER_WINDOWS_CSV_SUMMARY] CTW的3seed×3pool同折主方法比较完整JSD、matrix_RMSE、aggregate RMSE和拟合时间已由用户终端打印。[真实性能及9组配对计数归档](CTW-RF/experiments/records/2026-11-22_ctw_matched_fusion_metrics_from_user_console.md)。full6三seed均值CTW SoftOpt JSD 0.101723、matrixRMSE 0.041453、aggregateRMSE 0.725489；GlobalStacking 0.113531、0.048966、0.867231。CTW对Global/HardSelect的JSD与matrixRMSE均9/9改善，但JSD对InvRMSE_p2和EqualWeight仅6/9改善；软优化平均拟合0.331s/折，对比Global0.015s/折。种子/方法池均为技术相关条件，非独立生物重复。
- [LITERATURE_VERIFIED] 已直接查看Tu et al. 2023 *Bioinformatics* EnDecon DOI 10.1093/bioinformatics/btac825及`Zhangxf-ccnu/EnDecon/R/EnDeconv.R` `solve_ensemble`实现（加权中位数+全局L1距离/熵权重迭代）；不能把EnDecon称简单加权平均或混入另一个SunXQlab同名实现。
- [GITHUB_CODE_READY_NOT_RUN] 新增[CTW EnDecon加权中位数聚合对照批处理](CTW-RF/experiments/ctw_endecon_aggregation_batch.py)及[方案证据边界](CTW-RF/experiments/records/2026-11-22_endecon_aggregation_extension_protocol.md)。3方法池×EnDecon聚合/普通中位数/等权均值=9指标结果，再与已完成3seed CTW主方法/Global比较；复用现成六个预测，不要求重新运行所有基础方法。**Python按作者R核心移植，不是作者完整R软件运行，数值中位数平手约定可能不同；尚未Windows同步/dry-run/正式运行**。
- [NEXT SINGLE ACTION] 用户Windows一条PowerShell先`git pull --ff-only`再成功时新脚本`--dry-run`；通过后另条`--run`。已有CARR12、CTW36、CTW同折9不再重跑。
- [DEFERRED AUDIT] 用户要求先批量实验、最后Claude整体方法和论文审计，当前不插入前期审计；仍需对所有统计/文献/实验状态真实表述。

## 2026-11-22 最新：CTW-RF同折主方法对照9/9完成，SoftOpt JSD均优于GlobalStacking

- [USER_WINDOWS_STDOUT] `ctw_matched_fusion_comparisons_batch.py --dry-run`预检2000spots/19类/6方法通过后，用户正式`--run`完成**3seed×3pool共9个同折5fold实验、81行方法级摘要**；每种配置`optimizer_fallback_total 0`。终端9/9 SoftOpt JSD低于GlobalStacking。[原始控制台归档](CTW-RF/experiments/records/2026-11-22_ctw_matched_fusion_9_seed_pool_completed.md)。
- [RESULT] full6池 CTW SoftOpt JSD（seed2026/2027/2028）分别0.101752/0.101690/0.101727；GlobalStacking分别0.113543/0.113507/0.113544。strong2与expanded4三个seed JSD同样9/9占优；**仅同一伪spot数据多次划分，非9独立生物重复；尚未读取RMSE/逐折CSV**。
- [NEXT SINGLE ACTION] 用户Windows一条只读Python命令读取`D:\Research\STdeconv_benchmark\results\CTWRF_matched_fusion_20261122_v1\summary_metrics_by_seed_pool.csv`、`paired_differences_by_seed_pool.csv`及`fit_runtime_by_fold.csv`，汇总SoftOpt/Global JSD、matrix RMSE、aggregate RMSE、各对照配对方向和拟合时长。不再重跑9种实验，整体审计按用户要求后置。
- [WORKFLOW] 两篇已完成CARR12任务、CTW GlobalStacking36配置与CTW同折9配置；仅运行日志确认，原始CSV本机而非GitHub。随后继续原定EnDecon等最近邻集成、CTW真实数据扩展和CARR参考训练/留出FOV泛化。不能宣布尚未执行的实验完成。

## 2026-11-22 最新：CARR12项及CTW36配置实际汇总已收到；CTW主方法同折批处理已提交，待用户Windows运行

- [USER_WINDOWS_CSV_SUMMARY] 本地读取CARR `batch_run_status.csv`，12/12子任务均`success`，耗时89.929–187.534秒/任务；`batch_metric_means.csv`关键值R/C marker_k20 HGBC_a30分别RMSE .032125/.032742，AUPRC .559223/.548711；去depth RMSE .032353/.032992；CARD Threshold1D AUPRC .551166 但RMSE .037406，检测/定量权衡保留。所有12任务关键指标见[真实控制台汇总记录](CARR-lite-V2/experiments/records/2026-11-22_batched_carr_ctw_actual_console_results.md)。
- [USER_WINDOWS_CSV_SUMMARY] CTW `metrics_by_seed_pool_budget.csv`含36个GlobalStacking配置，full6/all在3种随机seed上JSD均值 .113531 (range .113507–.113544)、matrixRMSE均值 .048966 (.048960–.048973)；expanded4/all JSD均值 .113403、matrixRMSE .049586，强2/all JSD .116177、RMSE .052691。属于同一2000伪spot数据的CV重划分，不是独立供体；**不是CTW主方法复测**。[完整三seed摘要](CARR-lite-V2/experiments/records/2026-11-22_batched_carr_ctw_actual_console_results.md)。
- [CODE_COMMITTED_NOT_RUN] **新增CTW-RF 同折直接比较批处理**[ctw_matched_fusion_comparisons_batch.py](CTW-RF/experiments/ctw_matched_fusion_comparisons_batch.py)：按历史verifier的预定义SoftOpt（Proposed_CV）、InvRMSE_p2、HardSelect与GlobalStacking、EqualWeight、单方法，在相同5折下批量比较3 seeds×3 pool=9种设置；记录per-fold/per-seed结果、配对差值与模型拟合耗时。使用历史SoftOpt已选型属于探索性复测，不宣称独立选型验证。**尚未用户Windows git pull / dry-run / --run**。
- [NEXT SINGLE ACTION] Windows一条PowerShell连续命令先`git pull --ff-only`、仅拉取成功时执行新CTW脚本`--dry-run`；通过后下一轮`--run`。不要重跑已完成CARR12/CTW36配置。用户已明确最终审计由Claude在实验完成后集中处理。

## 2026-11-22 最新：两轮批处理运行完成（CARR12项+CTW36配置），下一步统一读指标

- [USER_WINDOWS_STDOUT] **CTW GlobalStacking敏感性批处理**预检2000 spots/19类/6方法通过，随后正式跑完3个seed×3个方法池×4校准样本量，终端`BATCH FINISHED 36 of 36 configurations; FAILED 0`。[2026-11-22运行记录](CTW-RF/experiments/records/2026-11-22_ctw_36configuration_batch_completed.md)。2028 seed，full6池+all预算终端JSD 0.113544、matrix_RMSE 0.048973，其余36组全部指标待读CSV。
- [USER_WINDOWS_STDOUT] **CARR**12个marker_k/confusion_k/no_depth/LogisticThreshold批次已经`BATCH FINISHED 12 jobs`。[运行记录](CARR-lite-V2/experiments/records/2026-11-22_pending_12job_batch_completed.md)，`batch_metric_means.csv`和`batch_run_status.csv`有本地输出路径但尚未读取具体数值。
- [EVIDENCE_BOUNDARY] 以上“完成”均指用户电脑**运行日志确认**，并非助手已下载48个任务结果CSV或独立复核。CTW36组只是GlobalStacking对照稳定性，不是CTW Proposed自身对照实验；随机种子不是独立生物样本。
- [NEXT SINGLE ACTION] 用户Windows **一条只读Python命令同时读取CARR批次状态、关键方法均值以及CTW的36配置分组均值/范围**，按真实CSV判断后续要补的EnDecon/CTW同折和CARR外部数据实验。**不要再跑已经完成的48任务**；遵守用户“先批实验，Claude最后集中审计”决定。

## 2026-11-22 最新：CARR 12任务正式批处理已完成，转 CTW 36配置

- [USER_WINDOWS_STDOUT] 用户本机运行`carr_pending_experiments_batch.py --run`，尾部`logistic_threshold CARD FINISHED 156 result rows`、`DONE ... elapsed_seconds 89.93`，最终`BATCH FINISHED 12 jobs`。原先12任务预检全为NEW，输入`BATCH PREFLIGHT PASS`，现可将CARR这一批标为**运行日志确认完成**。[归档](CARR-lite-V2/experiments/records/2026-11-22_pending_12job_batch_completed.md)。
- [METRICS_PENDING] `D:\Research\STdeconv_benchmark\results\CARRliteV2_pending_batch_20261122_v1\batch_metric_means.csv`与`batch_run_status.csv`本地已报告写入，尚未读取具体指标与每任务状态。按设计预期2912行评价记录，**未实际汇总CSV行数或性能变化**。
- [NEXT SINGLE ACTION] 转向CTW的36配置全局stacking敏感性批处理，用户本地先执行`python "D:\Research\st-deconvolution-research\CTW-RF\experiments\ctw_stacking_sensitivity_batch.py" --dry-run`；输入通过再独立一条`--run`。此批只补GlobalStacking对照稳定性，不能当CTW Proposed_CV同fold结果。
- [PRIORITY] 用户要求先完成原定补实验、不要逐项重开泄漏审计，实验末尾再由Claude集中审查；禁止覆盖旧数据、混淆报告与实际结果。

## 2026-11-22 最新决策：集中批量推进补实验（新任务优先；全面审计后置）

- [USER_DECISION] 用户明确要求先按最初Claude补实验清单**推进实验，不再逐步插入数据泄漏/论文全面审计**；所有实验跑完后再由Claude集中审查。同时希望一次写多个实验任务、减少Windows人工步骤。正常数据检查与非覆盖保护仍保留。
- [CODE_READY_GITHUB / NOT_RUN] 新建[CARR 12任务批处理](CARR-lite-V2/experiments/carr_pending_experiments_batch.py)和[逻辑回归+固定阈值对照](CARR-lite-V2/experiments/logistic_threshold_category_holdout.py)：RCTD/CARD各跑marker_k20/80、confusion_k1/5、严格category no_depth、LogisticPresence12与Threshold1D。新脚本语法编译与任务布局简单烟测已通过，**尚未Windows同步、dry-run或正式训练**。对应 [执行协议](CARR-lite-V2/experiments/records/2026-11-22_batched_extension_protocol.md)。
- [CODE_READY_GITHUB / NOT_RUN] 新建[CTW stacking 36配置批处理](CTW-RF/experiments/ctw_stacking_sensitivity_batch.py)：三个spot级划分seed×2/4/6方法池×100/200/500/all校准量，独立输出和失败日志；**尚未Windows运行**。此批仅扩展全局stacking对照稳定性，不能替代CTW-RF Proposed_CV同fold性能验证。
- [NEXT SINGLE ACTION] 用户Windows执行`git -c http.proxy=http://127.0.0.1:7897 -C "D:\Research\st-deconvolution-research" pull --ff-only`同步新脚本；成功后给CARR批处理`--dry-run`，再`--run`一次性12任务，最后CTW 36配置批处理。执行阶段不能把计划写成已完成。
- 原先seqFISH+ 代码审计（builder第1–80、266+、runner等）**按用户决定暂缓**，不再占用执行队列；保留已有风险交给最后Claude验收，原始数据和评价边界不做无证据保证。

# PROJECT_STATE — CTW-RF × CARR-lite V2

- 更新：2026-11-22（Asia/Taipei）
- 阶段：**seqFISH+ builder源码第81–265行已由用户完整贴出：成员细胞表达按FOV网格求和，26类真值按成员类型计数，参考排除整外层FOV并检查cell ID重叠。尚未审查第1–80/266+行与模型训练runner，不能声称全流程无泄漏。**
- 当前仓库：`Hisery123/st-deconvolution-research`（公开，main）
- 注意：104 行用户上传的**按 base 派生 CSV** 已直接读取并复核差值/计数；但十份原始 52-view 指标 CSV、全部训练与模型权重**仍未直接取得或独立复算**。不得将文中叙述等同于所有实验已复现。

## 2026-11-22 日终交接（最新，冻结状态）

- [USER_DECISION] 用户明确结束今日工作、要求存档；**不补空间预测点位图**，继续 Claude 原八项补实验。
- [GITHUB_ARCHIVED] [104 行配对数据 CSV](CARR-lite-V2/experiments/records/2026-11-21_ablation_base_paired_104rows.csv) 已由用户上传文本存入 GitHub（commit `14f28811aa6de2d0b523652ddc2613d8011f5631`）。对上传文件直接检查：104×18，0 缺失，0 配对键重复，五种差值重算在浮点精度内一致；RMSE/AUPRC 八组改善计数全部与终端记录相符。数据是四深度按13 base 聚合的派生表，并非原始逐52视图结果。
- [RESEARCH_JOURNAL] [2026-11-22 归档与五点交接提醒](RESEARCH_JOURNAL/2026-11-22.md)；含输入路径、证据级别、原上传文件 SHA-256 `4d6f58bc549a6136fefa901174a063f0a908d2b327f66dc442ee85c651113d07`（GitHub 文本换行可能不同）。
- [CODE_READY_NOT_RUN] 严格类别留出脚本 commit `4da4c29076c757467d7704a151fca40c64c5fc13`，未获本地 Git pull / dry-run / 训练日志。不能声称新实验已执行；旧的十组消融无需重跑。
- [NEXT_SINGLE_ACTION] 下次唯一手动步骤：研究者 Windows 本地同步 `git -c http.proxy=http://127.0.0.1:7897 -C "D:\Research\st-deconvolution-research" pull --ff-only`。成功后才能给 RCTD category holdout `--dry-run` 命令，随后再按计划安排训练。不应在日终额外启动工作。

## 2026-11-22 下一实验：严格类别留出（历史计划）

- 用户明确：不增加空间预测点位图；遵循 Claude 的八项补实验原计划。
- [SCRIPT_COMMITTED_NOT_RUN] [新独立验证脚本](CARR-lite-V2/experiments/category_holdout_carr_v2.py) 提交 main。[协议与证据边界](CARR-lite-V2/experiments/records/2026-11-22_category_holdout_protocol.md)。
- 4 折逐类别留出：stable(4 base/16视图)、medium(3/12)、confusable(3/12)、lowref(3/12)，总计13个base×4深度=52视图。RCTD/CARD 各独立重训。严格不覆盖旧的13-base实验。
- [NEXT] 用户手动 Git pull → RCTD dry-run → 正式运行，再轮到 CARD。无任何新类别留出结果可报告。
- 104 行按 base 配对表已经收到用户上传并曾核对结构，生成了本轮绘图数据；新实验不改变该表。

## 2026-11-22 按 base 配对结果导出完成（最新）

- [USER_CONSOLE_EXPORT_LOG] 用户执行修正后的 pandas 多对一合并导出，终端 `WROTE D:\Research\STdeconv_benchmark\results\CARRliteV2_ablation_base_paired_20261121_v1.csv ROWS 104`。
- **该条为上传前的历史记录，已被 2026-11-22 日终交接更新取代**：用户随后上传了文件，助手核验 104 行、18 列及差值和计数，且已将文本版派生 CSV 写入 GitHub。完整逐52视图的原始指标 CSV 仍未上传。
- [记录](CARR-lite-V2/experiments/records/2026-11-22_base_paired_export_log.md)。
- [NEXT] 用户上传该文件到对话后，核验 13-base 配对差值与此前改善方向计数，再制作可编辑 SVG 与 Results 文本；不增加训练。

## 2026-11-21 13-base 消融方向计数（最新）

- [USER_CONSOLE_SUMMARY] 对每个 `held_out_base` 聚合四档 depth，固定 `HGBC_a30`，严格比较各消融与 Full 的 Target RMSE / AUPRC。
- [RESULT] CARD：no_confusion / no_depth / no_marker / no_residual 的 Target RMSE 改善 base 数分别 `6/13, 6/13, 6/13, 4/13`，AUPRC 改善 `7/13, 7/13, 7/13, 5/13`。RCTD：Target RMSE 改善 `7/13, 5/13, 2/13, 5/13`，AUPRC 改善 `6/13, 4/13, 6/13, 6/13`。
- [RECORD] [8 组 base 计数记录](CARR-lite-V2/experiments/records/2026-11-21_ablation_by_base_counts.md)。严格改善计数之外可能存在持平，不能都叫恶化；没有独立生物学重复或统计检验结果。
- [NEXT] 提取 2×4×13=104 行按 base 聚合的配对差值 CSV，再做 SVG 图。不扩展新的特征消融训练。

## 2026-11-21 CARR 五配置消融全量均值已获得（最新）

- [RUN_LOG_CONFIRMED] CARD `no_marker_features` 正式运行末尾 `FINISHED 260 result rows`，输出 `D:\Research\STdeconv_benchmark\results\CARRliteV2_ablation_20261121_v1\CARD\no_marker_features`。
- [USER_CONSOLE_SUMMARY] 用户读取 RCTD/CARD × 5 配置 `HGBC_a30` 的五项均值，每配置 52 个场景。CARD no_marker 相对 Full：RMSE `0.03137→0.03137`，AUPRC `0.55561→0.55645`；RCTD RMSE `0.03096→0.03106`，AUPRC `0.55710→0.55755`；其他指标与四组消融数据完整转录在下列两文件中。
- [REPORT] [10 组消融分析](CARR-lite-V2/experiments/records/2026-11-21_five_config_ablation_summary.md)，[10 行控制台转录 CSV](CARR-lite-V2/experiments/records/2026-11-21_five_config_console_means.csv)。原始 CSV 尚未直接进入仓库或独立复算；**不得把小幅均值差异称为显著**。
- [NEXT] 不再拓展特征消融；先做 13 base 配对变化与 SVG 绘图数据，再回 CTW-RF 计划扩充。

## 2026-11-21 RCTD no_marker_features 已完成（用户日志）

- [RUN_LOG_CONFIRMED] `--method RCTD --ablation no_marker_features --dry-run` 检查 52 场景通过；正式执行末尾 `FINISHED 260 result rows`。
- 本地结果目录：`D:\Research\STdeconv_benchmark\results\CARRliteV2_ablation_20261121_v1\RCTD\no_marker_features`。三项 marker 输入特征排除；其余算法模块保留。
- [RECORD] [RCTD 运行记录](CARR-lite-V2/experiments/records/2026-11-21_rctd_no_marker_features_v1.md)。指标 CSV 未直接读取，尚不评价 no_marker 效果。
- [NEXT] CARD 同项 `--dry-run`，通过后正式运行；最终汇总十组固定 HGBC_a30 指标。

## 2026-11-21 八组消融对照实际指标（最新）

- [USER_CONSOLE_SUMMARY] 用户从八份原始 `metrics_by_scenario.csv` 中筛选 `HGBC_a30`，每组 52 条记录，汇总 `target_RMSE`、`target_MAE`、`balanced_AUPRC`、`recall_at_10pct_FPR`、`matrix_RMSE`。
- CARD：Full vs No_confusion_features，target_RMSE `0.03137→0.03110`，AUPRC `0.55561→0.55432`，Recall `0.14690→0.14341`。
- RCTD：Full vs No_confusion_features，target_RMSE `0.03096→0.03068`，AUPRC `0.55710→0.55483`，Recall `0.14184→0.13750`。
- [INTERPRETATION] 去掉混淆特征使丰度误差改善，但检测指标下降，属于可信的方向性权衡而不是“全面提升”。仍为用户终端五位小数的场景描述性均值。
- [RECORD] [八组消融汇总](CARR-lite-V2/experiments/records/2026-11-21_four_config_ablation_summary.md)及 [CSV 控制台转录](CARR-lite-V2/experiments/records/2026-11-21_four_config_console_means.csv)；本地原始指标 CSV 未上传，未作独立复算。
- [NEXT] RCTD `--ablation no_marker_features --dry-run`，随后 RCTD/CARD 同项消融，保持当前执行优先级。

## 2026-11-21 CARD no_confusion_features 运行成功（最新）

- [RUN_LOG_CONFIRMED] CARD `--ablation no_confusion_features --dry-run` 输入检查 52 场景通过；用户正式执行日志 `FINISHED 260 result rows`，输出 `D:\Research\STdeconv_benchmark\results\CARRliteV2_ablation_20261121_v1\CARD\no_confusion_features`。
- [RECORD] [CARD 执行记录](CARR-lite-V2/experiments/records/2026-11-21_card_no_confusion_features_v1.md)。
- [NEXT] 由用户在本地汇总固定 `HGBC_a30` 八组指标（RCTD/CARD × Full/No_depth/No_residual/No_confusion_features）；不提前声明混淆特征消融效果。

## 2026-11-21 RCTD no_confusion_features 运行成功（最新）

- [RUN_LOG_CONFIRMED] RCTD `--ablation no_confusion_features --dry-run` 52 场景通过，排除四个混淆相关输入特征；正式运行 `FINISHED 260 result rows`。
- [LOCAL_OUTPUT] `D:\Research\STdeconv_benchmark\results\CARRliteV2_ablation_20261121_v1\RCTD\no_confusion_features`。
- [RECORD] [本轮执行日志](CARR-lite-V2/experiments/records/2026-11-21_rctd_no_confusion_features_v1.md)；未读取该消融 CSV 的具体指标，不推断效果。
- [NEXT] CARD 同配置 dry-run，随后正式运行；保持原有 Full/No-depth/No-residual 结果不变。

## 2026-11-21 双基础方法三配置消融结果（最新）

- [USER_CONSOLE_SUMMARY] CARD no_residual `run_config.json` 已核实 `base_method=CARD`、`ablation=no_residual`。六组 `HGBC_a30` 指标各 52 条数据。
- CARD Target RMSE：Full `0.03137`，No_depth `0.03139`，No_residual `0.03163`；RCTD：`0.03096/0.03097/0.03114`。
- No_residual 较 Full 的 Target RMSE 变化：CARD +0.00026（约 +0.83%），RCTD +0.00018（约 +0.58%）。AUPRC：CARD 小幅下降，RCTD 小幅上升。均为模拟场景均值与五位小数精度，尚不构成统计显著/独立外部泛化证据。
- [RECORD] [三配置汇总](CARR-lite-V2/experiments/records/2026-11-21_three_config_ablation_summary.md)及 [六行 CSV 转录](CARR-lite-V2/experiments/records/2026-11-21_three_config_console_means.csv)。**原始输出仍仅在研究者本地，未独立复算。**
- [NEXT] `RCTD --ablation no_confusion_features --dry-run`；若检查通过则正式运行，随后 CARD。保留对照和负结果。

## 2026-11-21 CARD no_residual 已存在完整规模输出（最新）

- [USER_CONSOLE_DIR_CHECK] 用户运行 CARD no_residual 命令时被防覆盖检查拦截；本次**未重新训练**。随后只读检查目标目录，发现 52 子目录、`metrics_by_scenario.csv` 260 条记录和 `run_config.json`，修改时间均为 2026-11-21 18:48:48。
- [记录](CARR-lite-V2/experiments/records/2026-11-21_card_no_residual_existing_output.md)；这是已有文件的证据，随后用户已核对 run_config 字段为 `CARD/no_residual`，并读取指标汇总；但仍未上传原始 CSV。
- [NEXT] 一条只读命令验证 JSON 确认 `base_method=CARD`、`ablation=no_residual` 后，汇总 RCTD/CARD × Full/No-depth/No-residual 指标。

## 2026-11-21 RCTD no_residual 消融（最新用户终端）

- [RUN_LOG_CONFIRMED] `--method RCTD --ablation no_residual --dry-run`：52 场景检查通过，明确排除 `residual_projection` 与 `residual_marker_mean`。
- 用户正式运行日志：`FINISHED 260 result rows`，写入 `D:\Research\STdeconv_benchmark\results\CARRliteV2_ablation_20261121_v1\RCTD\no_residual`。
- [记录](CARR-lite-V2/experiments/records/2026-11-21_rctd_no_residual_v1.md)。尚未收到指标 CSV，不能推断性能。
- [NEXT] CARD no_residual dry-run、正式运行，然后与 Full/No-depth 同口径比较。

## 2026-11-21 no_depth 均值对比（用户终端最新）

- [USER_CONSOLE_SUMMARY] HGBC_a30，各组 52 视图：CARD full `target_RMSE=0.03137`、no_depth `0.03139`；RCTD full `0.03096`、no_depth `0.03097`。
- AUPRC：CARD full `0.55561`、no_depth `0.55607`；RCTD full `0.55710`、no_depth `0.55681`。两种方法 recall@10%FPR 在 no_depth 下均略有增加。
- [RECORD] [均值报告](CARR-lite-V2/experiments/records/2026-11-21_no_depth_ablation_mean_results.md)及 [CSV](CARR-lite-V2/experiments/records/2026-11-21_no_depth_console_means.csv)。均值来自用户终端四舍五入数值，不等于原始结果已上传；尚不能声称统计等效。
- [NEXT] RCTD `--ablation no_residual --dry-run`；再视输入验证运行 RCTD/CARD 两组 no_residual。

## 2026-11-21 CARD no_depth 消融已完成（用户日志）

- [RUN_LOG_CONFIRMED] CARD `--ablation no_depth --dry-run` 输入检查 52 场景通过，明确排除 `depth_fraction` 特征。
- 正式执行日志末尾：`FINISHED 260 result rows`；输出 `D:\Research\STdeconv_benchmark\results\CARRliteV2_ablation_20261121_v1\CARD\no_depth`。
- [记录](CARR-lite-V2/experiments/records/2026-11-21_card_no_depth_v1.md)。仍未读取原始性能 CSV，不推断 no_depth 影响方向。
- [NEXT] 从 RCTD/CARD full + no_depth 四份 `metrics_by_scenario.csv` 固定 `HGBC_a30` 输出同口径汇总，随后按 base 聚合描述。

## 2026-11-21 RCTD no_depth 消融已完成（用户日志）

- [RUN_LOG_CONFIRMED] RCTD `--ablation no_depth` dry-run 显示排除 `depth_fraction`，52 场景输入验证通过。
- 正式执行：终端 `FINISHED 260 result rows`，本地输出 `D:\Research\STdeconv_benchmark\results\CARRliteV2_ablation_20261121_v1\RCTD\no_depth`。
- [运行记录](CARR-lite-V2/experiments/records/2026-11-21_rctd_no_depth_v1.md)。未收到实际指标 CSV，尚不能评价 no_depth 对性能的影响。
- [NEXT] CARD no_depth 已完成，继续同方法的 full vs no_depth 性能比较。

## 2026-11-21 CARR 按基础场景的配对比较（最新）

- [USER_CONSOLE_SUMMARY] 对 `HGBC_a30 - Original` 先按 `held_out_base` 对四种深度取均值；RCTD target_RMSE 改善 **13/13**、AUPRC 改善 **10/13**；CARD target_RMSE 改善 **13/13**、AUPRC 改善 **9/13**。
- [RECORD] [分组配对记录](CARR-lite-V2/experiments/records/2026-11-21_cross_method_by_base.md)。CARD 用户终端输出中 12 个逐组数值被截断，仅保存可信的汇总计数。
- [CODE_READY / NOT_RUN] 扩展了 CARR 跨方法脚本的 `--ablation` 选项，支持 no_depth/no_residual/no_confusion_features/no_marker_features。提交 `f5e3ead23bb122027a5c333d35021f283c2fddac`；新功能尚未本机运行。
- [NEXT] 本地 `git pull --ff-only` 获取更新，然后先跑 RCTD no_depth 输入检查。继续“先扩充，终期审计”的安排。

## 2026-11-21 CARR 跨方法汇总（最新用户控制台）

- [USER_CONSOLE_SUMMARY] 用户合并本地 RCTD/CARD `metrics_by_scenario.csv`，读取 520 行，按 `base_method, method` 取五指标均值并四舍五入到五位小数。
- RCTD：Original target_RMSE `0.05789`，HGBC_a15 `0.03089`（均值降幅按五位小数计算约 **46.64%**）。
- CARD：Original target_RMSE `0.03720`，HGBC_a30 `0.03137`（约 **15.67%**）。
- [LIMITATION] RCTD matrix_RMSE 原始 `0.08986`，a15/a30/a50 分别 `0.08999/0.09004/0.09011`，有轻微恶化；不同 a 的改变量不可后验当独立最优超参数结论。
- [RECORD] [均值报告](CARR-lite-V2/experiments/records/2026-11-21_cross_method_mean_results.md)及 [CSV 转录](CARR-lite-V2/experiments/records/2026-11-21_cross_method_console_means.csv)。只是用户控制台的汇总数据，**未独立读取本地原始 CSV**。
- [NEXT] 基础场景为单位汇总 4 个深度，观察 13 个场景各自的改善与失败情况；不启动额外全面审计。

## 2026-11-21 CARR CARD 扩充进度（用户终端日志）

- [RUN_LOG_CONFIRMED] CARD `--dry-run` 输入检查通过 52 个场景；正式运行终端显示 `FINISHED 260 result rows` 和 `OUTPUT D:\Research\STdeconv_benchmark\results\CARRliteV2_cross_method_20261121_v1\CARD`。
- [RECORD] [CARD 运行记录](CARR-lite-V2/experiments/records/2026-11-21_card_cross_method_v1.md)。
- [NEXT] 同时从用户 Windows 的 RCTD/CARD `metrics_by_scenario.csv` 汇总描述性性能表；暂不推断跨方法改善与独立显著性。

## 2026-11-21 CARR RCTD 扩充进度（用户终端日志）

- [RUN_LOG_CONFIRMED] `cross_method_carr_v2.py --method RCTD --dry-run` 输出 52 个场景全部通过输入检查；正式运行完成 52 个场景并显示 `FINISHED 260 result rows`。
- [LOCAL_OUTPUT] `D:\Research\STdeconv_benchmark\results\CARRliteV2_cross_method_20261121_v1\RCTD`；原始 `metrics_by_scenario.csv` 尚未读取，所以没有性能或显著性结论。
- [RECORD] [RCTD 运行记录](CARR-lite-V2/experiments/records/2026-11-21_rctd_cross_method_v1.md)。
- [NEXT] CARD 跨基础方法的 dry-run 与正式执行；随后读取 RCTD + CARD 逐场景指标表。

## 2026-11-21 最新实验进度（用户终端日志）

- [RUN_LOG_CONFIRMED] CTW-RF `global_stacking_cv.py`：内存 selftest `SELFTEST PASS`；真实数据 dry-run 通过，2000 spot、19 细胞类型和六种基线。
- [RUN_LOG_CONFIRMED] 正式五折 GlobalStacking 运行完成，终端有 `WROTE`；结果：JSD `0.113543`，matrix_RMSE `0.048965`，aggregated_celltype_RMSE `0.867207`，mean_celltype_RMSE `0.045642`。这是用户提供的本地输出，非独立 CSV 复算。
- [RESULT_RECORD] [运行日志摘要及转录数值](CTW-RF/experiments/records/2026-11-21_global_stacking_v1.md)。原始结果在用户本地 `D:\Research\STdeconv_benchmark\results\CTWRF_GlobalStacking_20261121_v1`；尚未上传。
- [NEXT] 按执行优先安排 CARR CARD 跨方法实验 `--dry-run`（RCTD 已由用户日志确认完成）。前述 CTW 风险保留最终审计，不阻断扩充流程。

## 2026-11-21 最新决策：先执行扩充、终期集中审计

- [USER DECISION] 先按扩充计划推进两篇论文的新对照实验，**不再因每个潜在审计问题反复停工**；最终稿前集中审计。
- [RUN_LOG_CONFIRMED] CTW 实验脚本：[`global_stacking_cv.py`](CTW-RF/experiments/global_stacking_cv.py)，实现单方法、等权和全局非负 stacking 的同一五折比较；**已由用户日志确认本地运行成功，尚未收到原始 CSV**。
- [CODE_READY] CARR 实验脚本：[`cross_method_carr_v2.py`](CARR-lite-V2/experiments/cross_method_carr_v2.py)，支持 RCTD/CARD 基础方法的留出场景实验；**未运行**。
- [PLANNED] 先完成 CTW stacking 自检与本机输出，然后 CARR RCTD→CARD，后续才做更全面的消融、文献比较和终期审计。
- 操作队列与验收：[`EXECUTION_QUEUE.md`](EXECUTION_QUEUE.md)。
- 之前发现的风险仍保留在历史审计记录中，但不再作为每日新增的工作队列；最基本的无测试真值训练、记录完整和不覆盖输出仍需遵守。

## 2026-11-21 午间增量更新（已核实 GitHub）

- [GITHUB-VERIFIED] Codex 归档提交 `5666894905eb7e49d83158fbbcaf88e92ed8a03c`，**62 个文件**（CTW-RF 53、CARR-lite V2 9；Python 14、CSV 46、Markdown 2）。
- [VERIFIED-CODE] 已读 CTW 伪 spot 构造器、融合脚本、五折验证脚本与 CARR 两套特征/训练脚本；详见 [`SOURCE_AUDIT_2026-11-21.md`](SOURCE_AUDIT_2026-11-21.md)。
- [RISK] CTW 构造器将造伪 spot 所抽取的细胞所属**同一完整来源细胞集合**导出为参考文件，脚本未见划分；若基线实际使用此参考则构成细胞重用。下一步需要核实基线运行输入。
- [VERIFIED-CODE] CTW 的 spot 级五折权重学习使用每折训练部分；但在整份指标上选最佳 Proposed 版本，**仍无独立最终选型评价**。
- [VERIFIED-CODE] CARR 的 `depth_fraction` 在模拟中由已知深度标签直接构造；不应直接宣称真实未知深度可部署。
- [VERIFIED-CODE] CARR 脚本确有 leave-one-base-out 分组留出结构，但不同 base 之间是否共享源细胞/供体尚未验证。
- [UNVERIFIED] 归档只有部分脚本及历史汇总 CSV；**未取得原始输入、所有基础方法的真实预测和完整环境，未执行新实验或独立复算**。
- 本条属于历史审计建议；**当前执行优先级已由上方的最新决策替代**。

## 0. 证据状态约定

- **[VERIFIED-DOC]**：已直接读取对应文件，仅确认“文件中这样写”，不代表实验真实复算。
- **[GITHUB-VERIFIED]**：已从 GitHub API 读取/提交并核实。
- **[CLAUDE-REPORT / UNVERIFIED]**：来自用户转发的 Claude 审查文字，其所称本地文件、代码、实验不能视为本次已读取。
- **[PLANNED]**：准备执行，尚无运行结果。
- **[BLOCKED]**：缺少原始数据、脚本或权限。

## 1. 已确认的仓库状态

- [GITHUB-VERIFIED] GitHub 仓库已创建；README.md 和 AGENTS.md 已存在。
- [GITHUB-VERIFIED] AGENTS.md 初次提交：`798ea97426282f0cefd6f48628ad752252482b83`。
- [VERIFIED-DOC] 本次直接检查的上传稿件：
  - `CTW_RF_ICBBS2026_intro_reorganized.tex`，426 行，SHA-256 `802cf84f0de39bb843de467b1d7a03b252b96623e145142ed4f421b217ea51f7`。
  - `CARR-lite_V2_Method_Paper_Chinese(5).tex`，201 行，SHA-256 `8b079ccf0a47344d90cc5620615166534a51a42d3bd1164524a58f5002fff3fc`。
- **上述 LaTeX 只在本次对话附件中检查，尚未上传至公开仓库。**

## 2. 研究 A：CTW-RF

- 主张（稿件）：学习每种细胞类型的非负融合权重，融合多个基础反卷积器。
- [VERIFIED-DOC] 上传稿件描述 `cortex-SVZ-2000`：2,000 个伪 spot、19 类、五折评估；摘要报告 aggregate RMSE 0.724（CTW-RF）与 0.906（CARD），JSD 0.102（CTW-RF）与 0.099（cell2location）。**均是稿件报告，未独立复算。**
- [VERIFIED-DOC] DLPFC 151673 的 `0.298` 是由参考细胞生成的**伪 spot**上的 aggregate RMSE；真实 Visium 切片只有层标签支持定性/间接分析，不能声称已知真实细胞比例的预测误差。
- [CLAUDE-REPORT / UNVERIFIED] 可能存在伪 spot 构造与参考细胞重用；DLPFC 0.298 的训练/测试隔离脚本未定位；需比较 EnDecon 等接近工作的实现。
- **三项阻断风险**：① 参考/伪 spot 或权重训练/评估泄漏；② 与最近邻集成方法比较不足；③ 将伪 spot 定量结果与真实切片定性结果混淆。
- 下一步唯一优先动作：获取 CTW-RF 的伪 spot 构造脚本、融合/五折评估脚本、每折预测和真值 CSV，核实拆分链。
- 详细路线：[`CTW-RF/EXPERIMENT_PLAN.md`](CTW-RF/EXPERIMENT_PLAN.md)。

## 3. 研究 B：CARR-lite V2

- 主张（稿件）：在 Tangram 后建立残差修正、存在概率与阳性条件丰度三分支，组成约束后输出。
- [VERIFIED-DOC] 精简稿描述 13 个基础条件×4 深度 = 52 场景；seqFISH+ 5 个留出 FOV、合计 70 聚合 spot，26 类。
- [VERIFIED-DOC] 稿件报告半模拟 rare-positive RMSE 0.035965→0.016277；seqFISH+ singleton AUPRC 0.239072→0.334900、平均 spot JSD 0.426390→0.377208。**未核对原始日志或 CSV。**
- [VERIFIED-DOC] 文稿明确使用过“受控深度比例作为第 12 项特征”，这类实际部署可能未知的特征需要单独定义适用域/进行移除敏感性分析。
- [CLAUDE-REPORT / UNVERIFIED] Claude 称存在更完整 `CARRliteV2_Full_Manuscript_Chinese.tex`；**本次未收到该 Full 文件，不视为已审阅**。
- **三项阻断风险**：① 监督标签来源及 FOV/参考细胞隔离；② “即插即用模块”但只在 Tangram 上验证；③ 外部数据与真实部署特征不足。
- 下一步：取得实际模型训练与特征提取脚本、52 场景预测和五折 FOV 结果；先核实第 12 项特征和数据协议。
- 详细路线：[`CARR-lite-V2/EXPERIMENT_PLAN.md`](CARR-lite-V2/EXPERIMENT_PLAN.md)。

## 4. 跨项目约束与协同

- [PLANNED] **优先审计现有证据，再扩实验**，避免在原协议有问题时堆积结果。
- 可能共享统一的预测矩阵对齐、评估和日志模板，但两篇分别冻结协议与独立测试边界。
- [PLANNED] 探索“CTW-RF 融合输出 → CARR 校准输入”作为交叉场景；只有保证两层监督训练/测试无重叠、并提供基础方法与简单校准对照后才能作为正式实验。
- 不能把相同供体/切片/伪 spot、不同种子解释为多个独立生物学重复。
- 会议扩展投稿需先核实 CTW-RF 的正式发表/版权状况及目标期刊政策；“至少新增 30%”不是通用硬规则。

## 5. 当前待补资料（尚未取得）

1. 已归档部分源代码（commit 5666894）；**仍缺**完整环境、全部基础方法实际运行入口、运行记录；
2. 原始数据来源/许可、样本与参考细胞 ID、拆分清单、完整真值与预测矩阵、运行日志；
3. CTW-RF **已有部分历史汇总评估 CSV**；仍缺原始逐 spot 预测与 DLPFC 训练/测试分离证据；
4. CARR **已有部分历史 52 场景相关脚本及摘要表**；仍缺 Full 版稿件、52 场景/5 FOV 的完整原始逐样本证据；
5. 会议发表记录与扩展稿目标期刊要求。

## 6. 最新决定与交接

- [DECISION] 公开 GitHub 仅承载目前允许公开的规范/计划/审计文档；未经授权不公开上传的原始稿件、敏感数据或未经许可的外部资源。
- [DECISION] 本次**没有运行实验**、没有复算发表级指标、没有验证 Claude 所述 Windows 本地目录。
- 新对话请按顺序阅读 `AGENTS.md` → 本文件 → 最近 `RESEARCH_JOURNAL` → `EVIDENCE_REGISTER.md` → 对应实验计划。
- **下一步优先**：向研究者索取（或经授权读取）CTW-RF 伪 spot / 权重训练 / 评估脚本和对应 CSV，从数据泄漏审计开始。
