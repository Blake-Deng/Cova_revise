from pathlib import Path
import json
import platform
import sys
import time
import anndata as ad
import scvi

ROOT = Path(__file__).resolve().parent
out = ROOT / "results"
out.mkdir(exist_ok=True)
data_path = ROOT / "downloads/human_pancreas_norm_complexBatch.h5ad"
scvi.settings.seed = 123
adata = ad.read_h5ad(data_path)
adata.obs["tech"] = adata.obs["tech"].astype(str)
adata.obs["celltype"] = adata.obs["celltype"].astype(str)
scvi.model.SCVI.setup_anndata(adata, layer="counts", batch_key="tech")
started = time.time()
model = scvi.model.SCVI(adata, n_latent=30, gene_likelihood="nb")
model.train(max_epochs=200, train_size=1.0, check_val_every_n_epoch=None,
            early_stopping=False, batch_size=256, accelerator="cpu")
adata.obsm["X_scVI"] = model.get_latent_representation().astype("float32")
adata.uns["runtime_seconds"] = time.time() - started
adata.write_h5ad(out / "scvi_pancreas.h5ad", compression="gzip")
model.save(out / "scvi_model", overwrite=True)
(out / "scvi_environment.json").write_text(json.dumps({
    "python": sys.version, "platform": platform.platform(),
    "scvi": scvi.__version__, "seed": 123,
    "runtime_seconds": adata.uns["runtime_seconds"]}, indent=2) + "\n")
print("SCVI_DONE", adata.uns["runtime_seconds"])
