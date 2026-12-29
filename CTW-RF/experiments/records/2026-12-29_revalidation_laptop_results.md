# 2026-12-29 CTW-RF 修正数据复验结果（第二台电脑，COMPLETED）

- 执行：Claude 在用户的笔记本电脑上自主运行（i9-13900H，24 GB 内存，RTX 4060 Laptop 8 GB，Windows 11）。实验机没有参与本轮运行。
- 代码：仓库 `042fb4a` 加上本次提交新增的 `CTW-RF/revalidation_v1/local_laptop/`、`kit/runner_local.py`。
- 原始结果：[`thesis_evidence/2026-12-29_revalidation_laptop/`](../thesis_evidence/2026-12-29_revalidation_laptop/)（结果表、权重、审计、运行日志）。基础方法预测的压缩包 `base_method_predictions.zip`（18 MB）按仓库规则（忽略 zip）没有入库，留在本机该目录下。本机工作目录 `D:\ctwrf_reval`。
- **2026-12-30 作者决定**：以本机、各方法官方仓库版本得到的结果为准，不再与实验机版本比对；`verify_transfer.py` 和私有包核对不再执行。下文记录的版本差异作为已知的环境说明保留，不再是待办。
- 没有收到 `CTW_PRIVATE.zip`（本机未找到），因此：数据由官方三份文件在本机重建；SpaDAMA、SpaJoint、CellDART 的源码取自各自的官方 GitHub 仓库，版本可能与实验机不同；`verify_transfer.py` 未运行；历史 2000 伪位点的回放未做（`old_replay=null`）。
- 状态标记：本文件中的数字都是【已验证结果】，可由证据目录中的 CSV 复算。与历史数字的比较用的是 `master_thesis_v5/notes/audit_ctwrf.md` 第 9 节整理的历史数字。

## 1. 数据

| 项目 | 结果 |
|---|---|
| 官方文件 SHA-256 | 三份均与 `ctwrf_rebuild_v1.HASH` 一致（`D:\carr_v3_work\dl_seqfish`，此前做 CARR 实验时从 CaiGroup 仓库下载） |
| 共享池数据（会议稿协议） | `portable_build.py` → 836 个互不相同的细胞、10 000 个基因、26 类（最小类 7 个细胞）、2000 个伪位点、16 000 次抽样；逐点回读通过 |
| 独立复算 | 我此前写的 `step1_build_fixed.py`（不依赖实验机脚本）重建的参考表达和标签，与 `portable_build.py` 的产物逐元素相同 |
| 严格隔离划分 | 历史脚本 `ctw_cell_disjoint_reference_batch.py` 在修正参考上重新划分：参考 416、校准来源 200、测试来源 220；26 类全部有校准来源和测试来源（最小类 L26：参考 4、校准 1、测试 2） |
| 隔离审计 | 三组之间共同细胞 0、相同表达向量 0；校准/测试伪位点成员只来自各自来源；方法输入目录里没有参考组成文件 |

行序对应仍是建库假设（官方三份文件没有共同编号列），证据见 `revalidation_v1/PROTOCOL.md` 第 2 节。

## 2. 会议稿协议（共享参考池，2000 伪位点，位点五折，种子 2026）

共享池实验不能证明对新来源细胞的泛化，只回答“修正输入后，会议稿报告的相对优势还在不在”。

### 2.1 八方法主实验与六/八方法对照（`kit/score.py`）

