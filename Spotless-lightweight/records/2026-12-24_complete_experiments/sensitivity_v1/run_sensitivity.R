#!/usr/bin/env Rscript
Sys.setenv(RETICULATE_MINICONDA_ENABLED = "FALSE")
library(Seurat)
library(nnls)
library(magrittr)

# Accept command line arguments
par <- R.utils::commandArgs(trailingOnly=TRUE, asValues=TRUE)
print(par)

## START ##
# READING IN INPUT
cat("Reading input scRNA-seq reference from", par$sc_input, "\n")
seurat_obj_scRNA <- readRDS(par$sc_input)
DefaultAssay(seurat_obj_scRNA) <- "RNA"
ncelltypes <- length(unique(seurat_obj_scRNA[[par$annot, drop=TRUE]]))
cat("Found ", ncelltypes, "cell types in the reference.\n")

cat("Reading input spatial data from", par$sp_input, "\n")
spatial_data <- readRDS(par$sp_input)

cat("Getting count matrix of spatial data...\n")
if (class(spatial_data) != "Seurat"){
  spatial_data <- spatial_data$counts
} else {
  DefaultAssay(spatial_data) <- names(spatial_data@assays)[grep("RNA|Spatial",names(spatial_data@assays))[1]]
  spatial_data <- GetAssayData(spatial_data, slot="counts")
}

# RUNNING THE METHOD #
cat("Calculating basis matrix based on mean average expression per cell type...\n")
basis_matrix <- lapply(SplitObject(seurat_obj_scRNA, split.by=par$annot),
    function(seurat_obj_scRNA_ct) {
        GetAssayData(seurat_obj_scRNA_ct) %>% rowMeans
}) %>% do.call(cbind, .)

cat("Only selecting overlapping genes...\n")
intersect_genes <- intersect(rownames(basis_matrix), rownames(spatial_data))
basis_matrix <- basis_matrix[intersect_genes,]
spatial_data <- spatial_data[intersect_genes,]

cat("Running sensitivity analysis...\n")

iterations <- c(0, 1, 2, 3, 5, 7, 10)
thresholds <- c(0, 0.01, 0.02, 0.03, 0.05)
n_types <- ncol(basis_matrix)

raw_results <- apply(spatial_data, 2, function(each_spot) {
    x <- nnls(basis_matrix, each_spot)$x

    saved <- matrix(NA_real_,
                    nrow=n_types,
                    ncol=length(iterations))

    saved[,1] <- x / sum(x)

    for (k in seq_len(max(iterations))) {
        mu <- as.vector(basis_matrix %*% x)
        sw <- 1 / sqrt(pmax(mu, 1))
        x <- nnls(basis_matrix * sw, each_spot * sw)$x

        if (k %in% iterations) {
            saved[,match(k, iterations)] <- x / sum(x)
        }
    }

    as.vector(saved)
})

dir.create(par$output, recursive=TRUE, showWarnings=FALSE)

write_result <- function(T, tau) {
    idx <- match(T, iterations)
    rows <- ((idx-1)*n_types+1):(idx*n_types)

    p <- t(raw_results[rows,,drop=FALSE])

    colnames(p) <- stringr::str_replace_all(
        colnames(basis_matrix), "[/ .&-]", ""
    )

    p <- p[,sort(colnames(p), method="shell"),drop=FALSE]

    stopifnot(all(is.finite(p)), all(p >= 0))

    p[p < tau] <- 0

    stopifnot(all(rowSums(p) > 0))

    p <- p / rowSums(p)

    filename <- sprintf("T%02d_tau%02d.tsv", T, round(tau*100))

    write.table(
        p,
        file=file.path(par$output, filename),
        sep="\t",
        quote=FALSE,
        row.names=FALSE
    )

    cat("Saved:", filename, "\n")
}

for (T in iterations) {
    write_result(T, 0.02)
}

for (tau in thresholds[thresholds != 0.02]) {
    write_result(5, tau)
}

cat("Sensitivity analysis completed.\n")
