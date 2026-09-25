from pathlib import Path
import json
import os
import platform
import sys
import time

import anndata as ad
import numpy as np
import scanpy as sc
import scanorama

ROOT = Path(__file__).resolve().parent
data_path = ROOT / "downloads/human_pancreas_norm_complexBatch.h5ad"
out = ROOT / "results"
out.mkdir(exist_ok=True)

sc.settings.n_jobs = 1
adata = ad.read_h5ad(data_path)
adata.obs["tech"] = adata.obs["tech"].astype(str)
adata.obs["celltype"] = adata.obs["celltype"].astype(str)

meta = {
    "python": sys.version,
    "platform": platform.platform(),
    "scanpy": sc.__version__,
    "scanorama": getattr(scanorama, "__version__", "unknown"),
    "cells": int(adata.n_obs),
    "genes": int(adata.n_vars),
    "batches": sorted(adata.obs["tech"].unique().tolist()),
    "labels": sorted(adata.obs["celltype"].unique().tolist()),
    "seed": 123,
}
(out / "python_environment.json").write_text(json.dumps(meta, indent=2) + "\n")
adata.write_h5ad(out / "pancreas_input_snapshot.h5ad", compression="gzip")

# Scanorama follows its documented log-normalized/PCA workflow. The input X is
# the supplied normalized benchmark matrix; batch-specific matrices are used so
# integration cannot use labels.
scan = adata.copy()
sc.pp.pca(scan, n_comps=50, svd_solver="arpack", random_state=123)
started = time.time()
parts = [scan[scan.obs["tech"] == batch].copy() for batch in sorted(scan.obs["tech"].unique())]
scanorama.integrate_scanpy(parts, dimred=50, seed=123, verbose=1)
scan.obsm["X_scanorama"] = np.zeros((scan.n_obs, parts[0].obsm["X_scanorama"].shape[1]), dtype="float32")
offset = 0
for part in parts:
    scan.obsm["X_scanorama"][scan.obs_names.get_indexer(part.obs_names)] = part.obsm["X_scanorama"]
scan.uns["runtime_seconds"] = time.time() - started
scan.write_h5ad(out / "scanorama_pancreas.h5ad", compression="gzip")
print("SCANORAMA_DONE", scan.uns["runtime_seconds"])
