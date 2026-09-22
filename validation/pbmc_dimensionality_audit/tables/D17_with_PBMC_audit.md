# Repository Table D17: Benchmark protocol inventory (23 method/scenario entries).

PBMC evaluates the revision comparison at 30 dimensions; the four reused baseline embeddings contain 50 stored dimensions and are evaluated using their first 30. Complete and controlled pancreas are separately refitted, using 50 dimensions. PCA is the unintegrated control; other rows are integration methods.

| Dataset / scenario | Method | Cells | Batches | Genes | Dimensions | Weight |
| --- | --- | --- | --- | --- | --- | --- |
| PBMC / original | Cova | 10434 | 9 | 2000 | 30 | 0.5 |
| PBMC / original | CCA | 10434 | 9 | 2000 | 30 | — |
| PBMC / original | RPCA | 10434 | 9 | 2000 | 30 | — |
| PBMC / original | Harmony | 10434 | 9 | 2000 | 30 | — |
| PBMC / original | fastMNN | 10434 | 9 | 2000 | 30 | — |
| PBMC / original | scVI | 10434 | 9 | 2000 | 30 | — |
| PBMC / original | Scanorama | 10434 | 9 | 2000 | 30 | — |
| pancreas / full | Cova | 16382 | 9 | 2000 | 50 | 0.1 |
| pancreas / full | CCA | 16382 | 9 | 2000 | 50 | — |
| pancreas / full | RPCA | 16382 | 9 | 2000 | 50 | — |
| pancreas / full | Harmony | 16382 | 9 | 2000 | 50 | — |
| pancreas / full | fastMNN | 16382 | 9 | 2000 | 50 | — |
| pancreas / full | scVI | 16382 | 9 | 2000 | 50 | — |
| pancreas / full | Scanorama | 16382 | 9 | 2000 | 50 | — |
| pancreas / full | PCA | 16382 | 9 | 2000 | 50 | — |
| pancreas / controlled | Cova | 13755 | 9 | 2000 | 50 | 0.1 |
| pancreas / controlled | CCA | 13755 | 9 | 2000 | 50 | — |
| pancreas / controlled | RPCA | 13755 | 9 | 2000 | 50 | — |
| pancreas / controlled | Harmony | 13755 | 9 | 2000 | 50 | — |
| pancreas / controlled | fastMNN | 13755 | 9 | 2000 | 50 | — |
| pancreas / controlled | scVI | 13755 | 9 | 2000 | 50 | — |
| pancreas / controlled | Scanorama | 13755 | 9 | 2000 | 50 | — |
| pancreas / controlled | PCA | 13755 | 9 | 2000 | 50 | — |

Fitting and preprocessing details

Input gene set

PBMC/original/Cova, PBMC/original/CCA, PBMC/original/RPCA, PBMC/original/Harmony, PBMC/original/fastMNN, PBMC/original/scVI, PBMC/original/Scanorama: original Seurat 2000 HVGs

pancreas/full/Cova, pancreas/full/CCA, pancreas/full/RPCA, pancreas/full/Harmony, pancreas/full/fastMNN, pancreas/full/scVI, pancreas/full/Scanorama, pancreas/full/PCA, pancreas/controlled/Cova, pancreas/controlled/CCA, pancreas/controlled/RPCA, pancreas/controlled/Harmony, pancreas/controlled/fastMNN, pancreas/controlled/scVI, pancreas/controlled/Scanorama, pancreas/controlled/PCA: fixed original 2000 HVGs

Genes sha256

PBMC/original/Cova, PBMC/original/CCA, PBMC/original/RPCA, PBMC/original/Harmony, PBMC/original/fastMNN, PBMC/original/scVI, PBMC/original/Scanorama: Not recorded

pancreas/full/Cova, pancreas/full/CCA, pancreas/full/RPCA, pancreas/full/Harmony, pancreas/full/fastMNN, pancreas/full/scVI, pancreas/full/Scanorama, pancreas/full/PCA, pancreas/controlled/Cova, pancreas/controlled/CCA, pancreas/controlled/RPCA, pancreas/controlled/Harmony, pancreas/controlled/fastMNN, pancreas/controlled/scVI, pancreas/controlled/Scanorama, pancreas/controlled/PCA: cc94c5b433a0d3a57be9032d6ef187153ccdfe97bedc7ff9350720d14f6d5d7f

Seed

PBMC/original/Cova, PBMC/original/CCA, PBMC/original/RPCA, PBMC/original/Harmony, PBMC/original/fastMNN, PBMC/original/scVI, PBMC/original/Scanorama: 123 for new scVI/Scanorama runs; inherited for reused embeddings

