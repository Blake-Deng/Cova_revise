# Cova revision code and supplementary data

Supporting code and detailed results for **Cova: an ultra-fast covariance aligner for single-cell data integration**.

This repository accompanies the September 2026 revision. The Supplementary Information contains six numbered figures and four summary tables (S1–S4). Complete evidence tables (Repository Tables D01–D22), full-precision numerical results, source code, and figure-reproduction materials are provided here.

## Start here

| What you need | Where to find it |
| --- | --- |
| Browse all 22 repository tables | [Table index](tables/README.md) |
| Download the evidence workbook | [Complete_Evidence_Tables.xlsx](tables/Complete_Evidence_Tables.xlsx) |
| Read individual tables and notes | [Markdown tables and CSV parts](tables/complete/) |
| Access full-precision results | [Numerical CSV files](tables/numeric/) |
| Run a small Cova example | [Minimal workflow](code/minimal_example/README.md) |
| Locate source code and scripts | [Code guide](code/README.md) |
| Reproduce figures from supplied results | [Reproduction instructions](docs/REPRODUCIBILITY.md) |
| Inspect the PBMC 30/50-dimensional audit | [Audit records](validation/pbmc_dimensionality_audit/README.md) |
| Match main, response, and supplementary figures | [Figure correspondence](figure_correspondence.csv) |

## Find detailed results behind the Supplementary

| Supplementary item | Detailed repository records |
| --- | --- |
| Figure S1: matched pancreas comparison | [D04](tables/complete/D04.md), [D05](tables/complete/D05.md), [D06](tables/complete/D06.md), [D09](tables/complete/D09.md) |
| Figure S2: L2 ablation | [D15](tables/complete/D15.md), [D16](tables/complete/D16.md), [D21](tables/complete/D21.md) |
| Figure S3: Weight sensitivity | [D10](tables/complete/D10.md), [D11](tables/complete/D11.md), [D12](tables/complete/D12.md) |
| Figure S4: complete and controlled UMAPs | [Saved coordinates](source/umap_coordinates/), [metadata](source/metadata/), [D17](tables/complete/D17.md) |
| Figures S5–S6: rare and exclusive populations | [D07](tables/complete/D07.md), [D08](tables/complete/D08.md), [D09](tables/complete/D09.md), [D14](tables/complete/D14.md) |
| Table S1: population size and coverage | [D03](tables/complete/D03.md), [D19](tables/complete/D19.md), [D20](tables/complete/D20.md), [complete counts](tables/complete/population_batch_counts_full.csv), [controlled counts](tables/complete/population_batch_counts_controlled.csv) |
| Tables S2–S3: per-cell-type F1 | [D14](tables/complete/D14.md), [224 full-precision results](tables/numeric/pancreas_per_celltype_all_224.csv) |
| Table S4: normalization effects | [D10](tables/complete/D10.md), [D15](tables/complete/D15.md), [D16](tables/complete/D16.md), [D21](tables/complete/D21.md) |

PBMC benchmark results are in [D01](tables/complete/D01.md); the seven-method runtime record for main Figure 2C is [pbmc_runtime_7methods.csv](tables/numeric/pbmc_runtime_7methods.csv). Protocols and metric definitions are in [D02](tables/complete/D02.md), [D17](tables/complete/D17.md), and [D22](tables/complete/D22.md).

## PBMC evaluation dimensionality

The expanded comparison evaluates all seven methods in 30 dimensions. For CCA, RPCA, Harmony and fastMNN, the first 30 coordinates of the stored 50-dimensional embeddings are scored without refitting. [D17](tables/complete/D17.md) now includes six table parts covering the protocol inventory, dimensionality provenance, all four metrics, evaluation environment and Cova replay scope. The [audit directory](validation/pbmc_dimensionality_audit/README.md) supplies the author’s code, input identities, environments and execution records.

The audit compares historical baseline scores at their displayed precision because the original pre-submission full-precision outputs were unavailable. The Cova replay comparator is the 20 September revision checkpoint. Reported benchmark scores and scientific figure artwork are retained.

## Download and use

Use **Code → Download ZIP**, or clone the repository:

```bash
git clone https://github.com/Blake-Deng/Cova_revise.git
cd Cova_revise
```

Reading tables does not require running code. For figure reproduction, follow [the environment and command guide](docs/REPRODUCIBILITY.md). For synthetic reference fitting and query projection, follow [the minimal workflow](code/minimal_example/README.md).

## Repository layout

```text
code/                  Cova code, evaluators, plotting and assembly scripts
tables/                Evidence workbook, D01–D22, full-precision CSV results
source/                Saved coordinates, metadata, runtime records, figure masters
outputs/               Supplied plots and editable figure/table decks
docs/                  Reproduction instructions and provenance notes
validation/            Historical checks and publication package checks
figure_correspondence.csv
requirements.txt       Python dependencies for figure/document assembly
SHA256SUMS             Checksums of published package files
```

The [additional data-table deck](outputs/figure_decks/Additional_data_tables_editable.pptx) and [PDF](outputs/figure_decks/Additional_data_tables_editable.pdf) contain full per-type ASW grids and population-by-batch matrices. [Main, supplementary, and response decks](outputs/figure_decks/) are supplied as figure assets; older layout masters are described in [the provenance guide](docs/PROVENANCE.md).

## Scope and interpretation

This package supports inspection of reported results, figure reconstruction from saved numerical outputs, and the synthetic Cova workflow. It does not include all raw expression matrices or a complete pipeline that refits every benchmark method. Original analysis scripts retain historical data paths; use the portable entry points in the code guide.

The L2 experiment contains 88 embeddings and 110 contrasts across 11 measured weights. Matched pancreas comparisons use 2,000 supplied genes and 50 dimensions; the separate L2 analysis uses 30 dimensions. Metric definitions and preferred directions are specified in D22.

PBMC runtimes combine five original measurements with separate revision runs for Scanorama and scVI on the same Intel Xeon E5-2697 v2 server. The records preserve that distinction; the combined comparison is descriptive. See [runtime records](source/runtime/) and [validation notes](validation/README.md).

When referring to these materials, identify this repository and the commit used. No archival DOI is assigned by this repository.
