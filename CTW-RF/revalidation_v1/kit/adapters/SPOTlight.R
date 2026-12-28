suppressPackageStartupMessages({
  library(SPOTlight)
  library(Seurat)
  library(SeuratObject)
  library(Matrix)
})

# ============================================================
# 0. 命令行参数
# ============================================================
get_arg <- function(flag, default = NULL) {
  args <- commandArgs(trailingOnly = TRUE)

  idx <- match(flag, args)
  if (!is.na(idx) && idx < length(args)) {
    return(args[idx + 1])
  }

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

seed <- as.integer(get_arg("--seed", "0"))
cl_n <- as.integer(get_arg("--cl_n", "3"))
hvg <- as.integer(get_arg("--hvg", "2000"))
transf <- get_arg("--transf", "uv")
nmf_method <- get_arg("--method", "nsNMF")
min_cont <- as.numeric(get_arg("--min_cont", "0"))

ntop_arg <- get_arg("--ntop", "NULL")
if (toupper(ntop_arg) == "NULL" || ntop_arg == "") {
  ntop <- NULL
} else {
  ntop <- as.integer(ntop_arg)
}

set.seed(seed)

dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)

out_matrix_fp <- file.path(out_dir, "SPOTlight_self_benchmark.csv")
out_raw_fp <- file.path(out_dir, "SPOTlight_raw_prediction.csv")
out_marker_fp <- file.path(out_dir, "SPOTlight_cluster_markers.csv")
out_ct_info_fp <- file.path(out_dir, "SPOTlight_reference_cell_type_counts.csv")
out_info_fp <- file.path(out_dir, "SPOTlight_run_info.txt")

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

coerce_raw_counts <- function(df, name, atol = 1e-6) {
  mat <- as.matrix(df)
  storage.mode(mat) <- "numeric"

  if (any(is.na(mat))) {
    stop(paste0(name, " contains NA after numeric conversion."))
  }

  if (any(mat < 0)) {
    stop(paste0(name, " contains negative values. SPOTlight requires non-negative counts."))
  }

  if (!all(abs(mat - round(mat)) < atol)) {
    message("[WARN] ", name, " contains non-integer values.")
    message("       SPOTlight usually expects raw counts.")
    message("       I will keep current values, but if these are log-normalised data, results may be unreliable.")
    return(as.data.frame(mat, check.names = FALSE))
  }

  mat <- round(mat)
  return(as.data.frame(mat, check.names = FALSE))
}

safe_row_normalize <- function(df) {
  mat <- as.matrix(df)
  storage.mode(mat) <- "numeric"

  mat[is.na(mat)] <- 0
  mat[mat < 0] <- 0

  rs <- rowSums(mat)
  rs[rs == 0] <- NA

  mat <- sweep(mat, 1, rs, "/")
  mat[is.na(mat)] <- 0

  as.data.frame(mat, check.names = FALSE)
}

normalize_celltype_names <- function(x) {
  x <- trimws(x)
  x <- gsub("_", ".", x)

  has_layer <- grepl("L[0-9]+", x)
  x[has_layer] <- sub(".*?(L[0-9]+).*", "\\1", x[has_layer])

  x
}

get_assay_counts <- function(seu, assay = "RNA") {
  # 兼容 Seurat v4 / v5
  out <- tryCatch(
    {
      Seurat::GetAssayData(seu, assay = assay, slot = "counts")
    },
    error = function(e1) {
      Seurat::GetAssayData(seu, assay = assay, layer = "counts")
    }
  )

  return(out)
}

# ============================================================
# 2. 读取输入文件
# ============================================================
sp_path <- file.path(base_dir, "pseudo_spot_expression.csv")
sc_path <- file.path(base_dir, "sc_reference_counts.csv")
label_path <- file.path(base_dir, "sc_reference_labels.csv")
loc_path <- file.path(base_dir, "pseudo_spot_locations.csv")

message("============================================================")
message("[1/7] Loading input files")
message("============================================================")
message("base_dir = ", base_dir)

st_df <- read.csv(sp_path, header = TRUE, row.names = 1, check.names = FALSE)
sc_df <- read.csv(sc_path, header = TRUE, row.names = 1, check.names = FALSE)
label_df <- read.csv(label_path, header = TRUE, row.names = 1, check.names = FALSE)

rownames(st_df) <- as.character(rownames(st_df))
colnames(st_df) <- as.character(colnames(st_df))
rownames(sc_df) <- as.character(rownames(sc_df))
colnames(sc_df) <- as.character(colnames(sc_df))
rownames(label_df) <- as.character(rownames(label_df))

st_df <- coerce_raw_counts(st_df, "pseudo_spot_expression")
sc_df <- coerce_raw_counts(sc_df, "sc_reference_counts")

