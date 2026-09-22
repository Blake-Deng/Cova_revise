# Reproduction instructions

## Available levels of reproduction

1. Inspect results in the workbook or CSV/Markdown tables without installing software.
2. Rebuild plots and figure decks from supplied results and saved coordinates.
3. Run the synthetic Cova example for reference fitting and query projection.

Raw expression matrices and all method-specific fitting pipelines are not bundled. Figure reconstruction uses measured outputs already present; UMAP replotting uses saved coordinates and does not refit UMAP.

## Python figure assembly

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Original version records are in `code/environments/`. The complete original benchmark environment was not recreated during publication checks.

These commands write to `source/author_uploaded_layout.pptx`, `outputs/`, selected table files, and validation records. Use a disposable clone or copy to retain supplied outputs unchanged. Run in order:

```bash
python code/plotting/update_pbmc_runtime.py
python code/plotting/update_metric_panels.py
python code/assembly/rebuild_figure_decks.py
```

The first command reconstructs the runtime panel from recorded measurements; it does not time new integration runs. The second recreates metric panels from CSVs. The third assembles artwork and four editable summary tables. The supplementary deck has 13 pages including its index; the accompanying Word Supplementary has 15 pages including Methods, so page numbers differ.

PDF export requires `libreoffice` and `pdfimages` (Poppler) on PATH, plus PyMuPDF from requirements.txt:

```bash
python code/assembly/render_decks.py
```

The supplied exporter invokes the Linux command name `libreoffice`. On systems with a different executable name, provide that command on PATH. PDF export was not rerun during public-package preparation; supplied figure PDFs are retained unchanged.

## Standalone R plots

These scripts use base R and `pdftoppm` from Poppler. Run from the repository root:

```bash
Rscript code/plotting/replot_author_curves.R .
Rscript code/plotting/replot_population_panels.R .
Rscript code/plotting/replot_umap_assets.R .
```

Outputs are written to `outputs/author_R_plots/`, `outputs/population_R_plots/`, and `outputs/UMAP_assets/`. Standalone plots and manually composed decks have different arrangements. Scripts use the original plotting expressions, palette, and supplied numerical values.

## Minimal Cova workflow

Install R packages and Python NumPy as described in [the minimal example README](../code/minimal_example/README.md). Point RETICULATE_PYTHON to the Python executable with NumPy:

```bash
export RETICULATE_PYTHON=/path/to/python-with-numpy
bash code/minimal_example/run_example.sh "$PWD/local_runs/minimal_example"
```

The example creates two synthetic 80-cell batches, fits a 160-cell reference in 10 dimensions, projects 80 query cells, verifies that the reference is unchanged, and generates a UMAP. Supplied outputs record an earlier successful run. This installation/API check does not measure biological integration quality.

The publication workstation lacks `irlba`, `reticulate`, and `uwot`; the example was not rerun during package preparation. Its original outputs and version records remain available.

## Integrity and validation

SHA256SUMS records every published payload file except itself. On Linux use `sha256sum -c SHA256SUMS`; on macOS use `shasum -a 256 -c SHA256SUMS`. Checksums change after reproduction commands regenerate outputs.

[Publication checks](../validation/publication_checks.json) distinguish checks performed on this package from [historical validation](../validation/README.md). No new benchmark integration results were generated for this upload.
