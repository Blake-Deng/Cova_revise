from pathlib import Path
import hashlib
import json
import os

import anndata

root = Path(__file__).resolve().parent
path = root / "downloads/human_pancreas_norm_complexBatch.h5ad"
sha = hashlib.sha256()
with path.open("rb") as handle:
    for block in iter(lambda: handle.read(1024 * 1024), b""):
        sha.update(block)

adata = anndata.read_h5ad(path, backed="r")
summary = {
    "file": path.name,
    "sha256": sha.hexdigest(),
    "shape": list(adata.shape),
    "obs_columns": list(adata.obs.columns),
    "batch_column": "tech",
    "label_column": "celltype",
    "n_batches": int(adata.obs["tech"].nunique()),
    "n_celltypes": int(adata.obs["celltype"].nunique()),
    "batch_counts": {str(k): int(v) for k, v in adata.obs["tech"].value_counts().sort_index().items()},
    "celltype_counts": {str(k): int(v) for k, v in adata.obs["celltype"].value_counts().sort_index().items()},
    "layers": list(adata.layers.keys()),
    "obsm": list(adata.obsm.keys()),
}
(root / "03_pancreas_manifest.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
