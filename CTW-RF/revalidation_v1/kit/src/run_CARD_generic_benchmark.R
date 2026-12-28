suppressPackageStartupMessages({
  library(CARD)
  library(Matrix)
  library(MuSiC)
})

get_arg <- function(flag, default = NULL) {
  args <- commandArgs(trailingOnly = TRUE)
  idx <- match(flag, args)
  if (!is.na(idx) && idx < length(args)) return(args[idx + 1])
  prefix <- paste0(flag, "=")
  hit <- grep(paste0("^", prefix), args, value = TRUE)
  if (length(hit) > 0) return(sub(prefix, "", hit[1], fixed = TRUE))
  default
}

detect_label_column <- function(df) {
  candidates <- c("label", "cell_type", "celltype", "annotation", "Subset", "cluster")
  for (candidate in candidates) if (candidate %in% colnames(df)) return(candidate)
  if (ncol(df) == 1) return(colnames(df)[1])
  stop("Cannot detect cell-type label column.")
}

normalize_rows <- function(x) {
  x <- as.matrix(x)
  storage.mode(x) <- "numeric"
  x[is.na(x) | x < 0] <- 0
  totals <- rowSums(x)
  totals[totals == 0] <- NA
  x <- sweep(x, 1, totals, "/")
  x[is.na(x)] <- 0
  x
}

base_dir <- get_arg("--base_dir", NULL)
if (is.null(base_dir)) stop("--base_dir is required")
out_dir <- get_arg("--out_dir", file.path(base_dir, "predictions"))
min_count_gene <- as.numeric(get_arg("--minCountGene", "5"))
min_count_spot <- as.numeric(get_arg("--minCountSpot", "5"))
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)

sp_path <- file.path(base_dir, "pseudo_spot_expression.csv")
sc_path <- file.path(base_dir, "sc_reference_counts.csv")
label_path <- file.path(base_dir, "sc_reference_labels.csv")
loc_path <- file.path(base_dir, "pseudo_spot_locations.csv")
for (path in c(sp_path, sc_path, label_path, loc_path)) {
  if (!file.exists(path)) stop(paste("Missing input:", path))
}

message("[1/5] Loading input files")
st_df <- read.csv(sp_path, row.names = 1, check.names = FALSE)
sc_df <- read.csv(sc_path, row.names = 1, check.names = FALSE)
label_df <- read.csv(label_path, row.names = 1, check.names = FALSE,
                     stringsAsFactors = FALSE)
loc_df <- read.csv(loc_path, row.names = 1, check.names = FALSE)
label_col <- detect_label_column(label_df)

common_cells <- intersect(rownames(sc_df), rownames(label_df))
common_genes <- intersect(colnames(sc_df), colnames(st_df))
common_spots <- intersect(rownames(st_df), rownames(loc_df))
if (length(common_cells) == 0) stop("No common reference cells.")
if (length(common_genes) == 0) stop("No common genes.")
if (length(common_spots) == 0) stop("No common spots.")
sc_df <- sc_df[common_cells, common_genes, drop = FALSE]
label_df <- label_df[common_cells, , drop = FALSE]
st_df <- st_df[common_spots, common_genes, drop = FALSE]
loc_df <- loc_df[common_spots, , drop = FALSE]

if (!all(c("x", "y") %in% colnames(loc_df))) stop("Locations require x,y columns.")
spatial_location <- loc_df[, c("x", "y"), drop = FALSE]
spatial_location$x <- as.numeric(spatial_location$x)
spatial_location$y <- as.numeric(spatial_location$y)
if (any(is.na(spatial_location))) stop("Coordinates contain NA.")

sc_matrix <- as.matrix(sc_df)
st_matrix <- as.matrix(st_df)
storage.mode(sc_matrix) <- "numeric"
storage.mode(st_matrix) <- "numeric"
if (any(is.na(sc_matrix)) || any(is.na(st_matrix))) stop("Counts contain NA.")
if (any(sc_matrix < 0) || any(st_matrix < 0)) stop("Counts contain negatives.")
sc_exp <- t(round(sc_matrix))
spatial_count <- t(round(st_matrix))

cell_types <- as.character(label_df[[label_col]])
original_cell_types <- sort(unique(cell_types))
sc_meta <- data.frame(
  cellID = colnames(sc_exp),
  cellType = cell_types,
  sampleInfo = "sample1",
  stringsAsFactors = FALSE
)
rownames(sc_meta) <- sc_meta$cellID
ct_info <- as.data.frame(table(cell_types), stringsAsFactors = FALSE)
colnames(ct_info) <- c("cell_type", "n_cells")
write.csv(ct_info, file.path(out_dir, "CARD_reference_cell_type_counts.csv"),
          row.names = FALSE, quote = FALSE)

message("[2/5] Creating CARD object")
message("reference gene x cell: ", nrow(sc_exp), " x ", ncol(sc_exp))
message("spatial gene x spot: ", nrow(spatial_count), " x ", ncol(spatial_count))
start_time <- Sys.time()
card_obj <- createCARDObject(
  sc_count = sc_exp,
  sc_meta = sc_meta,
  spatial_count = spatial_count,
  spatial_location = spatial_location,
  ct.varname = "cellType",
  ct.select = original_cell_types,
  sample.varname = "sampleInfo",
  minCountGene = min_count_gene,
  minCountSpot = min_count_spot
)

message("[3/5] Running CARD")
card_obj <- CARD_deconvolution(CARD_object = card_obj)
end_time <- Sys.time()

message("[4/5] Normalizing and aligning output")
prediction <- as.data.frame(card_obj@Proportion_CARD, check.names = FALSE)
if (all(common_spots %in% rownames(prediction))) {
  prediction <- prediction[common_spots, , drop = FALSE]
} else if (nrow(prediction) == length(common_spots)) {
  rownames(prediction) <- common_spots
} else {
  stop("CARD output spot IDs cannot be aligned.")
}
for (cell_type in original_cell_types) {
  if (!(cell_type %in% colnames(prediction))) prediction[[cell_type]] <- 0
}
prediction <- prediction[, original_cell_types, drop = FALSE]
prediction <- normalize_rows(prediction)

message("[5/5] Saving results")
output_path <- file.path(out_dir, "CARD_self_benchmark.csv")
write.csv(prediction, output_path, quote = FALSE)
info <- c(
  paste0("base_dir: ", base_dir),
  paste0("sp_path: ", sp_path),
  paste0("n_reference_cells: ", nrow(sc_df)),
  paste0("n_spots: ", nrow(st_df)),
  paste0("n_genes: ", ncol(st_df)),
  paste0("n_cell_types: ", length(original_cell_types)),
  paste0("minCountGene: ", min_count_gene),
  paste0("minCountSpot: ", min_count_spot),
  paste0("start_time: ", start_time),
  paste0("end_time: ", end_time),
  paste0("elapsed: ", end_time - start_time),
  paste0("main_output: ", output_path)
)
writeLines(info, file.path(out_dir, "CARD_run_info.txt"))
message("DONE: ", output_path)