label_col <- detect_label_column(label_df)

# ============================================================
# 3. 对齐 cell / gene / spot
# ============================================================
message("")
message("============================================================")
message("[2/7] Aligning cells, spots, and genes")
message("============================================================")

common_cells <- intersect(rownames(sc_df), rownames(label_df))
if (length(common_cells) == 0) {
  stop("No overlapping cell ids between sc_reference_counts.csv and sc_reference_labels.csv")
}

sc_df <- sc_df[common_cells, , drop = FALSE]
label_df <- label_df[common_cells, , drop = FALSE]

common_genes <- intersect(colnames(sc_df), colnames(st_df))
if (length(common_genes) == 0) {
  stop("No overlapping genes between sc_reference_counts.csv and pseudo_spot_expression.csv")
}

sc_df <- sc_df[, common_genes, drop = FALSE]
st_df <- st_df[, common_genes, drop = FALSE]

original_cell_types <- sort(unique(as.character(label_df[[label_col]])))

message("Before filtering:")
message("sc_df shape: cell x gene = ", nrow(sc_df), " x ", ncol(sc_df))
message("st_df shape: spot x gene = ", nrow(st_df), " x ", ncol(st_df))
message("n_cell_types = ", length(original_cell_types))

# ============================================================
# 4. 过滤细胞数少于 cl_n 的 cell type
# SPOTlight 原脚本 cl_n = 3，表示每个 cell type 至少需要抽 3 个细胞
# ============================================================
message("")
message("============================================================")
message("[3/7] Filtering rare cell types")
message("============================================================")

ct_count <- table(as.character(label_df[[label_col]]))
keep_cell_types <- names(ct_count)[ct_count >= cl_n]
drop_cell_types <- names(ct_count)[ct_count < cl_n]

message("Cell type counts before filtering:")
print(ct_count)

