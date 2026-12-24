library(precrec)
library(philentropy)

base <- "candidate_experiments/liver_v1"
methods <- c("NNLS", "A5_A", "RCTD", "SpatialDWLS")
ec <- c("PortalVeinEndothelialcells",
        "CentralVeinEndothelialcells")

clean <- function(x) gsub("[/ .&-]", "", x)

ref <- read.csv(file.path(base, "reference_composition.csv"),
                row.names=1, check.names=FALSE)
colnames(ref) <- clean(colnames(ref))
stopifnot(!anyDuplicated(colnames(ref)))
ref <- as.matrix(ref)

results <- list()

for (i in 1:4) {
    id <- paste0("JB0", i)
    annot <- read.csv(file.path(base, paste0(id, "_annotation.csv")))
    keep <- which(grepl("Portal|Central", annot$zonationGroup))

    truth <- c(
        as.integer(grepl("Portal", annot$zonationGroup[keep])),
        as.integer(grepl("Central", annot$zonationGroup[keep]))
    )

    for (method in methods) {
        p <- read.delim(
            file.path(base, "results", paste0(id, "_", method, ".tsv")),
            check.names=FALSE
        )

        colnames(p) <- clean(colnames(p))
        stopifnot(
            nrow(p)==nrow(annot),
            !anyDuplicated(colnames(p)),
            setequal(colnames(p), colnames(ref))
        )

        p <- as.matrix(p[, colnames(ref), drop=FALSE])

        stopifnot(
            all(is.finite(p)),
            all(p >= 0),
            all(abs(rowSums(p)-1) < 1e-4 | rowSums(p)==0)
        )

        scores <- as.vector(p[keep, ec, drop=FALSE])

        curve <- evalmod(mmdata(
            scores=scores,
            labels=truth,
            modnames=method,
            dsids=i
        ))

        aupr <- subset(auc(curve), curvetypes=="PRC")$aucs

        avg <- colMeans(p)
        avg <- avg/sum(avg)

        jsd <- mean(apply(ref, 1, function(r) {
            as.numeric(suppressMessages(JSD(rbind(r, avg))))
        }))

                ord <- order(colnames(ref), method="shell")

        emd <- mean(apply(ref, 1, function(r) {
            emdist::emd2d(
                matrix(r[ord], nrow=1),
                matrix(avg[ord], nrow=1)
            )
        }))

        results[[length(results)+1]] <- data.frame(
            Slice=id,
            Method=method,
            Spots=nrow(p),
            Zero_spots=sum(rowSums(p)==0),
            EC_spots=length(keep),
            AUPRC=aupr,
            JSD=jsd,
            EMD=emd
        )
    }
}

res <- do.call(rbind, results)
write.csv(res, file.path(base, "liver_metrics.csv"),
          row.names=FALSE)

print(res, row.names=FALSE)
cat("\n=== Mean metrics across slides ===\n")
print(aggregate(cbind(AUPRC, JSD, EMD) ~ Method,
                data=res, FUN=mean))


