# Minimal Cova workflow

The example runs entirely from the files in this directory. It creates two synthetic batches (80 cells each), fits a 10D Cova reference, projects 80 query cells, and checks that the reference embedding is unchanged. It also computes a reference UMAP and query projection with uwot. This checks installation and the API, not biological integration accuracy.

Install R packages `irlba`, `Matrix`, `FNN`, `matrixStats`, `reticulate`, `uwot`, and Python `numpy` in compatible environments. Set `RETICULATE_PYTHON` to that Python executable. The recorded versions are supplied in `environment_R.txt` and the execution's `R_sessionInfo.txt`.

```bash
export RETICULATE_PYTHON=/path/to/your/python
bash run_example.sh
# optional explicit R executable and output directory:
COVA_RSCRIPT=/path/to/Rscript bash run_example.sh /path/to/output
```

`example_output/run.log` records a successful run on 15 September 2026; `validation.txt` states the checked output dimensions. A fresh dependency installation on other operating systems has not been tested. The runner uses paths relative to itself and does not need the server's original project directory.
