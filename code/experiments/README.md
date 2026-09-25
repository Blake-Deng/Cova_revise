# Experiments supporting the response to reviewers

This directory adds the executed experiment sources omitted from the previous figure-and-table archive. It preserves the original scientific code under `server_snapshot/` and supplies configurable release entry points. See `../../RESPONSE_CODE_INDEX.md` at the repository root for the comment-to-code-to-table index.

## Start here

There are three distinct operations:

1. **Rebuild the delivered numeric tables from recorded evaluations.** This is fast and requires Python's standard library only. It checks the final four-metric results, the retained population metrics, and the full factorial summaries against the delivered CSVs.
2. **Fit integrations and evaluate them again.** This requires the frozen inputs and the recorded R/Python environments. Outputs go to a separate workspace.
3. **Regenerate artwork from delivered tables.** The existing `code/plotting/` and `code/assembly/` entry points handle this. They do not fit integrations.

From the repository root:

```bash
python3 code/experiments/build_final_tables.py --output ../cova_table_rebuild
```

This rebuilds 12 numeric tables, including the seven-method PBMC table, both eight-representation pancreas tables (seven integrations plus PCA), the 224 per-type rows, 88 L2 results, 110 factorial contrasts, and 22 both-L2 weight-sensitivity rows. It preserves the shipped result files. `table_rebuild_audit.json` records the checks. Historical protocol inventories, environment records, and measured runtime provenance are retained as records rather than inferred from metric values.

## Final metric protocol

Use `rescore_final.py`, which calls `../evaluate_original_metrics.R` and `../original_evaluateMethod.R`, for the four principal metrics in the current response:

| Stored field | Figure/table label | Definition and direction |
|---|---|---|
| `iLISI` | LISI (batch) | Mean `lisi::compute_lisi`; perplexity 30, nn_eps 0; higher |
| `cLISI` | LISI (cell type) | Same original LISI function; lower |
| `ASW_batch` | ASW (batch) | Global batch labels, Euclidean distance, original `ScoreASW`; lower |
| `ASW_celltype` | ASW (cell type) | Global cell-type labels, Euclidean distance, original `ScoreASW`; higher |

The early scripts use scIB graph-normalized LISI and cell-type-conditioned batch ASW. Those aggregate scores are **intermediates, not the current response results**. The early evaluations remain necessary to recover isolated-label F1/ASW and per-type diagnostics, whose definitions were retained. The final scoring stage overwrites only the four principal score fields in newly built output tables. It does not change fitting, cell order, biological labels, or the delivered tables.

The final original-metric batch contains **126 evaluations**: 88 L2 embeddings + six non-Cova PBMC methods + 16 pancreas method/scenario representations evaluated on both all cells and shared types. PBMC Cova reuses the both-L2, weight-0.5 evaluation among the 88; it is not counted twice.

## Input data

`data/external_inputs.json` gives six exact frozen input paths, byte sizes, SHA-256 hashes, and roles. The original expression matrices and large RDS objects are not inside this GitHub ZIP. A data provider must distribute these files separately, preserving the listed relative paths. `data/README.md` explains acquisition and reconstruction; accession names alone do not reconstruct the exact supplied pancreas preprocessing.

On the original server, use `/home/dt2024/dt2024020307/Feng_bioinformatics` as `--input-root`. On another machine, use a directory containing the six files under their listed paths:

```bash
python3 code/experiments/prepare_workspace.py \
  --workspace ../cova_replay \
  --input-root /path/to/frozen-input-root
```

The command verifies all six checksums, copies code into a new workspace, and links the input files read-only by convention. Add `--copy-inputs` for independent copies. The target must be empty. It never overwrites the original server experiments. Without `--input-root`, it stages code only; place the missing inputs before running fitting stages.

`server_snapshot/` is byte-for-byte archived source. Do not run its old server launchers blindly: some contain absolute paths, outdated aggregate-score wording, or cron commands. `prepare_workspace.py` adjusts only interpreter/reference paths in the staged copy and logs every changed source hash. `run_experiments.py` is the supported release launcher; it does not install cron jobs or launch tmux automatically.

