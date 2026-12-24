library(Matrix)

x <- readRDS(
    "standards/silver_standard_5-4/kidney_artificial_diverse_overlap_rep2.rds"
)

stopifnot(
    ncol(x$counts) == 660,
    !anyDuplicated(colnames(x$counts)),
    identical(colnames(x$counts), as.character(x$spot_composition$name)),
    identical(colnames(x$counts), as.character(x$relative_spot_composition$name))
)

set.seed(42)
perm <- sample.int(ncol(x$counts))

outdir <- "candidate_experiments/scale_v1"

for (n in c(165, 330)) {
    idx <- sort(perm[seq_len(n)])

    y <- x
    y$counts <- x$counts[,idx,drop=FALSE]
    y$spot_composition <- x$spot_composition[idx,,drop=FALSE]
    y$relative_spot_composition <- x$relative_spot_composition[idx,,drop=FALSE]

    stopifnot(
        ncol(y$counts) == n,
        nrow(y$counts) == nrow(x$counts),
        identical(colnames(y$counts), as.character(y$spot_composition$name)),
        identical(colnames(y$counts), as.character(y$relative_spot_composition$name))
    )

    saveRDS(y, file.path(outdir, sprintf("kidney_n%d.rds", n)))

    writeLines(
        colnames(y$counts),
        file.path(outdir, sprintf("spot_ids_n%d.txt", n))
    )

    cat("Saved:", n, "spots,", nrow(y$counts), "genes\n")
    print(table(y$spot_composition$region))
}

stopifnot(all(perm[1:165] %in% perm[1:330]))

cat("Nested subset validation PASSED\n")