pancreas/full/Cova, pancreas/full/CCA, pancreas/full/Harmony, pancreas/full/fastMNN, pancreas/full/scVI, pancreas/full/Scanorama, pancreas/full/PCA, pancreas/controlled/Cova, pancreas/controlled/CCA, pancreas/controlled/Harmony, pancreas/controlled/fastMNN, pancreas/controlled/scVI, pancreas/controlled/Scanorama, pancreas/controlled/PCA: 123

pancreas/full/RPCA, pancreas/controlled/RPCA: 123 outer seed; 42 in the installed RPCA wrapper local PCA

Batch key

PBMC/original/Cova, PBMC/original/CCA, PBMC/original/RPCA, PBMC/original/Harmony, PBMC/original/fastMNN, PBMC/original/scVI, PBMC/original/Scanorama: Method

pancreas/full/Cova, pancreas/full/CCA, pancreas/full/RPCA, pancreas/full/Harmony, pancreas/full/fastMNN, pancreas/full/scVI, pancreas/full/Scanorama, pancreas/full/PCA, pancreas/controlled/Cova, pancreas/controlled/CCA, pancreas/controlled/RPCA, pancreas/controlled/Harmony, pancreas/controlled/fastMNN, pancreas/controlled/scVI, pancreas/controlled/Scanorama, pancreas/controlled/PCA: tech

Fit policy

PBMC/original/Cova, PBMC/original/CCA, PBMC/original/RPCA, PBMC/original/Harmony, PBMC/original/fastMNN, PBMC/original/scVI, PBMC/original/Scanorama: Existing PBMC experiment; the four baseline embeddings from the September 5 reproduction were reused, evaluating their first 30 of 50 stored dimensions. See the PBMC provenance addendum below.

pancreas/full/Cova, pancreas/full/CCA, pancreas/full/RPCA, pancreas/full/Harmony, pancreas/full/fastMNN, pancreas/full/scVI, pancreas/full/Scanorama, pancreas/full/PCA, pancreas/controlled/Cova, pancreas/controlled/CCA, pancreas/controlled/RPCA, pancreas/controlled/Harmony, pancreas/controlled/fastMNN, pancreas/controlled/scVI, pancreas/controlled/Scanorama, pancreas/controlled/PCA: Refit from this scenario input; cell-type labels excluded from fitting

Preprocessing

PBMC/original/Cova, PBMC/original/CCA, PBMC/original/RPCA, PBMC/original/Harmony, PBMC/original/fastMNN, PBMC/original/scVI, PBMC/original/Scanorama: Method-specific transforms as recorded in the prior PBMC protocol

pancreas/full/Cova, pancreas/controlled/Cova: LogNormalize (scale factor 10000) on the supplied 2000-gene matrix; method-specific scaling and correction; local PCA; pre-L2 and post-L2 enabled; w=0.1

pancreas/full/CCA, pancreas/full/RPCA, pancreas/full/Harmony, pancreas/full/fastMNN, pancreas/controlled/CCA, pancreas/controlled/RPCA, pancreas/controlled/Harmony, pancreas/controlled/fastMNN: LogNormalize (scale factor 10000) on the supplied 2000-gene matrix; method-specific scaling and correction

pancreas/full/scVI, pancreas/controlled/scVI: Supplied counts layer; NB likelihood; 50 latent dimensions; 200 epochs; train_size=1.0; batch_size=256; CPU; no early stopping

pancreas/full/Scanorama, pancreas/controlled/Scanorama: log1p(10000 * supplied_count / selected_gene_library_size); Scanorama integrate_scanpy; dimred=50

pancreas/full/PCA, pancreas/controlled/PCA: LogNormalize (scale factor 10000) on the supplied 2000-gene matrix; method-specific scaling and correction; pooled PCA; no batch integration

Caveat

PBMC/original/Cova, PBMC/original/CCA, PBMC/original/RPCA, PBMC/original/Harmony, PBMC/original/fastMNN, PBMC/original/scVI, PBMC/original/Scanorama: Existing PBMC embeddings rescored using the original manuscript implementation; do not interpret as a newly refit 50-dimensional benchmark.

pancreas/full/Cova, pancreas/full/CCA, pancreas/full/RPCA, pancreas/full/Harmony, pancreas/full/fastMNN, pancreas/full/scVI, pancreas/full/Scanorama, pancreas/full/PCA: Supplied H5AD counts retained without rounding; fractional values occur in four tech batches. This is not a verified raw-integer-count scVI benchmark. PCA can omit zero-variance loading features internally; supplied features are fixed.

