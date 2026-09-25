from pathlib import Path
import pandas as pd
import anndata as ad
from scipy import io, sparse

root = Path(__file__).resolve().parent
out = root / "r_input"
out.mkdir(exist_ok=True)
a = ad.read_h5ad(root / "downloads/human_pancreas_norm_complexBatch.h5ad", backed="r")
counts = sparse.csr_matrix(a.layers["counts"])
io.mmwrite(out / "counts.mtx", counts)
pd.DataFrame({"cell": a.obs_names.astype(str), "Method": a.obs["tech"].astype(str),
              "CellType": a.obs["celltype"].astype(str)}).to_csv(out / "metadata.csv", index=False)
pd.Series(a.var_names.astype(str)).to_csv(out / "genes.txt", index=False, header=False)
pd.Series(a.obs_names.astype(str)).to_csv(out / "cells.txt", index=False, header=False)
print("EXPORTED", a.shape)
