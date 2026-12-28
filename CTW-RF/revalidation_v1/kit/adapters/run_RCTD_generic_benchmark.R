suppressPackageStartupMessages({
  library(spacexr)
  library(Matrix)
})

# ============================================================
# 0. 简单命令行参数读取
# ============================================================
get_arg <- function(flag, default = NULL) {
  args <- commandArgs(trailingOnly = TRUE)

  # 支持 --key value
  idx <- match(flag, args)
  if (!is.na(idx) && idx < length(args)) {
    return(args[idx + 1])
  }

  # 支持 --key=value
  prefix <- paste0(flag, "=")
  hit <- grep(paste0("^", prefix), args, value = TRUE)
  if (length(hit) > 0) {
    return(sub(prefix, "", hit[1], fixed = TRUE))
  }

  return(default)
}

base_dir <- get_arg(
  "--base_dir",
  normalizePath(getwd(), winslash="/")
)

out_dir <- get_arg(
  "--out_dir",
  file.path(base_dir, "predictions")
)

max_cores <- as.integer(get_arg("--max_cores", "1"))
doublet_mode <- get_arg("--doublet_mode", "doublet")

# 注意：这里默认改成 2，避免只有 1 个细胞的 cell type 导致 RCTD 崩掉
cell_min_instance <- as.integer(get_arg("--CELL_MIN_INSTANCE", "2"))

dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)

out_matrix_norm_fp <- file.path(out_dir, "RCTD_self_benchmark.csv")
out_matrix_raw_fp  <- file.path(out_dir, "RCTD_raw_weights.csv")
out_info_fp        <- file.path(out_dir, "RCTD_run_info.txt")
out_ct_info_fp     <- file.path(out_dir, "RCTD_reference_cell_type_counts.csv")

# ============================================================
# 1. 工具函数
# ============================================================
detect_label_column <- function(df) {
  candidates <- c("label", "cell_type", "celltype", "annotation", "Subset", "cluster")
  for (col in candidates) {
    if (col %in% colnames(df)) {
      return(col)
    }
  }

  if (ncol(df) == 1) {
    return(colnames(df)[1])
  }

  stop(
    paste0(
      "Cannot detect label column from: ",
      paste(colnames(df), collapse = ", "),
      "\nPlease rename one column to label/cell_type or keep a single-column CSV."
    )
  )
}

detect_xy_columns <- function(df) {
  pairs <- list(
    c("x", "y"),
    c("X", "Y"),
    c("coord_x", "coord_y")
  )

  for (pair in pairs) {
    if (pair[1] %in% colnames(df) && pair[2] %in% colnames(df)) {
      return(pair)
    }
  }

  stop(
    paste0(
      "Cannot detect x/y columns from: ",
      paste(colnames(df), collapse = ", "),
      "\nExpected columns like x,y or X,Y."
    )
  )
}

coerce_raw_counts <- function(df, name, atol = 1e-6) {
  mat <- as.matrix(df)
  storage.mode(mat) <- "numeric"

  if (any(is.na(mat))) {
    stop(paste0(name, " contains NA after numeric conversion."))
  }

  if (any(mat < 0)) {
    stop(paste0(name, " contains negative values. RCTD requires non-negative counts."))
  }

  if (!all(abs(mat - round(mat)) < atol)) {
    message("[WARN] ", name, " contains non-integer values.")
    message("       RCTD usually expects raw counts.")
    message("       I will keep current values, but if these are log-normalised data, results may be unreliable.")
    return(as.data.frame(mat, check.names = FALSE))
  }

  mat <- round(mat)
  return(as.data.frame(mat, check.names = FALSE))
}

normalize_weights_safe <- function(weights) {
  # 有些 spacexr 版本有 normalize_weights，有些版本可能不暴露
  if (exists("normalize_weights", mode = "function")) {
    return(normalize_weights(weights))
  }

  mat <- as.matrix(weights)
  rs <- rowSums(mat)
  rs[rs == 0] <- NA
  mat <- sweep(mat, 1, rs, "/")
  mat[is.na(mat)] <- 0
  return(mat)
}

# ============================================================
# 2. 读取输入文件
# ============================================================
sp_path    <- file.path(base_dir, "pseudo_spot_expression.csv")
sc_path    <- file.path(base_dir, "sc_reference_counts.csv")
label_path <- file.path(base_dir, "sc_reference_labels.csv")
loc_path   <- file.path(base_dir, "pseudo_spot_locations.csv")

message("============================================================")
message("[1/6] Loading input files")
message("============================================================")
message("base_dir = ", base_dir)

st_df    <- read.csv(sp_path, header = TRUE, row.names = 1, check.names = FALSE)
sc_df    <- read.csv(sc_path, header = TRUE, row.names = 1, check.names = FALSE)
label_df <- read.csv(label_path, header = TRUE, row.names = 1, check.names = FALSE)
loc_df   <- read.csv(loc_path, header = TRUE, row.names = 1, check.names = FALSE)

