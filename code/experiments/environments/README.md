# Recorded environments

Use two Python environments as in the executed work. `requirements-evaluation.txt` and `requirements-scvi.txt` list the key recorded versions; complete R session logs remain in `code/environments/` and `validation/experiment_records/`. These are environment records, not a cross-platform lockfile.

```bash
python3.11 -m venv /path/to/eval-env
/path/to/eval-env/bin/python -m pip install -r code/experiments/environments/requirements-evaluation.txt
python3.10 -m venv /path/to/scvi-env
/path/to/scvi-env/bin/python -m pip install -r code/experiments/environments/requirements-scvi.txt
```

The original server supplied preinstalled R 4.2.0, Seurat 5.2.1, SeuratObject 5.0.2, Matrix 1.6-4, SeuratWrappers 0.4.0, harmony 1.2.4, batchelor 1.14.1, reticulate 1.46.0, SeuratIntegrate 0.4.1, Rfast 2.1.5.2 and lisi 1.0. `check_environment.R` checks the required namespaces and prints installed versions. Original metric implementations also have saved function bodies under `validation/experiment_records/original_metric_evaluation/`.

Installed-source metadata records lisi commit `a917556310d8d2c66833dcc35aa3d0f4d1b6e0f4` from `immunogenomics/lisi` and SeuratIntegrate commit `a27d90f9e71f2a2a717d1743baa03306b1432de1` from `cbib/Seurat-Integrate`. SeuratWrappers reported 0.4.0 without an installed-source commit. Use the recorded versions where possible and compare outputs rather than assuming identical results across releases.

Set interpreter paths through the release launcher. On systems that need dynamic-library overrides, set `LD_LIBRARY_PATH` for the main R/evaluation environment and `COVA_SCVI_LD_LIBRARY_PATH` for the scVI environment. `R_LIBS_USER` locates user R packages; `RETICULATE_PYTHON` selects the numerical Python used by Cova.

On old GLIBC systems, scIB's bundled graph-LISI executable may not run. `../compatibility/knn_graph.cpp` and its MIT license are included from the locally installed scIB 1.1.7 source. Build it locally and replace the executable **inside a dedicated evaluation environment**:

```bash
c++ -O3 -std=c++11 code/experiments/compatibility/knn_graph.cpp -o /tmp/cova_scib_knn_graph
```

Copy the compiled executable to that environment's `scib/knn_graph/knn_graph.o`, retaining the original as a backup. Do not modify unrelated environments. This compatibility binary is needed only by historical scIB aggregate evaluation; the final four principal metrics use the R implementations.

This release does not rerun package installation or claim that a newly resolved environment was tested. Release smoke validation used the recorded server environments; see the validation report.
