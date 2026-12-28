# CTW-RF 会议实验复验 v1

本轮只检验按原始行序重建输入后，融合相对单方法和其他加权规则的表现。行序对应关系是重建假设。沿用同一参考池混合，每点抽 8 个细胞，2000 个伪位点，仅在位点上做五折。不能据此宣称来源细胞严格隔离或独立生物学验证。

## 路径和运行

解压后入口应为 D:\Research\CTWRF_revalidation_v1\kit\run.ps1。同级目录 row_order_20261228T125358Z 存放重建数据，batch_v1 存放新日志与输出。不要直接运行 src 中的历史脚本，原路径可能指向旧结果。

1. 入口参数 -Mode check 校验建库配置、文件摘要、ID 和标签，检查八种方法依赖、Docker 模拟融合、WSL 和 Nextflow 版本及 Windows Python 互操作。检查会写日志和脚本副本，不训练。见 batch_v1/checks 下各时间目录的 report.json、各方法 probe.log、DockerFusion/score.log、Nextflow/wsl.log。导入超时也会报失败。版本探测不能证明工作流已跑通。
2. 确认环境后，-Mode run -Pool core 用 Ubuntu Nextflow 串行调用 Windows 环境执行六方法。-Pool all 加入 SpaDAMA、SpaJoint，八方法对应旧表 0.724314 的候选池。六方法对应 0.725668。两套结果分别保留。-Mode plain 可绕过 Nextflow。融合均用本地 carr/tangram-gpu:v1 离线运行。勿并发启动多个入口。
3. 同一入口重启时按脚本、输入、部分环境记录和预测摘要复用已验收输出。依赖如有手工变更，先把 batch_v1 改名保留，再重新运行。失败尝试保留日志。-Mode score 只对指定池已有完整预测评分。默认池为 core。
4. score6 或 score8 的时间目录保存 metrics.csv、folds.csv、折外预测、各折权重、summary.json 和来源记录。每个池分别比较 SimpleAverage、GlobalInvRMSE、CellTypeHardSelect、CellTypeInvRMSE 和 CTW-RF。按位点五折，种子 2026。按同一套输入比较每类 RMSE 均值和相对最佳单方法的降幅，并报告矩阵 RMSE、JSD、逐类结果。19 类与 26 类的逐类 RMSE 总和不能直接对比。最佳单方法为事后描述性参照。

## 复验取值与限制

- 11 个原件保留在 src。adapters 改写工作路径，只给基方法复制参考表达、参考标签、空间表达和坐标。SpaDAMA 类别来自参考，SpaJoint 准备文件排除真值。目录分离不提供操作系统沙箱。检查数值、行列名与行和，仍需查全零列及模型内部类别顺序。
- Tangram 采用 CPU、cells、3000 基因、500 轮、rna_count_based。RCTD 按旧日志采用 doublet、单核、CELL_MIN_INSTANCE 2，尽管每点混合 8 个细胞。SPOTlight 采用 cl_n 3、hvg 2000、uv、nsNMF。CARD 和 CellDART 使用 self 版本，CARD 未另设随机种子。CARD 优先使用 D:/R/R-4.5.1/bin/Rscript.exe，再查 PATH。
- cell2location 按上传脚本默认先验 6，参考训练上限 250，映射上限 20000。后期批处理用 8，五月实际先验尚未确认。不得把本轮称为确切复刻。SpaDAMA 和 SpaJoint 依赖本机原工程模块，路径见 runner.py 的 PACKAGES。
- 融合计算参考 Hisery123/st-deconvolution-research 下 CTW-RF/source-snapshot/evaluation & visualization/run_ctwr_ablation_robustness_2000spots.py，优化失败时中止。脚本校验参照 CTW-RF/experiments/ctw_six_baselines_cell_disjoint_batch.py。六个原件匹配该批处理的摘要，不证明五月实际版本。三个来源的摘要见 manifest.json。
- 交付前仅用模拟预测测试融合、折外隔离、错误输出拦截和复用逻辑。尚未在实验机验证 R、Windows、Docker、Nextflow 或八种模型的实际运行。结果需包含失败和负结果。