| 方法 | JSD | 矩阵 RMSE | 聚合 RMSE（26 类之和） | 平均逐类 RMSE |
|---|---:|---:|---:|---:|
| Tangram | 0.108824 | 0.039624 | 0.961161 | 0.036968 |
| RCTD | 0.182563 | 0.065389 | 1.525067 | 0.058656 |
| CellDART | 0.422492 | 0.134364 | 2.475330 | 0.095205 |
| CARD | 0.223151 | 0.054327 | 1.389384 | 0.053438 |
| cell2location | 0.108803 | 0.045543 | 1.103356 | 0.042437 |
| SPOTlight | 0.353257 | 0.071642 | 1.825786 | 0.070223 |
| SpaDAMA | 0.250654 | 0.055534 | 1.396267 | 0.053703 |
| SpaJoint | 0.245011 | 0.090704 | 2.180750 | 0.083875 |
| **六方法池** SimpleAverage | 0.169240 | 0.046152 | 1.124185 | 0.043238 |
| GlobalInvRMSE | 0.145454 | 0.039251 | 0.986423 | 0.037939 |
| CellTypeHardSelect | 0.087641 | 0.035288 | 0.877334 | 0.033744 |
| CellTypeInvRMSE（p=1） | 0.133685 | 0.036609 | 0.918724 | 0.035336 |
| CTW-RF | 0.086908 | 0.029991 | 0.743514 | 0.028597 |
| **八方法池** SimpleAverage | 0.172974 | 0.045635 | 1.143205 | 0.043969 |
| GlobalInvRMSE | 0.155482 | 0.040736 | 1.032854 | 0.039725 |
| CellTypeHardSelect | 0.091290 | 0.033633 | 0.839526 | 0.032289 |
| CellTypeInvRMSE（p=1） | 0.143157 | 0.038127 | 0.959714 | 0.036912 |
| CTW-RF | 0.085946 | 0.029632 | 0.732247 | 0.028163 |

- 最好的单方法（事后）是 Tangram。CTW-RF 的平均逐类 RMSE 比它低 22.64%（六方法）和 23.82%（八方法）。
- CTW-RF 的逐类 RMSE 严格低于池内所有单方法的类数：六方法池 26/26，八方法池 24/26（`summary.json` 的 `strict_wins_vs_singles`）。
- 加入 SpaDAMA 和 SpaJoint 后 CTW-RF 的聚合 RMSE 由 0.7435 降到 0.7322（−1.5%），其余四种规则里三种变差。

### 2.2 融合策略消融与逐一剔除（历史脚本 `run_ctwr_ablation_robustness_2000spots.py` 原样执行）

消融的排序与 2.1 相同：CTW-RF < HardSelect < 逐类 InvRMSE < 最好单方法 < 全局 InvRMSE < 简单平均（聚合 RMSE）。

八方法池逐一剔除（聚合 RMSE，全池 0.732247）：

| 去掉的方法 | 聚合 RMSE | 变化 | JSD | JSD 变化 |
|---|---:|---:|---:|---:|
| Tangram | 0.893811 | +0.161565 | 0.114878 | +0.028932 |
| cell2location | 0.788240 | +0.055993 | 0.099204 | +0.013258 |
| SpaDAMA | 0.743447 | +0.011201 | 0.086897 | +0.000951 |
| RCTD | 0.742818 | +0.010572 | 0.086465 | +0.000519 |
| CellDART | 0.733241 | +0.000995 | 0.086506 | +0.000560 |
| CARD | 0.732247 | +0.000000 | 0.085946 | +0.000000 |
| SpaJoint | 0.732241 | -0.000006 | 0.085948 | +0.000002 |
| SPOTlight | 0.731963 | -0.000283 | 0.082296 | -0.003650 |

八方法池各方法的权重合计（26 类）：Tangram 14.03、cell2location 7.20、SpaDAMA 2.46、RCTD 1.62、SPOTlight 0.50、CellDART 0.19、SpaJoint 0.0004、CARD 0。
**负结果**：CARD 和 SpaJoint 没有贡献；去掉 SPOTlight 后两项指标都略好。

### 2.3 权重估计方式与幂次敏感性（历史 `verify_cv_reliability_fusion_2000spots.py`、`run_reliability_fusion_2000spots.py`）

六方法池五折：

