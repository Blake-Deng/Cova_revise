# PBMC evaluation-dimensionality and score-provenance audit

This record accompanies [Repository Table D17](../../tables/complete/D17.md). It compares all 50 versus the first 30 dimensions of the same four baseline reproduction embeddings. Cell IDs, labels, original metric functions and evaluation-package versions were fixed within the audit. The historical comparison is limited to the first manuscript's displayed precision.

- `tables/D17_PBMC_score_provenance.xlsx`: source paths, dimensions, all four metrics, environment versions and Cova replay comparators.
- `results/`: twelve baseline evaluations (four methods × three input conditions), two additional Cova checks and full metric comparisons.
- `validation/`: input identity checks, SHA-256 manifest, actual evaluation function, environment, execution logs and audit checks.
- `provenance/`: original and executed scripts and historical environment records.
- `code/`: audit scripts. Run the R scripts from the original workspace root; large input RDS/CSV files are identified by path and SHA-256 and are not duplicated here.

The packaged Cova replay reference is the 20 September revision checkpoint. Relative to the 5 September Cova reproduction, the maximum absolute difference is approximately 6.83 × 10⁻⁷. The original pre-submission full-precision outputs were unavailable. Current 30-dimensional comparison scores are retained; 50-dimensional scores are included only in this provenance audit.