rownames(st_df)    <- as.character(rownames(st_df))
colnames(st_df)    <- as.character(colnames(st_df))
rownames(sc_df)    <- as.character(rownames(sc_df))
colnames(sc_df)    <- as.character(colnames(sc_df))
rownames(label_df) <- as.character(rownames(label_df))
rownames(loc_df)   <- as.character(rownames(loc_df))

st_df <- coerce_raw_counts(st_df, "pseudo_spot_expression")
sc_df <- coerce_raw_counts(sc_df, "sc_reference_counts")

label_col <- detect_label_column(label_df)
xy_cols <- detect_xy_columns(loc_df)
xcol <- xy_cols[1]
ycol <- xy_cols[2]

# ============================================================
# 3. 对齐 cell / spot / gene
# ============================================================
message("")
message("============================================================")
message("[2/6] Aligning cells, spots, and genes")
message("============================================================")

common_cells <- intersect(rownames(sc_df), rownames(label_df))
if (length(common_cells) == 0) {
  stop("No overlapping cell ids between sc_reference_counts.csv and sc_reference_labels.csv")
}

sc_df <- sc_df[common_cells, , drop = FALSE]
label_df <- label_df[common_cells, , drop = FALSE]

common_spots <- intersect(rownames(st_df), rownames(loc_df))
if (length(common_spots) == 0) {
  stop("No overlapping spot ids between pseudo_spot_expression.csv and pseudo_spot_locations.csv")
}

st_df <- st_df[common_spots, , drop = FALSE]
loc_df <- loc_df[common_spots, , drop = FALSE]

common_genes <- intersect(colnames(sc_df), colnames(st_df))
if (length(common_genes) == 0) {
  stop("No overlapping genes between sc_reference_counts.csv and pseudo_spot_expression.csv")
}

sc_df <- sc_df[, common_genes, drop = FALSE]
st_df <- st_df[, common_genes, drop = FALSE]

# 保存完整 cell type 顺序，后面输出时用来补 0 列
original_cell_types <- sort(unique(as.character(label_df[[label_col]])))

# ============================================================
# 4. 删除 reference 中细胞数太少的 cell type
# ============================================================
message("")
message("============================================================")
message("[3/6] Filtering rare cell types and genes")
message("============================================================")

ct_count <- table(as.character(label_df[[label_col]]))
keep_cell_types <- names(ct_count)[ct_count >= cell_min_instance]
drop_cell_types <- names(ct_count)[ct_count < cell_min_instance]

message("Cell type counts before filtering:")
print(ct_count)

if (length(drop_cell_types) > 0) {
  message("")
  message("Dropping cell types with fewer than ", cell_min_instance, " cells:")
  message(paste(drop_cell_types, collapse = ", "))
} else {
  message("")
  message("No cell types dropped.")
}

ct_info <- data.frame(
  cell_type = names(ct_count),
  n_cells = as.integer(ct_count),
  keep = names(ct_count) %in% keep_cell_types
)

write.csv(
  ct_info,
  out_ct_info_fp,
  row.names = FALSE,
  quote = FALSE
)

keep_cells <- as.character(label_df[[label_col]]) %in% keep_cell_types
sc_df <- sc_df[keep_cells, , drop = FALSE]
label_df <- label_df[keep_cells, , drop = FALSE]

if (length(unique(label_df[[label_col]])) < 2) {
  stop("After filtering rare cell types, fewer than 2 cell types remain.")
}

# 过滤掉在 sc 或 ST 中全 0 的 gene
gene_mask <- (colSums(sc_df) > 0) & (colSums(st_df) > 0)
sc_df <- sc_df[, gene_mask, drop = FALSE]
st_df <- st_df[, gene_mask, drop = FALSE]

message("")
message("After filtering:")
message("sc_df shape: cell x gene = ", nrow(sc_df), " x ", ncol(sc_df))
message("st_df shape: spot x gene = ", nrow(st_df), " x ", ncol(st_df))
message("n_cell_types used by RCTD = ", length(unique(label_df[[label_col]])))
message("n_cell_types in final output = ", length(original_cell_types))

# ============================================================
# 5. 转成 RCTD 需要的格式
# RCTD / spacexr:
#   Reference counts: gene x cell
#   SpatialRNA counts: gene x spot
#   coords: spot x 2
# ============================================================
message("")
message("============================================================")
message("[4/6] Building RCTD objects")
message("============================================================")

cell_types <- as.factor(as.character(label_df[[label_col]]))
names(cell_types) <- rownames(label_df)

sc_counts <- Matrix(t(as.matrix(sc_df)), sparse = TRUE)
st_counts <- Matrix(t(as.matrix(st_df)), sparse = TRUE)