| 变体 | JSD | 聚合 RMSE |
|---|---:|---:|
| SoftOpt（即 CTW-RF） | 0.086908 | 0.743514 |
| InvRMSE p=8 | 0.086650（验证脚本）/ 0.084250（首版脚本） | 0.779920 / 0.789520 |
| InvRMSE p=4 | 0.094160 | 0.783610 |
| InvRMSE p=2 | 0.114250 | 0.837660 |
| HardSelect | 0.087640 | 0.877330 |
| InvRMSE p=1 | 0.133680 | 0.918720 |
| SoftOptGlobal（联合优化归一化后目标，首版脚本） | 0.081940 | 0.719220 |

**负结果**：InvRMSE p=8 的 JSD 略低于 SoftOpt；历史上未采用的 SoftOptGlobal 两项指标都优于逐类 SoftOpt（与历史数据上的方向相同）。两份脚本的 p=8 数字不同，来自它们对 RMSE 下限和 ε 的写法不同（见审计笔记 4.3）。

### 2.4 同折对照（3 种子 × 3 方法池）、全局加权、敏感性、EnDecon

三种子均值：

| 方法池 | 方法 | JSD | 矩阵 RMSE | 聚合 RMSE |
|---|---|---:|---:|---:|
| strong2 | CTW_SoftOpt | 0.120355 | 0.043314 | 1.061472 |
| | GlobalStacking | 0.127070 | 0.044797 | 1.097499 |
| | EqualWeight | 0.156368 | 0.046181 | 1.156672 |
| | CTW_HardSelect | 0.114859 | 0.043946 | 1.076938 |
| | CTW_InvRMSE_p2 | 0.137605 | 0.044293 | 1.092947 |
| | cell2location（单方法） | 0.108803 | 0.045543 | 1.103356 |
| expanded4 | CTW_SoftOpt | 0.116968 | 0.036718 | 0.915545 |
| | GlobalStacking | 0.132736 | 0.039532 | 0.991023 |
| | EqualWeight | 0.172745 | 0.043158 | 1.102599 |
| | CTW_HardSelect | 0.115420 | 0.042545 | 1.053887 |
| | CTW_InvRMSE_p2 | 0.143279 | 0.039587 | 0.992011 |
| full6 | CTW_SoftOpt | 0.086924 | 0.030000 | 0.743766 |
| | GlobalStacking | 0.101633 | 0.033324 | 0.826179 |
| | EqualWeight | 0.169240 | 0.046152 | 1.124185 |
| | CTW_HardSelect | 0.087636 | 0.035301 | 0.877845 |
| | CTW_InvRMSE_p2 | 0.114249 | 0.033769 | 0.837682 |

- 9 个配置里 CTW_SoftOpt 更低的个数：对 GlobalStacking JSD 9、RMSE 9；对 EqualWeight 9、9；对 CTW_InvRMSE_p2 9、9；对 CTW_HardSelect **JSD 只有 3**（full6 的三个种子），RMSE 9。
- **负结果**：strong2 和 expanded4 中，单用 cell2location 的 JSD（0.1088）低于 CTW_SoftOpt（0.1204、0.1170）；这两个池里 CTW_HardSelect 的 JSD 也更低。
- full6 中 CTW 对 GlobalStacking 的 JSD 降幅 14.5%（0.101633 → 0.086924）。
- SoftOpt 回退次数 0。拟合耗时（45 次折内拟合均值）：CTW_SoftOpt 0.109 秒，GlobalStacking 0.007 秒。
- GlobalStacking 校准量敏感性（36 配置）：各方法池内，每折 100/200/500/全部校准位点的三种子均值 JSD 变化不超过 0.0014（strong2 0.1257–0.1271，expanded4 0.1324–0.1328，full6 0.1015–0.1019）。
- EnDecon 式加权中位数（全部 2000 点一次性无监督聚合）：strong2 JSD 0.223151 / RMSE 0.054327（权重 CARD 0.88，输出退化为 CARD）；expanded4 0.204114 / 0.051846；full6 0.123622 / 0.039134。三个池里 CTW_SoftOpt 的两项指标都更低。逐坐标中位数：0.156368、0.159515、0.125415。

### 2.5 与历史（有错数据，19 类）对照

19 类与 26 类的聚合 RMSE 不能直接比，只比相对量和方向。