pancreas/controlled/Cova, pancreas/controlled/CCA, pancreas/controlled/RPCA, pancreas/controlled/Harmony, pancreas/controlled/fastMNN, pancreas/controlled/scVI, pancreas/controlled/Scanorama, pancreas/controlled/PCA: Supplied H5AD counts retained without rounding; fractional values occur in four tech batches. This is not a verified raw-integer-count scVI benchmark. PCA can omit zero-variance loading features internally; supplied features are fixed. One constructed population-removal stress test; not naturally exclusive populations or a multi-seed study.

Evaluation protocol

PBMC/original/Cova, PBMC/original/CCA, PBMC/original/RPCA, PBMC/original/Harmony, PBMC/original/fastMNN, PBMC/original/scVI, PBMC/original/Scanorama, pancreas/full/Cova, pancreas/full/CCA, pancreas/full/RPCA, pancreas/full/Harmony, pancreas/full/fastMNN, pancreas/full/scVI, pancreas/full/Scanorama, pancreas/full/PCA, pancreas/controlled/Cova, pancreas/controlled/CCA, pancreas/controlled/RPCA, pancreas/controlled/Harmony, pancreas/controlled/fastMNN, pancreas/controlled/scVI, pancreas/controlled/Scanorama, pancreas/controlled/PCA: Original manuscript: lisi 1.0 mean; SeuratIntegrate ScoreASW/Rfast Euclidean


## PBMC evaluation provenance: controlled audit dated 22 September 2026

The four saved baseline embeddings have 50 columns. The original step03 evaluator used their full width; the revision export used `emb[, 1:30]`. A controlled audit retained the same fitted coordinates, 10,434 cell IDs, cell order, batch labels (`Method`), cell-type labels (`CellType`), original evaluation function and environment, changing only the evaluated dimensions. The results explain the baseline score differences at the precision reported in the first manuscript and current Response Table R1.

| Method | First manuscript display | Same embedding, 50 dimensions | Same embedding, first 30 dimensions | Current R1 display |
| --- | --- | --- | --- | --- |
| CCA | 3.294 | 3.294194648 | 3.400165013 | 3.400 |
| RPCA | 3.330 | 3.330537208 | 3.341614227 | 3.342 |
| Harmony | 2.716 | 2.716014605 | 2.774970355 | 2.775 |
| fastMNN | 2.169 | 2.169690199 | 2.317273142 | 2.317 |

These are evaluated dimensions, not a claim that every method was originally fitted in 30 dimensions. The source object is `Cova-main/reproduction/rds/step02_allmethod_obj.rds`, generated during the September 5 reproduction. Its reductions are `integrated.cca`, `integrated.rpca`, `harmony` and `integrated.mnn`. Revision CSVs are under `Cova-main/reviewer_work/reviewer_1a_state_of_art/pbmc/input/`. The maximum export discrepancy is below 5 × 10⁻¹⁴; all cell IDs and both label columns match.

All 16 baseline metric values were checked. Full-50 rescoring agrees with the saved September 5 scores to within 4.44e-15; exported-30 rescoring agrees with the current full-precision checkpoints to within 0. The full-50 results reproduce the original figure's displayed values under its truncation convention; this is not a claim of bitwise agreement with the author's historical run. The author's pre-submission metric RDS files were not present in the supplied submission archive, and `/home/zhangfeng/projects/coval` was inaccessible to this account.

LISI uses `lisi::compute_lisi` (perplexity 30, nn_eps 0, Euclidean nearest-neighbor distances), followed by the arithmetic mean over cells. ASW uses `SeuratIntegrate::ScoreASW` with `Rfast` Euclidean distances and `(mean silhouette + 1)/2`. The recorded evaluation versions agree across September 5, September 20 and this audit: R 4.2.0, Seurat 5.2.1, lisi 1.0, SeuratIntegrate 0.4.1 and Rfast 2.1.5.2. Full versions, source paths, file hashes and all four metrics are supplied in the adjacent CSVs and validation records.

### Scope of the Cova replay statement

The packaged replay was compared against `original_metrics_20260920/results/PBMC_pre1_post1_w05.json`, a revision checkpoint for Cova at Weight = 0.5 with both L2 steps and 30 dimensions. All four replay scores agree exactly with that checkpoint. It was not compared against the author's first-submission full-precision output, and did not test the four baseline methods. Relative to the September 5 Cova reproduction, the largest difference across the four revision scores is 6.83410398e-07, so even these two Cova records should not be described as identical. The Cova revision CSV uses batch-stacked cell order; its cell set and labels agree after alignment by cell ID. Detailed comparator values are in `Cova_replay_comparator.csv`.

No embeddings were refitted and no manuscript, response or figure values were overwritten in this audit.
