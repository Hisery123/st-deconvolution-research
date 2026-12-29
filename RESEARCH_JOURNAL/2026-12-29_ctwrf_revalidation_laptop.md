# 2026-12-29 CTW-RF 修正数据复验（笔记本电脑，Claude 自主执行）

状态：COMPLETED。详细数字、与历史的逐条对照、环境差异和失败记录见
[复验结果记录](../CTW-RF/experiments/records/2026-12-29_revalidation_laptop_results.md)；原始结果表在
[证据目录](../CTW-RF/experiments/thesis_evidence/2026-12-29_revalidation_laptop/)。

## 做了什么

1. 同步到 `042fb4a`，读 `revalidation_v1/README.md`、`TRANSFER.md`。`CTW_PRIVATE.zip` 本机没有找到，未使用。
2. 用此前做 CARR 实验时下载的官方 seqFISH+ 文件（SHA-256 与清单一致）在本机重建修正数据：836 个互不相同的细胞、26 类、10 000 基因、2000 伪位点。两套独立脚本（`portable_build.py`、`step1_build_fixed.py`）的参考表达和标签逐元素相同。
3. 适配本机环境（无 Conda、无 Docker/WSL）：Rtools43 + 独立 R 库（CARD、MuSiC、spacexr、SPOTlight 0.1.7、Seurat 4.4.0），uv 建的 CellDART、cell2location 环境，官方仓库的 SpaDAMA、SpaJoint、CellDART 源码。
4. 会议稿协议（共享池）：八个基础方法全部跑通并验收；六/八方法五种融合规则；历史消融与逐一剔除脚本；五折验证与幂次敏感性；3 种子 × 3 方法池同折对照；全局加权及校准量敏感性；EnDecon 式聚合。
5. 第三章协议（严格隔离）：在修正参考上重新三向划分（416/200/220，审计通过），三方法实验，六种原始方法 24 次运行，四个方法池的五种融合对照，测试伪位点配对自助区间。

## 结论（都是已验证结果）

- 共享参考池上，会议稿的相对结论成立且更强：CTW-RF 的平均逐类 RMSE 比最好的单方法低 22.6%（六方法）/ 23.8%（八方法），对全局加权的 JSD 低 14.5%。最好的单方法由 CARD 变为 Tangram；会议稿的 0.724 / 20.1% 两个数字出自有错数据，不能再引用。
- 严格隔离后，第三章的主要结论**不成立**：CTW-RF 对全局加权的 JSD 在 6 组条件里 4 组更好（−0.2% 至 −2.8%）、1 组未见差别、1 组更差（+1.7%）；对最好的单方法 cell2location 只有 1 组更好。稳定的只有对等权平均的优势（6/6）。
- 校准伪位点上 CTW-RF 对全局加权有 1.2%–5.0% 的优势，到测试伪位点上大部分消失：逐类权重在 200 个校准来源细胞上估计，对新细胞的泛化有限。
- 负结果全部保留在记录里（CARD、SpaJoint 权重为零；去掉 SPOTlight 略好；InvRMSE p=8 的 JSD 略低；联合优化变体更好；双方法和四方法池里 cell2location 单方法的 JSD 更低；等）。

## 偏离

- cell2location 由 CPU 改为 GPU（一行，副本在 `local_laptop/gpu/`）。
- 两个历史脚本的“19 类”断言改为核对标签集合 L1–L26。
- 其余见记录第 4 节。没有根据测试结果调整任何参数。

## 没做的

DLPFC 未重跑；未做历史 2000 伪位点回放；未与实验机修正数据逐字节比对；实验机上尚无对应的正式复验结果可交叉核对。

## 下一步

1. （2026-12-30 取消：作者决定以本机官方仓库版本的结果为准，不再比对实验机版本。）原计划：用户提供 `CTW_PRIVATE.zip` 后：运行 `verify_transfer.py`，比较 P/models 与本机所用源码、P/audit/env 与本机版本；有实质差异的方法重跑。
2. 学位论文第三章及摘要、绪论、第七章已按本记录改写（本机 `master_thesis_v5`，未入库）。
