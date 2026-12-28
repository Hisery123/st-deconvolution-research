# CTW-RF 修正数据复验（revalidation_v1）

历史建库脚本有两处错误，这个目录用来在修正后的数据上复验 CTW-RF 的核心结论。
方案、判读规则和成本见 [PROTOCOL.md](PROTOCOL.md)。**目前只有代码和方案，没有运行过任何反卷积方法。**

- 历史文件一律只读：`source-snapshot/`、`experiments/`、实验机上的历史数据目录和历史结果目录都不会被写入。
- 所有新文件写到独立的新目录，默认 `D:\Research\STdeconv_benchmark\revalidation_v1\`（下分 `data`、`results`、`audit`、`logs`）。
- 已存在的目录不会被覆盖；基线任务可以断点续跑。

## 文件

| 文件 | 作用 |
|---|---|
| `step0_trace_history.py` | 只读追溯：历史导出文件的细胞编号是哪一种；会议稿的 2000 伪位点数据是否出自它 |
| `step1_build_fixed.py` | 修正版建库（只改两处错误），建完自动审计，审计不过不留成品 |
| `step2_audit.py` | 自动审计：数据与官方文件逐行核对；三向划分无相同细胞、无相同表达向量 |
| `step3_run.py` | 执行两组验证；融合、基线调用、指标全部调用 `experiments/` 里的历史函数 |
| `step4_report.py` | 汇总全部结果，与历史数字并列，给出配对自助抽样区间 |
| `run_reval.ps1` | 上面各步的一行命令入口，同时把输出存到 `logs` |

## 在实验机上运行

需要这个仓库里的 `CTW-RF/experiments/`、`CTW-RF/source-snapshot/` 和本目录在一起（相对位置不变）。
在 PowerShell 里进入本目录后，按顺序执行，每一步看到 `EXIT 0` 再走下一步。

第 0 档，约 5 分钟，不跑任何方法：

```powershell
.\run_reval.ps1 trace
```

```powershell
.\run_reval.ps1 build
```

第 1 档，约 5 分钟（先检查再运行）：

```powershell
.\run_reval.ps1 s-prep -DryRun
```

```powershell
.\run_reval.ps1 s-prep
```

第 2 档，约 75 分钟：

```powershell
.\run_reval.ps1 s-base -DryRun
```

```powershell
.\run_reval.ps1 s-base
```

```powershell
.\run_reval.ps1 s-eval
```

```powershell
.\run_reval.ps1 f-prep
```

```powershell
.\run_reval.ps1 f-base
```

```powershell
.\run_reval.ps1 f-eval
```

第 3 档，cell2location，约 11 小时加 4–7 小时，需要时再跑：

```powershell
.\run_reval.ps1 s-c2l
```

```powershell
.\run_reval.ps1 f-c2l
```

跑完后重新执行 `s-eval`、`f-eval`，三个冻结方法池的结果会补进同一张表。

任何时候都可以汇总已有结果：

```powershell
.\run_reval.ps1 report
```

## 需要贴回的内容

- `trace` 的完整输出（或 `audit\step0_trace.txt`）。
- `build` 的完整输出。
- 之后每一档跑完执行一次 `report`，贴回 `results\revalidation_report.txt`。

## 说明

- 官方三文件、Python、输出根目录不在默认位置时，用 `-Official`、`-Python`、`-Root` 指定。
- 基线的解释器、环境名、训练轮数沿用历史六方法脚本的默认值；确需指定时直接调用
  `python step3_run.py S base --python-tangram <路径>`，多余参数会原样传给历史脚本。
- 对历史数据目录运行 `python step2_audit.py benchmark <历史目录>` 会报多项未通过，这是预期结果。
- 本机（写代码的电脑）只做过不跑方法的流程自测：建库与审计用的是官方文件；融合评价和汇总用的是人工构造的假预测，
  只为检查代码能走通，没有留下任何结果。`run_reval.ps1` 和调用 conda 环境的部分没有在本机运行过。