| 会议稿/历史结论 | 历史 | 修正后 | 判断 |
|---|---|---|---|
| CTW-RF 的逐类 RMSE 低于最好的单方法 | 六方法 −19.9%（对 CARD）；会议稿八方法 −20.1% | 六方法 −22.6%，八方法 −23.8%（对 Tangram） | 成立，最好的单方法由 CARD 变为 Tangram |
| CTW-RF 的 JSD 不如 cell2location | 0.1018 对 0.0990 | 0.0869 对 0.1088，CTW-RF 更低 | 这条负结果不再出现（full6）；但 strong2、expanded4 中仍是 cell2location 更低 |
| 消融排序：CTW-RF < HardSelect < InvRMSE < 简单平均 | 0.724 / 0.803 / 0.857 / 1.089 | 0.744 / 0.877 / 0.919 / 1.124 | 成立 |
| 逐类胜出 | 14/19 类（六方法） | 26/26 类（六方法），24/26（八方法） | 成立且更强 |
| 逐一剔除：cell2location、RCTD、Tangram 贡献最大，CARD 较小 | 权重合计 7.50 / 4.76 / 4.21 / 0.81 | Tangram 14.03，cell2location 7.20，RCTD 1.62，CARD 0 | 贡献排序改变；“去掉任一方法影响有限”不成立（去掉 Tangram 聚合 RMSE +22%） |
| 对 GlobalStacking（full6） | JSD −10.4% | JSD −14.5% | 成立 |
| 9 配置胜负 | 对 HardSelect JSD 9/9；对 InvRMSE_p2、EqualWeight JSD 6/9 | 对 HardSelect JSD 3/9；对 InvRMSE_p2、EqualWeight 9/9 | 部分改变 |
| EnDecon 在 strong2 的 JSD 低于 CTW | 0.0990 对 0.1149 | 0.2232 对 0.1204 | 不再成立 |

会议稿的 0.724 / 20.1% 这两个具体数字来自有错的数据，不能再引用；修正后的对应数字是八方法池 0.732（26 类之和）/ 23.8%。

## 3. 学位论文第三章协议（严格细胞隔离，1200 校准 + 800 测试伪位点，两种采样）

基础方法各自在校准伪位点和测试伪位点上运行一次（6 方法 × 2 采样 × 2 部分 = 24 次，全部成功）。权重只由校准伪位点估计，测试参考组成只用于评分。SoftOpt 回退 0 次。

### 3.1 六种原始方法的三个冻结方法池

测试集 JSD：

| 采样 | 方法池 | CTW_SoftOpt | GlobalStacking | EqualWeight | HardSelect | InvRMSE_p2 | 最低单方法（事后） |
|---|---|---:|---:|---:|---:|---:|---|
| 类型均衡 | strong2 | 0.292609 | 0.293309 | 0.293857 | 0.293945 | 0.293681 | cell2location 0.291559 |
| | expanded4 | 0.292803 | 0.294372 | 0.301693 | 0.293945 | 0.297834 | cell2location 0.291559 |
| | full6 | 0.292709 | 0.294455 | 0.318329 | 0.292793 | 0.306776 | cell2location 0.291559 |
| 自然频率 | strong2 | 0.267093 | 0.267502 | 0.273345 | 0.266510 | 0.272706 | cell2location 0.265489 |
| | expanded4 | 0.259841 | 0.267323 | 0.286475 | 0.263794 | 0.272678 | cell2location 0.265489 |
| | full6 | 0.267055 | 0.262470 | 0.285872 | 0.260727 | 0.274571 | cell2location 0.265489 |

（取自 `heldout_metrics_by_scenario_pool.csv`。）

配对自助区间（800 个测试伪位点重抽 2000 次，CTW_SoftOpt 减对照的 JSD，判读规则在运行前写入 `PROTOCOL.md` 第 7 节）：