coords <- loc_df[, c(xcol, ycol), drop = FALSE]
coords[[xcol]] <- as.numeric(coords[[xcol]])
coords[[ycol]] <- as.numeric(coords[[ycol]])
colnames(coords) <- c("x", "y")

if (any(is.na(coords$x)) || any(is.na(coords$y))) {
  stop("Spatial coordinates contain NA after numeric conversion.")
}

sc_reference <- Reference(
  counts = sc_counts,
  cell_types = cell_types
)

st_data <- SpatialRNA(
  counts = st_counts,
  coords = coords,
  require_int = FALSE
)

# ============================================================
# 6. 运行 RCTD
# ============================================================
message("")
message("============================================================")
message("[5/6] Running RCTD")
message("============================================================")
message("doublet_mode = ", doublet_mode)
message("max_cores = ", max_cores)
message("CELL_MIN_INSTANCE = ", cell_min_instance)

start_time <- Sys.time()

myRCTD <- create.RCTD(
  st_data,
  sc_reference,
  max_cores = max_cores,
  CELL_MIN_INSTANCE = cell_min_instance
)

myRCTD <- run.RCTD(
  myRCTD,
  doublet_mode = doublet_mode
)

end_time <- Sys.time()
elapsed <- end_time - start_time

message("")
message("RCTD finished.")
message("Elapsed time: ", elapsed)

# ============================================================
# 7. 导出结果
# ============================================================
message("")
message("============================================================")
message("[6/6] Exporting results")
message("============================================================")

weights <- myRCTD@results$weights
norm_weights <- normalize_weights_safe(weights)

raw_df <- as.data.frame(as.matrix(weights), check.names = FALSE)
norm_df <- as.data.frame(as.matrix(norm_weights), check.names = FALSE)

# 尽量按输入 pseudo spot 顺序排列
if (all(common_spots %in% rownames(norm_df))) {
  raw_df <- raw_df[common_spots, , drop = FALSE]
  norm_df <- norm_df[common_spots, , drop = FALSE]
}

# ============================================================
# 把被删除的 rare cell type 补回 0 列
# 这样输出矩阵仍然可以和 ground truth 的所有 cell type 对齐
# ============================================================
stopifnot(setequal(original_cell_types, colnames(norm_df)))
for (ct in original_cell_types) {
  if (!(ct %in% colnames(norm_df))) {
    norm_df[[ct]] <- 0
  }
  if (!(ct %in% colnames(raw_df))) {
    raw_df[[ct]] <- 0
  }
}

norm_df <- norm_df[, original_cell_types, drop = FALSE]
raw_df <- raw_df[, original_cell_types, drop = FALSE]

# 再保险：归一化一次，避免数值误差
row_sum <- rowSums(norm_df)
row_sum[row_sum == 0] <- NA
norm_df <- sweep(norm_df, 1, row_sum, "/")
norm_df[is.na(norm_df)] <- 0

write.csv(raw_df, out_matrix_raw_fp, quote = FALSE)
write.csv(norm_df, out_matrix_norm_fp, quote = FALSE)

# 如果有 RCTD 的 spot-level 诊断信息，也一起保存
if ("results_df" %in% names(myRCTD@results)) {
  results_df_fp <- file.path(out_dir, "RCTD_results_df.csv")
  write.csv(myRCTD@results$results_df, results_df_fp, quote = FALSE)
}

run_info <- c(
  paste0("base_dir: ", base_dir),
  paste0("out_dir: ", out_dir),
  paste0("sp_path: ", sp_path),
  paste0("sc_path: ", sc_path),
  paste0("label_path: ", label_path),
  paste0("loc_path: ", loc_path),
  paste0("sc_df cell x gene after filtering: ", nrow(sc_df), " x ", ncol(sc_df)),
  paste0("st_df spot x gene after filtering: ", nrow(st_df), " x ", ncol(st_df)),
  paste0("n_cell_types original: ", length(original_cell_types)),
  paste0("n_cell_types used by RCTD: ", length(unique(label_df[[label_col]]))),
  paste0("dropped_cell_types: ", paste(drop_cell_types, collapse = ", ")),
  paste0("doublet_mode: ", doublet_mode),
  paste0("max_cores: ", max_cores),
  paste0("CELL_MIN_INSTANCE: ", cell_min_instance),
  paste0("start_time: ", start_time),
  paste0("end_time: ", end_time),
  paste0("elapsed: ", elapsed),
  paste0("main_output: ", out_matrix_norm_fp),
  paste0("raw_output: ", out_matrix_raw_fp),
  paste0("cell_type_count_output: ", out_ct_info_fp)
)

writeLines(run_info, out_info_fp)

message("")
message("Done.")
message("Main output: ", out_matrix_norm_fp)
message("Raw weights: ", out_matrix_raw_fp)
message("Cell type count info: ", out_ct_info_fp)
message("Run info: ", out_info_fp)