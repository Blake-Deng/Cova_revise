# Code-completion release — 25 September 2026

This release adds experiment sources, records and execution instructions to `Cova_GitHub_20260922_dimensionality`. The delivered figures, numeric tables, complete evidence workbook and D01–D22 numbering remain unchanged. It does not revise the manuscript or response wording and does not publish a remote GitHub update.

## Added

- Executed PBMC scVI/Scanorama workers, original-baseline exports, and their runtime records.
- Matched 2,000-gene/50D pancreas input preparation, controlled removal, R/Python method workers, resumable queue, and isolated/per-type F1, ASW and cross-type-neighbor evaluation.
- All three L2 execution batches: 24 + 16 + 48 embeddings, covering two datasets × four L2 settings × 11 weights. The CSV exporter restores cell identities from concatenated batch input order.
- The final original LISI/ASW evaluation stage, all 126 saved score records, and the source for recomputing factorial effects and response tables.
- Method-flow, weight-guidance and reference/RAG scope audits, original reproduction adapters, UMAP-generation sources, and existing figure reconstruction sources.
- Comment-to-code-to-evidence index; input SHA-256 manifests; recorded environment requirements; an isolated-workspace staging command and bounded-worker launcher.

## Validation performed for this release

- Rebuilt 12 numeric tables from saved metric/population evaluations and compared 4,117 numeric cells with the distributed tables. All matched within 1e-12. This reconstructs tables from records; it is not a new full-method benchmark.
- Verified all 126 final-scoring input paths and computed their hashes against the existing server inputs.
- Staged source code in a fresh directory and validated all six external frozen input hashes. Checked the full launcher command sequence without launching a full experiment queue.
- Executed full-data/controlled-data smoke input preparation: 2,405 / 1,913 cells, each with 2,000 genes.
- Actually refit Cova and Scanorama, and scVI for two smoke epochs, on the controlled smoke input; each produced finite 1,913 × 50 coordinates.
- Evaluated the smoke Cova coordinates with both the archived population evaluator and the original four R metrics; all 14 per-type results and isolated-aggregate consistency checks passed.
- Recomputed the actual 10,434-cell PBMC CCA scores through the new final-scoring entry point. All four numeric fields matched the delivered PBMC table at the recorded precision.
- Refit both-L2, weight-0.5 30D Cova for both full datasets using the archived extension script. Maximum coordinate differences from the existing CSVs were approximately 1.37e-14 (PBMC) and 5.55e-16 (pancreas), below the archived 1e-7 smoke tolerance.
- Compiled the included scIB graph-LISI C++ compatibility source locally. No shared installed binary was replaced.
- Parsed packaged Python/R sources, checked shell syntax and verified source-copy hashes, unchanged evidence files and ZIP integrity. Detailed results are in `validation/experiment_package/`.

The full set of integration models and all 126 metric jobs were **not** rerun for this packaging task. Historical completion records and current packaging smoke checks are kept separate. Package installation from scratch on a different machine was not tested. Large frozen inputs remain external and are explicitly listed; no data-access URL is invented when the exact archived preparation has no preserved download link.
