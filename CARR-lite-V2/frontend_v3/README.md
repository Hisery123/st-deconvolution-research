# CARR 前端 V3

Tangram 类型谱映射 + 基因可靠性权重 + 只用参考细胞、5 折交叉拟合的 CARR 稀有类型校准。

- 协议（指标、阈值、数据边界，先于结果写定）：[PROTOCOL.md](PROTOCOL.md)
- 模块来源与新颖性：[LITERATURE_AND_NOVELTY.md](LITERATURE_AND_NOVELTY.md)
- 结果与结论：[RESULTS.md](RESULTS.md)

## 流程

| 步骤 | 做什么 | 读真值吗 |
|---|---|---|
| `step1_prepare.py` | 按类型分层把参考细胞分成 5 折；每折用本折细胞合成训练点，其余细胞用于映射 | 否 |
| `step2_map.py` | 每个前端用完全相同的设置映射训练点和测试点（GPU） | 否 |
| `step3_calibrate.py` | 合并各折训练行，为每个前端单独训练 CARR；校正测试点并对各折取平均 | 否 |
| `step4_evaluate.py` | 评分 | **是，只有这一步** |
| `step5_summarize.py` / `step6_contrasts.py` | 第一阶段筛选判定 / 第二阶段预定对比 | 只读评分 |

损失函数：

$$L=-\frac{\sum_g w_g\cos(G_g,\hat G_g)}{\sum_g w_g}-\lambda_{g2}\,\frac1n\sum_i\cos(G_i,\hat G_i)+\lambda_d\,\mathrm{KL}(d\,\|\,\hat d),\qquad w_g=\frac{\hat\sigma^2_{\text{between}}}{\hat\sigma^2_{\text{between}}+\overline{s^2/n}+\bar\mu_g/N}$$

权重乘在每个基因的余弦项上；直接缩放矩阵的基因列不会改变余弦（单元测试已验证）。权重取 1、λ_g2 取 0 时与官方 Tangram 1.0.3 一致（单元测试：细胞模式差 < 1e-5，类型谱模式差 < 1e-4）。

## 在 Windows 上运行

前提：WSL Ubuntu、Docker、`~/nextflow`、镜像 `carr/tangram-gpu:v1`、已有的 `rarecell_52scenario_suite`。不需要 `spot_metadata.csv`，不需要新下载数据。

1. 更新仓库（代理按本机情况）：

```powershell
git -c http.proxy=http://127.0.0.1:7897 -C "D:\Research\st-deconvolution-research" pull --ff-only
```

2. 环境检查，约几分钟。成功标志：最后一行 `CHECK PASSED`。

```powershell
powershell -ExecutionPolicy Bypass -File "D:\Research\st-deconvolution-research\CARR-lite-V2\frontend_v3\run.ps1" check
```

3. 冒烟测试（20 轮，数字没有意义）。成功标志：最后一行 `FINISHED`。

```powershell
powershell -ExecutionPolicy Bypass -File "D:\Research\st-deconvolution-research\CARR-lite-V2\frontend_v3\run.ps1" smoke
```

4. 第一阶段：B08 筛选（6 个任务）。

```powershell
powershell -ExecutionPolicy Bypass -File "D:\Research\st-deconvolution-research\CARR-lite-V2\frontend_v3\run.ps1" stage1
```

5. 第二阶段：四个确认场景（40 个任务，估计 1–2 小时，按开发机速度推算，未在你的机器上测过）。预期 `primary` 一行的 `delta_AUROC` 约为 0.046，`PASS` 为 True；不同显卡和 PyTorch 版本会有很小的差异。

```powershell
powershell -ExecutionPolicy Bypass -File "D:\Research\st-deconvolution-research\CARR-lite-V2\frontend_v3\run.ps1" confirm
```

- 中断后重复同一条命令即可续跑。
- Nextflow 若报错，在命令末尾加 `-Plain`，用同一镜像、不经 Nextflow 跑同一份任务清单。
- 结果写到 `D:\Research\carr_v3_runs\<阶段>\summary`，不会改动仓库和旧结果；trace、report、timeline 在同级 `reports`。
- 数据或输出位置不同时，在 WSL 中设置 `CARR_DATA`、`CARR_OUT` 后运行 `run.sh`。

## 换成别的数据

`step1`–`step3` 只需要：参考计数矩阵（细胞 × 基因）、标签表、空间计数矩阵（点 × 基因），以及声明的稀有类型。每个稀有类型至少要有 2 个参考细胞；少于约 20 个时不要期望可靠。

## 测试

`python tests/run_tests.py`，约一分钟，覆盖：与官方 Tangram 一致、权重确实改变损失、特征与归档 CARR 一致、质量转移守恒且与顺序无关、各折不重叠、整条流程在真值文件生成之前就能跑完。