| 采样 | 方法池 | 对 GlobalStacking | 对 EqualWeight | 对最低单方法 cell2location |
|---|---|---|---|---|
| 类型均衡 | strong2 | −0.24% [−0.0013, −0.0001] 更好 | −0.42% 更好 | +0.36% [−0.00003, +0.0021] 未见差别 |
| | expanded4 | −0.53% [−0.0024, −0.0008] 更好 | −2.95% 更好 | +0.43% [−0.0001, +0.0026] 未见差别 |
| | full6 | −0.59% [−0.0027, −0.0009] 更好 | −8.05% 更好 | +0.39% [−0.0003, +0.0026] 未见差别 |
| 自然频率 | strong2 | −0.15% [−0.0011, +0.0003] 未见差别 | −2.29% 更好 | +0.60% [+0.0007, +0.0025] **更差** |
| | expanded4 | −2.80% [−0.0091, −0.0060] 更好 | −9.30% 更好 | −2.13% [−0.0074, −0.0040] 更好 |
| | full6 | **+1.75% [+0.0027, +0.0066] 更差** | −6.58% 更好 | +0.59% [−0.0004, +0.0037] 未见差别 |

RMSE（CTW_SoftOpt 减 GlobalStacking）：矩阵 RMSE 在 3 组更低（均衡 expanded4 −0.00018、均衡 full6 −0.00013、自然 expanded4 −0.00053），3 组更高（均衡 strong2 +0.00007、自然 strong2 +0.00008、自然 full6 +0.00216，即 0.0596 对 0.0574）；聚合 RMSE 同样 3 组更低（−0.0046、−0.0039、−0.0135）、3 组更高（+0.0023、+0.0036、+0.0429）。类型均衡 strong2 中，等权平均的矩阵 RMSE（0.060655）和聚合 RMSE（1.557036）也低于 CTW_SoftOpt（0.060684、1.558166）。

事后描述（`calibration_vs_test_softopt_globalstacking.csv`，不重新拟合）：在**校准伪位点**上，CTW_SoftOpt 的 JSD 比 GlobalStacking 低 1.2%–5.0%；到**测试伪位点**上缩小为 0.2%–2.8%，自然频率 full6 由 −4.1% 变为 +1.7%。校准来源只有 200 个细胞（最小类 1 个），26 类 × 6 方法共 156 个权重在这批细胞上估计，对新细胞的泛化有限。

权重（full6，CTW_SoftOpt）：26 类中权重最大的方法，类型均衡为 cell2location 12、CARD 8、SPOTlight 3、Tangram 2、CellDART 1；自然频率为 cell2location 12、RCTD 6、CARD 3、Tangram 3、SPOTlight 2；两种采样下相同的有 11 类。GlobalStacking（full6）：类型均衡 cell2location 0.52、CARD 0.37；自然频率 cell2location 0.59、Tangram 0.39。

预先定义的低成本方法池 `five_noC2L`（不含 cell2location，历史上没有对应数字）：CTW_SoftOpt 对 GlobalStacking −1.13%、−2.29%（都“更好”），对最低单方法 −1.99%（CARD）、−2.24%（Tangram）。

### 3.2 三方法（Tangram、NNLS_500、NNLS_marker20）

| 采样 | 方法 | JSD | 矩阵 RMSE | 聚合 RMSE |
|---|---|---:|---:|---:|
| 类型均衡 | EqualWeight | 0.303523 | 0.073280 | 1.839709 |
| | GlobalStacking | 0.301304 | 0.063878 | 1.643989 |
| | CTW_HardSelect | 0.302135 | 0.064090 | 1.647273 |
| | CTW_InvRMSE_p2 | 0.291233 | 0.065850 | 1.688292 |
| | CTW_SoftOpt | 0.290997 | 0.062577 | 1.607009 |
| | Tangram | 0.311405 | 0.065106 | 1.674798 |
| 自然频率 | EqualWeight | 0.263952 | 0.067171 | 1.672729 |
| | GlobalStacking | 0.260695 | 0.058308 | 1.478160 |
| | CTW_HardSelect | 0.262444 | 0.059030 | 1.496670 |
| | CTW_InvRMSE_p2 | 0.255102 | 0.060950 | 1.544826 |
| | CTW_SoftOpt | 0.255712 | 0.058613 | 1.487423 |
| | Tangram | 0.267120 | 0.059057 | 1.498377 |

