library(CARD)
library(Matrix)
library(MuSiC)

# =========================================================
# 0. 路径配置
# =========================================================
BASE_DIR <- "D:/Research/STdeconv_benchmark/data/groundtruth/self_benchmark_cortex_svz_2000spots"
OUT_DIR  <- file.path(BASE_DIR, "predictions")
if (!dir.exists(OUT_DIR)) {
  dir.create(OUT_DIR, recursive = TRUE)
}

# =========================================================
# 1. 读取空间表达（spot x gene）
# =========================================================
org_st_count <- read.csv(
  file.path(BASE_DIR, "pseudo_spot_expression.csv"),
  header = TRUE,
  row.names = 1,
  check.names = FALSE
)

# =========================================================
# 2. 读取单细胞参考表达（cell x gene）
#    CARD 需要 gene x cell，所以后面要转置
# =========================================================
sc_exp_raw <- read.csv(
  file.path(BASE_DIR, "sc_reference_counts.csv"),
  header = TRUE,
  row.names = 1,
  check.names = FALSE
)

# 转成 gene x cell
sc_exp <- t(as.matrix(sc_exp_raw))

# =========================================================
# 3. 读取单细胞标签
# =========================================================
sc_anno <- read.csv(
  file.path(BASE_DIR, "sc_reference_labels.csv"),
  header = TRUE,
  row.names = 1,
  check.names = FALSE,
  stringsAsFactors = FALSE
)

# =========================================================
# 4. 读取空间坐标
# =========================================================
st_location <- read.csv(
  file.path(BASE_DIR, "pseudo_spot_locations.csv"),
  header = TRUE,
  row.names = 1,
  check.names = FALSE
)

# 只取真正坐标列
spatial_location <- st_location[, c("x", "y"), drop = FALSE]
colnames(spatial_location) <- c("x", "y")
spatial_location$x <- as.numeric(spatial_location$x)
spatial_location$y <- as.numeric(spatial_location$y)

# =========================================================
# 5. 转成 CARD 需要的 spatial_count: gene x spot
#    现在 org_st_count 是 spot x gene
# =========================================================
spatial_count <- t(as.matrix(org_st_count))

# =========================================================
# 6. 清理名字并对齐 gene
# =========================================================
rownames(sc_exp) <- trimws(rownames(sc_exp))
rownames(spatial_count) <- trimws(rownames(spatial_count))

common_gene <- intersect(rownames(sc_exp), rownames(spatial_count))
cat("common genes =", length(common_gene), "\n")

if (length(common_gene) == 0) {
  cat("head(rownames(sc_exp)):\n")
  print(head(rownames(sc_exp)))
  cat("head(rownames(spatial_count)):\n")
  print(head(rownames(spatial_count)))
  stop("No common gene names after cleanup.")
}

sc_exp <- sc_exp[common_gene, , drop = FALSE]
spatial_count <- spatial_count[common_gene, , drop = FALSE]

# =========================================================
# 7. 对齐 spot
# =========================================================
colnames(spatial_count) <- as.character(colnames(spatial_count))
rownames(spatial_location) <- as.character(rownames(spatial_location))

common_spot <- intersect(colnames(spatial_count), rownames(spatial_location))
cat("common spots =", length(common_spot), "\n")

if (length(common_spot) == 0) {
  cat("head(colnames(spatial_count)):\n")
  print(head(colnames(spatial_count)))
  cat("head(rownames(spatial_location)):\n")
  print(head(rownames(spatial_location)))
  stop("No common spots between spatial_count and spatial_location.")
}

spatial_count <- spatial_count[, common_spot, drop = FALSE]
spatial_location <- spatial_location[common_spot, , drop = FALSE]

# =========================================================
# 8. 对齐单细胞标签和参考表达
#    sc_exp: gene x cell
#    sc_anno: 行名应该是 cell_id
# =========================================================
colnames(sc_exp) <- as.character(colnames(sc_exp))
rownames(sc_anno) <- as.character(rownames(sc_anno))

common_cell <- intersect(colnames(sc_exp), rownames(sc_anno))
cat("common cells =", length(common_cell), "\n")

if (length(common_cell) == 0) {
  cat("head(colnames(sc_exp)):\n")
  print(head(colnames(sc_exp)))
  cat("head(rownames(sc_anno)):\n")
  print(head(rownames(sc_anno)))
  stop("No common cells between sc_exp and sc_anno.")
}

sc_exp <- sc_exp[, common_cell, drop = FALSE]
sc_anno <- sc_anno[common_cell, , drop = FALSE]

# =========================================================
# 9. 构造 sc_meta
# =========================================================
sc_count <- Matrix(as.matrix(sc_exp), sparse = TRUE)

sc_meta <- data.frame(
  cellID = colnames(sc_count),
  cellType = sc_anno$label,
  sampleInfo = "sample1",
  stringsAsFactors = FALSE
)
rownames(sc_meta) <- sc_meta$cellID

cat("sc_count dim (gene x cell) =", dim(sc_count), "\n")
cat("spatial_count dim (gene x spot) =", dim(spatial_count), "\n")
cat("spatial_location dim =", dim(spatial_location), "\n")
cat("n cell types =", length(unique(sc_meta$cellType)), "\n")

# =========================================================
# 10. 创建 CARD 对象
# =========================================================
CARD_obj <- createCARDObject(
  sc_count = as.matrix(sc_exp),
  sc_meta = sc_meta,
  spatial_count = spatial_count,
  spatial_location = spatial_location,
  ct.varname = "cellType",
  ct.select = unique(sc_meta$cellType),
  sample.varname = "sampleInfo",
  minCountGene = 5,
  minCountSpot = 5
)

# =========================================================
# 11. 运行 CARD
# =========================================================
CARD_obj <- CARD_deconvolution(CARD_object = CARD_obj)

# =========================================================
# 12. 保存结果
# =========================================================
out_csv <- file.path(OUT_DIR, "CARD_self_benchmark.csv")

write.csv(
  CARD_obj@Proportion_CARD,
  out_csv
)

cat("DONE\n")
cat("Output:", out_csv, "\n")