if (length(drop_cell_types) > 0) {
  message("")
  message("Dropping cell types with fewer than cl_n = ", cl_n, " cells:")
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

gene_mask <- (colSums(sc_df) > 0) & (colSums(st_df) > 0)
sc_df <- sc_df[, gene_mask, drop = FALSE]
st_df <- st_df[, gene_mask, drop = FALSE]

message("")
message("After filtering:")
message("sc_df shape: cell x gene = ", nrow(sc_df), " x ", ncol(sc_df))
message("st_df shape: spot x gene = ", nrow(st_df), " x ", ncol(st_df))
message("n_cell_types used by SPOTlight = ", length(unique(label_df[[label_col]])))
message("n_cell_types in final output = ", length(original_cell_types))

# ============================================================
# 5. 构建 Seurat 对象
# Seurat counts 格式：gene x cell / gene x spot
# ============================================================
message("")
message("============================================================")
message("[4/7] Building Seurat objects")
message("============================================================")

sc_counts <- Matrix(t(as.matrix(sc_df)), sparse = TRUE)
st_counts <- Matrix(t(as.matrix(st_df)), sparse = TRUE)

pbmc <- CreateSeuratObject(counts = sc_counts, project = "sc_reference")

cell_labels <- as.character(label_df[[label_col]])
names(cell_labels) <- rownames(label_df)

pbmc$subclass <- cell_labels[colnames(pbmc)]
Seurat::Idents(object = pbmc) <- pbmc$subclass

message("Running SCTransform for single-cell reference ...")
pbmc <- Seurat::SCTransform(pbmc, verbose = FALSE, return.only.var.genes = FALSE)

st_data <- CreateSeuratObject(counts = st_counts, project = "pseudo_spot")

message("Running SCTransform for pseudo-spots ...")
st_data <- Seurat::SCTransform(st_data, verbose = FALSE, return.only.var.genes = FALSE)

# ============================================================
# 6. marker genes
# ============================================================
message("")
message("============================================================")
message("[5/7] Finding marker genes")
message("============================================================")

cluster_markers_all <- Seurat::FindAllMarkers(
  object = pbmc,
  assay = "SCT",
  slot = "data",
  verbose = TRUE,
  only.pos = TRUE
)

write.csv(
  cluster_markers_all,
  out_marker_fp,
  row.names = FALSE,
  quote = FALSE
)

message("Number of marker rows: ", nrow(cluster_markers_all))

if (nrow(cluster_markers_all) == 0) {
  stop("FindAllMarkers returned zero marker genes. SPOTlight cannot continue.")
}

# ============================================================
# 7. 运行 SPOTlight
# ============================================================
message("")
message("============================================================")
message("[6/7] Running SPOTlight")
message("============================================================")
message("cl_n = ", cl_n)
message("hvg = ", hvg)
message("ntop = ", ifelse(is.null(ntop), "NULL", ntop))
message("transf = ", transf)
message("method = ", nmf_method)
message("min_cont = ", min_cont)

counts_spatial <- get_assay_counts(st_data, assay = "RNA")

start_time <- Sys.time()

spotlight_ls <- spotlight_deconvolution(
  se_sc = pbmc,
  counts_spatial = counts_spatial,
  clust_vr = "subclass",
  cluster_markers = cluster_markers_all,
  cl_n = cl_n,
  hvg = hvg,
  ntop = ntop,
  transf = transf,
  method = nmf_method,
  min_cont = min_cont
)

end_time <- Sys.time()
elapsed <- end_time - start_time

message("")
message("SPOTlight finished.")
message("Elapsed time: ", elapsed)

# ============================================================
# 8. 导出结果
# ============================================================
message("")
message("============================================================")
message("[7/7] Exporting results")
message("============================================================")

spotlight_pred <- as.matrix(spotlight_ls[[2]])

# 如果没有 spot 名，但行数对得上，就用输入 spot 名补上
if (is.null(rownames(spotlight_pred)) || any(rownames(spotlight_pred) == "")) {
  if (nrow(spotlight_pred) == nrow(st_df)) {
    rownames(spotlight_pred) <- rownames(st_df)
  }
}

spotlight_raw_df <- as.data.frame(spotlight_pred, check.names = FALSE)
colnames(spotlight_raw_df) <- normalize_celltype_names(colnames(spotlight_raw_df))

write.csv(
  spotlight_raw_df,
  out_raw_fp,
  quote = FALSE
)

# 只保留 ground truth 中存在的 cell type，额外列忽略，缺失列补 0
common_pred_ct <- intersect(colnames(spotlight_raw_df), original_cell_types)
stopifnot(length(common_pred_ct)==length(original_cell_types), !anyDuplicated(colnames(spotlight_raw_df)))

spotlight_df <- matrix(
  0,
  nrow = nrow(spotlight_raw_df),
  ncol = length(original_cell_types),
  dimnames = list(rownames(spotlight_raw_df), original_cell_types)
)

if (length(common_pred_ct) > 0) {
  spotlight_df[, common_pred_ct] <- as.matrix(
    spotlight_raw_df[, common_pred_ct, drop = FALSE]
  )
} else {
  stop("No overlapping cell types between SPOTlight prediction and original cell types.")
}

spotlight_df <- as.data.frame(spotlight_df, check.names = FALSE)

# 尽量按输入 pseudo spot 顺序排列
if (all(rownames(st_df) %in% rownames(spotlight_df))) {
  spotlight_df <- spotlight_df[rownames(st_df), , drop = FALSE]
} else if (nrow(spotlight_df) == nrow(st_df)) {
  rownames(spotlight_df) <- rownames(st_df)
}

spotlight_df <- safe_row_normalize(spotlight_df)

write.csv(
  spotlight_df,
  out_matrix_fp,
  quote = FALSE
)

run_info <- c(
  paste0("base_dir: ", base_dir),
  paste0("out_dir: ", out_dir),
  paste0("sp_path: ", sp_path),
  paste0("sc_path: ", sc_path),
  paste0("label_path: ", label_path),
  paste0("sc_df cell x gene after filtering: ", nrow(sc_df), " x ", ncol(sc_df)),
  paste0("st_df spot x gene after filtering: ", nrow(st_df), " x ", ncol(st_df)),
  paste0("n_cell_types original: ", length(original_cell_types)),
  paste0("n_cell_types used by SPOTlight: ", length(unique(label_df[[label_col]]))),
  paste0("dropped_cell_types: ", paste(drop_cell_types, collapse = ", ")),
  paste0("seed: ", seed),
  paste0("cl_n: ", cl_n),
  paste0("hvg: ", hvg),
  paste0("ntop: ", ifelse(is.null(ntop), "NULL", ntop)),
  paste0("transf: ", transf),
  paste0("method: ", nmf_method),
  paste0("min_cont: ", min_cont),
  paste0("start_time: ", start_time),
  paste0("end_time: ", end_time),
  paste0("elapsed: ", elapsed),
  paste0("main_output: ", out_matrix_fp),
  paste0("raw_output: ", out_raw_fp),
  paste0("marker_output: ", out_marker_fp),
  paste0("cell_type_count_output: ", out_ct_info_fp)
)

writeLines(run_info, out_info_fp)

message("")
message("Done.")
message("Main output: ", out_matrix_fp)
message("Raw prediction: ", out_raw_fp)
message("Marker genes: ", out_marker_fp)
message("Cell type count info: ", out_ct_info_fp)
message("Run info: ", out_info_fp)