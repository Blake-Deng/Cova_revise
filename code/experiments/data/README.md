# Frozen inputs and reconstruction

The six entries in `external_inputs.json` identify the exact inputs consumed by the added revision workflows. They are not included in the code ZIP; total sizes and checksums are recorded. On the original server they remain under `/home/dt2024/dt2024020307/Feng_bioinformatics`. Do not substitute a different pancreas preparation simply because it has the same accession names.

| Input | Acquisition / preparation |
|---|---|
| `human_pancreas_norm_complexBatch.h5ad` | The exact uploaded scIB pancreas preparation, SHA-256 `97e6dfd65553e4d10aa3ef5d904362970a75c677c31d70fabc9234191a09db8c`. Includes GSE81076, GSE85241, GSE86469, GSE84133, GSE81608 and E-MTAB-5061; 16,382 cells, 19,093 genes, `tech`, `celltype`, supplied `counts` layer. An exact public download URL was not preserved in the execution record. Obtain the matching file from the data provider and verify its hash. |
| `step02_allmethod_obj.rds` | Generated from SeuratData `pbmcsca` with the author's step01/step02 workflow; contains frozen labels, HVGs and saved baseline embeddings. The executed adaptation is under `server_snapshot/Cova-main/reproduction/provenance/`. |
| `step03_coval_input_list.rds`, `step03_coval_map.rds` | Produced by the author's step03 preprocessing from the PBMC object. The executed step03 source is archived alongside step01/step02. |
| `pancreas_prepared_seurat.rds`, pancreas `cova_input_list.rds` | Produced by `reviewer_1a_state_of_art/export_pancreas_for_r.py`, `run_r_baselines.R`, and `run_cova_pancreas.R`. These are the historical preprocessing inputs for the **30D L2** experiment, not the later matched 50D comparison. |

The matched pancreas workflow ships its exact 2,000-gene list and its provenance. `prepare_data.py` subsets the supplied H5AD using that list and applies the archived cell-removal rules before any model fitting. Full and controlled matrices are generated in the replay workspace.

The full HCL atlas, mouse query and Azimuth reference are external prerequisites only for the original reference/RAG workflow. `server_snapshot/Cova-main/reproduce/stage.R` records the original adaptation, and `code/author_original/step06*`–`step11*` provide the original sources. For PBMC preparation from SeuratData, also provide the original Azimuth `pbmcref` reference and cached `homologs.rds` file. Recreating inputs under other package versions may change their binary hashes or coordinates; use frozen inputs for a direct replay comparison.

This release provides code, recorded result tables, environment records and precise external-data requirements. It is not a self-contained raw-data archive. Table rebuilding from archived evaluation records requires none of these large inputs.
