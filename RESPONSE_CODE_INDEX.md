# Response comment → experiment code → evidence

The paths below are relative to this repository. `EXP` in the table abbreviates `code/experiments/server_snapshot/Cova-main/reviewer_work/`. Complete commands are in `code/experiments/README.md`. All D-numbered tables retain their existing identities.

| Response item | Executed experiment / analysis source | Final evidence |
|---|---|---|
| Major 1(a): expanded PBMC comparison | `EXP/reviewer_1a_state_of_art/export_pbmc_benchmark.R`, `run_pbmc_benchmark.py`, `run_pbmc_scvi.py`; `code/experiments/rescore_final.py` | D01, D02, D17, D22; `tables/numeric/pbmc_7_methods.csv`; main Figure 2 / response R1 |
| Major 1(a): running time | Same PBMC workers; `source/runtime/`; `code/plotting/update_pbmc_runtime.py` | `tables/numeric/pbmc_runtime_7methods.csv`; recorded original/revision sessions kept separate |
| Major 1(b): matched pancreas and controlled overlap | `EXP/reviewer_1b_matched_overlap/prepare_data.py`, `run_r_method.R`, `run_python_method.py`, `run_queue.py`; frozen `data/genes.txt` | D03–D06, D17–D20; Supplementary S1 / response R2 |
| Major 1(c): isolated/rare/exclusive populations | `EXP/reviewer_1b_matched_overlap/evaluate_method.py`; `EXP/evaluation_common.py`; final original-metric rescoring | D07–D09, D14, D20; Supplementary Tables S1–S3; Supplementary Figure S5 |
| Major 2: two L2 steps | `EXP/reviewer_2_l2_ablation/run_l2_ablation.R`, `export_embeddings.R`; `EXP/reviewer_2_l2_ablation_extra/run_extra.R`; `EXP/reviewer_2_l2_sweep_11/run_weights.R`, `evaluate_sweep.py` | D10, D15, D16, D21; all 88 embeddings and 110 contrasts; Supplementary S2 / response R3–R4 |
| Major 2: final summaries | `code/experiments/rescore_final.py`, `build_final_tables.py`; archived `EXP/original_metrics_20260920/code/aggregate.py` | `l2_all_88_embeddings.csv`, `l2_effects_11_weights_recomputed.csv`, `l2_signed_contrasts_110.csv` |
| Major 3: method interpretation | `code/author_original/cova.R`; `EXP/reviewer_3_method_clarity/audit_method_flow.sh` | Recorded method-flow audit; controlled-overlap results above document limitations |
| Major 4: adjustable weight | The complete L2 fitting scripts above; `code/experiments/build_final_tables.py`; `code/plotting/replot_author_curves.R` | D11–D12, D15–D16, D21; 22 both-L2 rows; Supplementary S3 / response R5 |
| Major 5: reference mapping / RAG | `code/author_original/step06*`–`step11*`; `code/experiments/server_snapshot/Cova-main/reproduce/stage.R`; `EXP/reviewer_5_rag_scope/audit_rag_outputs.sh` | Recorded reference/RAG audit, original workflow sources; no alternative RAG benchmark is represented |
| Minor 1: installation and minimal workflow | `code/minimal_example/run_example.sh`, `minimal_workflow.R`; `code/experiments/environments/` | D13; saved example outputs and validation |
| Minor 2: output representation | `code/author_original/cova.R`; minimal workflow | Corrected low-dimensional representation and projection checks; no corrected expression matrix claimed |
| PBMC score provenance / dimensionality | `validation/pbmc_dimensionality_audit/code/` and README | D17 appended audit; original display precision and revision outputs distinguished |
| Supplementary/response plotting | `code/plotting/`, `code/assembly/`; historical UMAP generation in `EXP/build_review_pack/compute_umap.R` and `EXP/build_revision_v2/umap_assets.R` | `figure_correspondence.csv`; delivered coordinate layers and editable masters in `source/` |

## Which results to use

`tables/numeric/` contains the current final values. `tables/Complete_Evidence_Tables.xlsx`, `tables/complete/`, and `tables/catalog.json` provide D01–D22. Old aggregate scIB scores under `validation/experiment_records/` document an intermediate stage; only their isolated-label/per-type results are retained in the final evidence. The final four LISI/ASW fields are rebuilt from `validation/experiment_records/original_metric_scores/`.

Response and Supplementary may intentionally reuse a panel. Main/Supplementary duplication rules and figure numbering remain defined by `figure_correspondence.csv`; no figures or scientific results were changed in this code-completion release.