CTW_SoftOpt 对 GlobalStacking 的 JSD：−3.42%、−1.91%（区间都在 0 以下）。**负结果**：自然频率下 JSD 最低的是 CTW_InvRMSE_p2，矩阵 RMSE 和聚合 RMSE 最低的是 GlobalStacking。

### 3.3 与历史（有错数据）第三章结论对照

| 第三章原结论 | 历史 | 修正后 | 判断 |
|---|---|---|---|
| CTW-RF 的 JSD 在 6 组里都低于全局加权 | 6/6，−1.77% 至 −4.87% | 4 组更好（−0.24% 至 −2.80%）、1 组未见差别、1 组更差（+1.75%） | **不成立**；优势缩小到多数不足 1% |
| CTW-RF 的 JSD 在 6 组里都低于最低单方法 | 6/6 | 1 组更好、4 组未见差别、1 组更差 | **不成立** |
| CTW-RF 的 JSD 在 5 组里低于等权平均 | 5/6 | 6/6（−0.42% 至 −9.30%） | 成立 |
| 两项 RMSE 各在 4 组里低于全局加权 | 4/6、4/6 | 3/6、3/6 | 更弱，互有高低 |
| 三种逐类权重估计方式中 SoftOpt 的 JSD 多数最低 | 对 HardSelect 6/6，对 InvRMSE 5/6 | 对 HardSelect 4/6（自然频率 strong2、full6 更高），对 InvRMSE 6/6 | 部分成立 |
| 候选池扩大不一定改善 | 类型均衡下 full6 差于 expanded4 | 自然频率下 full6 差于 expanded4 且差于全局加权；类型均衡下三池几乎相同 | 成立，情形不同 |
| 权重随采样方式变化 | 14 类中 5 类最大权重方法相同 | 26 类中 11 类相同 | 成立 |
| 共享池上的收益大于隔离后的收益 | full6 对全局加权 −10.4% 对 −3.7%/−4.7% | −14.5% 对 −0.59%/+1.75% | 成立且差距更大 |
| 5 个零真值类别的权重无含义 | 是 | 修正后 26 类都有来源细胞，不再出现 | 该问题消失 |
| 三方法：均衡下 InvRMSE 的 JSD 最低，自然频率下 CTW 三项最低 | 是 | 均衡下 CTW 三项最低；自然频率下 InvRMSE 的 JSD 最低、全局加权的 RMSE 最低 | 具体格局改变，“领先很小、互有胜负”不变 |

**总的判断**：修正数据后，共享参考池上的相对优势（会议稿）仍在且更大；一旦参考、校准、测试来源细胞严格隔离，细胞类型级权重相对全局权重的优势基本消失，相对最好的单方法没有优势，稳定存在的只有相对等权平均的优势。第三章原来“细胞类型级权重带来小幅但方向一致的 JSD 改善”的结论需要改写。

## 4. 环境差异、偏离与失败记录

