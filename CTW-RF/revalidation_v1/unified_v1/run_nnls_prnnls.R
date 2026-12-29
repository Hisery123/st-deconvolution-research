#!/usr/bin/env Rscript
# NNLS 与 PR-NNLS 在 CTW-RF 严格隔离基准上的运行脚本。
# 计算步骤取自 Spotless-lightweight/records/2026-12-24_complete_experiments/
# efficiency_pilot_v1/run_A5_A.R（T=5，均值下限 1，阈值 0.02），只把读入改为 CSV。
# 用法：Rscript run_nnls_prnnls.R <含 sc_reference_*.csv 与 pseudo_spot_expression.csv 的目录> <输出目录>
suppressMessages(library(nnls))
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 2)
indir <- args[1]; outdir <- args[2]
dir.create(outdir, recursive = TRUE, showWarnings = FALSE)

ref <- read.csv(file.path(indir, "sc_reference_counts.csv"), row.names = 1, check.names = FALSE)
lab <- read.csv(file.path(indir, "sc_reference_labels.csv"), check.names = FALSE)
sp  <- read.csv(file.path(indir, "pseudo_spot_expression.csv"), row.names = 1, check.names = FALSE)
stopifnot(identical(rownames(ref), as.character(lab$cell_uid)))

types <- sort(unique(as.character(lab$label)))
ref <- as.matrix(ref)
basis <- sapply(types, function(t) colMeans(ref[lab$label == t, , drop = FALSE]))  # 基因 x 类型，原始计数的类内均值
genes <- intersect(rownames(basis), colnames(sp))
basis <- basis[genes, , drop = FALSE]
y_all <- t(as.matrix(sp[, genes, drop = FALSE]))                                  # 基因 x 位点
cat("genes", length(genes), "types", ncol(basis), "spots", ncol(y_all), "\n")

t0 <- proc.time()[["elapsed"]]
nn <- t(apply(y_all, 2, function(y) { x <- nnls(basis, y)$x; x / sum(x) }))
t_nnls <- proc.time()[["elapsed"]] - t0

t0 <- proc.time()[["elapsed"]]
pr <- t(apply(y_all, 2, function(y) {
  x <- nnls(basis, y)$x
  for (k in seq_len(5)) {
    mu <- as.vector(basis %*% x)
    sw <- 1 / sqrt(pmax(mu, 1))
    x <- nnls(basis * sw, y * sw)$x
  }
  x / sum(x)
}))
stopifnot(all(is.finite(pr)), all(pr >= 0))
pr[pr < 0.02] <- 0
stopifnot(all(rowSums(pr) > 0))
pr <- pr / rowSums(pr)
t_pr <- proc.time()[["elapsed"]] - t0

stopifnot(all(is.finite(nn)), all(nn >= 0))
colnames(nn) <- colnames(pr) <- types
rownames(nn) <- rownames(pr) <- colnames(y_all)
write.csv(nn, file.path(outdir, "NNLS_prediction.csv"), quote = FALSE)
write.csv(pr, file.path(outdir, "PRNNLS_prediction.csv"), quote = FALSE)
info <- c(sprintf("indir=%s", indir), sprintf("n_genes=%d", length(genes)), sprintf("n_types=%d", ncol(basis)),
          sprintf("n_spots=%d", ncol(y_all)), sprintf("seconds_NNLS=%.3f", t_nnls), sprintf("seconds_PRNNLS=%.3f", t_pr),
          sprintf("nnls_version=%s", as.character(packageVersion("nnls"))), sprintf("R=%s", R.version.string))
writeLines(info, file.path(outdir, "run_info.txt"))
cat(info, sep = "\n")