## Execution order

Use Python 3.11 for the main Scanpy/scIB environment and the separate recorded Python 3.10/scVI 1.2.0 environment for scVI. Configure `R_LIBS_USER`, `RETICULATE_PYTHON`, and, when needed, `COVA_SCVI_LD_LIBRARY_PATH`; see `environments/README.md`. The original large inputs should already be available.

```bash
python3 code/experiments/run_experiments.py \
  --workspace ../cova_replay --stage all --jobs 2 \
  --python /path/to/eval-python \
  --scvi-python /path/to/scvi-python \
  --rscript /path/to/Rscript --dry-run
```

Remove `--dry-run` after reviewing the commands. The stages are:

| Stage | Work |
|---|---|
| `pbmc-export` | Export the original HVGs, cells and labels; score coordinates 1–30 of stored 50D baselines, without refitting |
| `l2-fit` | Generate all 88 30D embeddings using the three archived batches (24 + 16 + 48); restore CSV cell IDs from input-list order |
| `pbmc-methods` | Fit PBMC Scanorama/scVI at 30D; retain original baselines and Cova weight 0.5 |
| `pancreas-smoke` | Fit all methods on stratified smoke subsets of full and controlled scenarios |
| `pancreas-fit` | Fit full and controlled 2,000-gene/50D scenarios; all methods refit after removal; includes per-type evaluation |
| `l2-population-metrics` | Evaluate all three L2 batches, including pancreas isolated-label metrics, and validate the full 88-row grid |
| `final-score` | Run all 126 original LISI/ASW evaluations; isolate new outputs under `final_original_metrics/` |

`--stage all` executes this order. `--jobs` limits the number of independent workers; the main launcher bounds numerical-library threads to one, while archived scVI explicitly uses four CPU threads. Full ASW evaluation uses dense distances and can require substantial memory. Start with two workers and increase only with available memory.

Then reconstruct and compare:

```bash
python3 code/experiments/build_final_tables.py \
  --workspace ../cova_replay --output ../cova_replayed_tables
```

The comparator deliberately reports any difference greater than 1e-12. Fresh fits on different libraries/hardware need not be numerically identical. A comparison failure must be investigated; it must not be hidden by restoring recorded numbers. New computations never replace the distributed numeric CSVs automatically.

For scoring-only replay against existing server outputs, `rescore_final.py --workspace /path/to/original-workspace --manifest-only` verifies input existence and hashes without running metrics. `--only PBMC_cca`, for example, evaluates a single representation. Actual scoring writes to `final_original_metrics/`, outside the existing result directories.

## Exact experiment boundaries

- **PBMC:** 10,434 cells, original 2,000 HVGs, 30 evaluated dimensions. CCA/RPCA/Harmony/fastMNN use stored 50D representations truncated only for scoring. D17 retains the independent 50D/30D audit.
- **Matched pancreas:** 16,382 complete cells, nine batches, 14 types, supplied 2,000 genes and 50D. Controlled removal is applied before fitting. Acinar remains in celseq, delta in celseq2, and gamma in five batches. Fractional supplied counts are retained; this is not a verified raw-integer-count scVI benchmark.
- **L2:** the historical 30D preprocessing is distinct from the matched 50D pancreas comparison. Both datasets have 2 × 2 × 11 configurations and one seed. The original three weights, the two added weights, and the remaining six weights are all included; no interpolation is used.
- **Runtime:** original method timings and measured revision timings are separate sessions. A fresh run does not reproduce wall-clock values by definition. The measured additions and worker code are included; the original five timings remain recorded original benchmarks.
- **Comments 3–5:** code-flow audit, weight sensitivity and reference/RAG scope records are included. The RAG record is a workflow demonstration, not a new alternative-RAG benchmark. Large atlas/query inputs remain external.

## Source and validation records

`validation/experiment_source_manifest.json` identifies each copied source and record by SHA-256. `validation/experiment_records/` holds original score checkpoints, population results, protocol records and environment records. `validation/experiment_package/` reports the checks performed on this release, separately from historical completed experiments. See `RELEASE_NOTES_20260925.md` for the exact validation scope.
