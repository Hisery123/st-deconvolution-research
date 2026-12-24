# PR-NNLS experimental checkpoint — 2026-12-24

Status: conversation-derived research checkpoint, not a substitute for raw local artifacts. Raw files must be synchronized and verified before manuscript claims.

## Frozen method
A5_A / PR-NNLS: initial NNLS, five iterations with residual weight 1/max(Bx,1), normalize, remove proportions strictly below 0.02 and renormalize. Do not tune on held-out results.

## Evidence
- Seven rep2 simulated scenarios, six methods, 42 completed comparisons. PR-NNLS median JSD 0.054959 and RMSE 0.063084; paired median reductions versus NNLS 57.85% and 41.58%. F1 median 0.787, below SpatialDWLS 0.890.
- Gold imaging-derived cortex-SVZ and olfactory bulb: 14 FOVs, four methods, 56 comparisons. PR-NNLS versus NNLS improves JSD in 10/14, RMSE 12/14, precision 13/14, F1 9/14. FOVs are not independent donors; reference overlap and output ordering require audit.
- Four-arm ablation across seven rep2 scenarios: median JSD NNLS 0.150737, threshold-only 0.145386, reweight-only 0.061579, full 0.054959. Median F1 0.600, 0.682, 0.631, 0.787 respectively. Threshold reduces recall and AUPRC versus reweight-only in all seven.
- Weight comparison: inverse-square residual weighting without threshold slightly outperforms Poisson-type weighting on several metrics (median JSD 0.060393 vs 0.061579). Not a comparison against full DWLS. Frozen method retained.
- Sensitivity: two development rep1 scenarios (S1-1 and S5-1), 22 evaluated configurations. Most improvement after first iteration; later plateau or oscillation. Higher thresholds improve precision but reduce recall/AUPRC. Five iterations and 2% are fixed choices, not demonstrated optima.
- Real liver Visium: four slices, four methods, 16 predictions. Mean AUPRC NNLS 0.500, PR-NNLS 0.500, RCTD 0.910769, SpatialDWLS 0.613048. Mean JSD 0.558546, 0.527795, 0.034707, 0.126623 respectively. Both NNLS variants predict zero portal and central vein endothelial proportions throughout. Retain negative result. JSD compares slide averages to samples from the same reference, not independent truth. Baseline AUPRC provisional pending spot-order audit. SpatialDWLS has four zero rows in JB04. Initial SpatialDWLS exit 137; retry succeeded after WSL swap increase from 8 to 32 GB. Do not use mixed-cache/swap liver timings as formal efficiency evidence.

## Scale pilot (single run per size)
Nested subsets 165 and 330 spots, 9612 genes; nested validation passed. Eight new tasks completed. Reported process realtime in seconds:
| Spots | NNLS | PR-NNLS | RCTD | SpatialDWLS |
|---:|---:|---:|---:|---:|
|165|10.2|12.5|72|136|
|330|14|13.1|111|187|

| Spots | Method | JSD | RMSE | F1 |
|---:|---|---:|---:|---:|
|165|NNLS|0.419442|0.132700|0.458|
|165|PR-NNLS|0.180085|0.079033|0.692|
|165|RCTD|0.160372|0.078622|0.700|
|165|SpatialDWLS|0.164322|0.081702|0.744|
|330|NNLS|0.425887|0.135881|0.455|
|330|PR-NNLS|0.185533|0.080996|0.684|
|330|RCTD|0.157008|0.076735|0.691|
|330|SpatialDWLS|0.159636|0.080165|0.745|

Single-run subset timing is descriptive, not a complexity estimate. Full-size and repeated timing tables must be reconciled with local traces.

## Local artifact inventory (pending synchronization)
Source: D:/paper/spotless-benchmark/candidate_experiments.
Directories: efficiency_pilot_v1, A4_simple, heldout_v1, gold_v1, gold_v2, ablation_v1, weight_v1, sensitivity_v1, liver_v1, timing_v1, scale_v1. Preserve R and Nextflow scripts, configs, prediction TSVs, metrics, summary CSVs, traces, subset generation and provenance. Do not blindly publish source datasets, large archives, credentials, Docker layers or work caches. Repository is public; review data licenses before uploading derived outputs.

## Remaining
Reconcile raw metrics and repeated timing, verify prediction row and column alignment, record hashes and image versions, check sensitivity equivalence to frozen implementation, prepare figures and literature novelty audit. Extra unseen simulated scenarios deferred by user decision. No claim of statistical significance, universal superiority, independent donor validation or guaranteed publication. Keep prior manuscript and experiments intact.
