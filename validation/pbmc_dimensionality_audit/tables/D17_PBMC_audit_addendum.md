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