| 项目 | 实验机（记录） | 本机 | 影响 |
|---|---|---|---|
| 环境管理 | Conda 多环境 | 无 Conda；Python 用 uv 建的 venv，R 用 4.3.3 + 独立库目录 `D:\ctwrf_reval\Rlib` | `kit/runner_local.py` 由 `local_laptop/make_runner_local.py` 从 `runner.py` 生成，只替换解释器定位；历史批处理脚本通过 `conda_shim.cmd` 调 Rscript |
| Tangram | Python 3.7.12 环境（TRANSFER.md） | Python 3.12，tangram-sc 1.0.3，torch 2.5.1 CPU（即 CARR 的环境） | TRANSFER.md 提醒不要套用 CARR 的 Tangram 版本；本机没有实验机的版本清单，无法对齐，记为未消除的差异 |
| CellDART | CellDART-GPU 环境 | Python 3.10，TensorFlow 2.10.1（CPU），源码 `mexchy1000/CellDART@f05d80c` | 设备不同 |
| cell2location | cell2loc_env，脚本写死 CPU | Python 3.10，cell2location 0.1.4，scvi-tools 1.1.2，pyro 1.8.6，torch 2.1.2+cu121；**改用 GPU** | 脚本只改一行（`accelerator` cpu→gpu），副本在 `local_laptop/gpu/`，原件 SHA-256 照常核对。原因：按原设置本机 CPU 单线程一次映射约 26 小时 |
| CARD | 独立 R 4.5.1 | R 4.3.3，CARD 1.1（GitHub `2d64b91`），MuSiC 1.0.0 | R 版本不同 |
| RCTD | conda 环境 | spacexr 2.2.1（GitHub `6be4901`） | 共享池按 kit 设置 doublet 单核（8159 秒）；严格隔离按历史批处理 full 模式 4 核 |
| SPOTlight | conda 环境 | SPOTlight 0.1.7 + Seurat 4.4.0 / SeuratObject 4.1.4（装在独立库） | 见失败记录 2 |
| SpaDAMA / SpaJoint | 实验机本地工程 | `wenwenmin/SpaDAMA@4306012`、`zichang96/SpaJoint@cf9aec3`；与 cell2location 旧环境共用（torch 2.6.0+cu124） | 源码版本未与实验机核对 |
| 评分 | Docker 镜像 `carr/tangram-gpu:v1` + Nextflow | 本机 Python 3.12（NumPy 2.5.5、pandas 3.1.1、SciPy 1.18.1），`CTW_LOCAL_SCORE=1` | 无 Docker、无 WSL；`runner check` 中 DockerFusion、Nextflow 两项在本机不适用 |
| cell2location 先验 | 共享池 6（kit）、严格隔离 8（历史批处理） | 同左 | 五月会议稿实际取值仍未证实 |

完整版本清单：证据目录 `env_versions_laptop/`。

失败与重跑（日志都保留）：

1. 共享池 cell2location 第一次按原脚本在 CPU 上运行，映射阶段 4.75 秒/轮，手动终止（目录 `20261229_052037_*`），改 GPU 后 2726 秒完成。
2. 严格隔离的 SPOTlight 首轮 4 个任务全部失败：SPOTlight 0.1.7 与 Seurat 5 不兼容（`subscript out of bounds`）。在独立库装 Seurat 4.4.0 后重跑成功。失败日志在 `S_six_method/logs_attempt1_seurat5/`。
3. 严格隔离的 cell2location 第一次启动后挂起 44 分钟（未设无界面绘图后端），终止后加 `MPLBACKEND=Agg` 重跑成功。挂起日志保留为 `*.hung_no_agg.log`。
4. 现成的 `D:\tools\venv_c2l` 中 cell2location 无法导入（pyro 版本不配套），未使用，另建环境。
5. Tangram 在共享池上跑了两次（复用键调整前后），两次预测的最大绝对差为 1.7e-4，采用第二次。

历史脚本的改动（全部列在证据目录 `F_conference/patched_scripts/substitution_log.json`）：只替换输入/输出路径；`ctw_matched_fusion_comparisons_batch.py` 和 `ctw_endecon_aggregation_batch.py` 的“19 类”断言改为“标签集合恰为 L1–L26”。融合、指标、种子、折数、轮数没有任何改动。没有根据测试结果调整任何参数。

## 5. 没有做的

- DLPFC 部分没有重跑（与 seqFISH+ 建库错误无关，TRANSFER.md 也要求未发现关联前不盲目重跑）。
- 没有历史 2000 伪位点文件，未做历史回放；“Cell IDs identical: False”的原因仍以实验机的结论为准。
- 没有与实验机的修正数据做逐字节比对（不同 pandas 版本写出的 CSV 可能不同），只在数值上由两套脚本互相核对。
- 严格隔离只有一次划分（种子 2026）；两种采样、各方法池共用同一批细胞，不是独立重复。
