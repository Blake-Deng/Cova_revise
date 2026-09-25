from pathlib import Path
import time
import os
import subprocess
import anndata as ad
import numpy as np
import pandas as pd
from scipy.io import mmread
import scanorama
from evaluation_common import atomic_csv, evaluate_embedding, log, write_json, write_legend

root = Path(__file__).resolve().parent
work = root / 'pbmc'
src, out = work / 'input', work / 'results'
out.mkdir(parents=True, exist_ok=True)
meta = pd.read_csv(src / 'metadata.csv', index_col='cell')
genes = pd.read_csv(src / 'genes.csv')['gene'].astype(str)
counts = mmread(src / 'counts.mtx').T.tocsr()
norm = mmread(src / 'normalized.mtx').T.tocsr()
assert counts.shape == norm.shape == (len(meta), len(genes))
assert np.isfinite(counts.data).all() and (counts.data >= 0).all()
assert np.allclose(counts.data, np.round(counts.data))
assert meta.index.is_unique and genes.is_unique and not meta.isna().any().any()
base = ad.AnnData(norm, obs=meta.copy(), var=pd.DataFrame(index=genes))
write_json(out / 'protocol.json', {
    'cells': len(meta), 'HVGs': len(genes), 'dimensions': 30, 'seed': 123,
    'scvi': '1.2.0 (existing Python 3.10 environment)', 'scanorama': scanorama.__version__,
    'scvi_epochs': 200, 'scvi_input': 'raw counts on original Seurat HVGs',
    'scanorama_input': 'original Seurat log-normalized data on the same HVGs',
    'baselines': 'reuse original embeddings, first 30 dimensions',
    'cova_weight': 0.5, 'weight_selection': 'existing PBMC example, fixed before scoring',
    'scope': 'matched cells, labels, HVGs and evaluated dimensions; method-specific transforms retained',
})
scan_path = out / 'scanorama_embedding.csv'
if not scan_path.exists():
    log('START PBMC Scanorama')
    start = time.monotonic()
    parts = [base[base.obs.Method == batch].copy() for batch in sorted(meta.Method.unique())]
    scanorama.integrate_scanpy(parts, dimred=30, seed=123, verbose=1)
    frame = pd.concat([pd.DataFrame(p.obsm['X_scanorama'], index=p.obs_names) for p in parts]).loc[meta.index]
    atomic_csv(frame.rename_axis('cell').reset_index(), scan_path)
    write_json(out / 'scanorama_runtime.json', {'seconds': time.monotonic()-start})
    log('DONE PBMC Scanorama')
scvi_path = out / 'scvi_embedding.csv'
if not scvi_path.exists():
    env = os.environ.copy()
    env['LD_LIBRARY_PATH'] = '/home/toolkit/tools/saw-8.2.2/anaconda_3.10/lib'
    env['PYTHONPATH'] = ''
    subprocess.run(['/home/toolkit/tools/saw-8.2.2/anaconda_3.10/bin/python',
                    str(root / 'run_pbmc_scvi.py')], env=env, check=True)
paths = {'scanorama': scan_path, 'scvi': scvi_path}
paths.update({m: src / f'{m}_embedding.csv' for m in ('cca','rpca','harmony','mnn')})
paths['cova'] = root / '../reviewer_2_l2_ablation/results/PBMC_pre1_post1_w05.emb.csv'
rows = []
for method, path in paths.items():
    frame = pd.read_csv(path, index_col=0)
    assert frame.index.is_unique and set(frame.index) == set(meta.index), method
    row = evaluate_embedding(frame.loc[meta.index].to_numpy(), meta, 'Method', 'CellType',
                             out / 'metric_checkpoints' / f'{method}.json', {'method': method}, False)
    rows.append(row)
    atomic_csv(pd.DataFrame(rows), out / 'pbmc_metrics_partial.csv')
assert len(rows) == 7
atomic_csv(pd.DataFrame(rows), out / 'pbmc_metric_summary.csv')
write_legend(out / 'metric_legend.csv')
write_json(out / 'complete.json', {'methods': 7, 'dimensions': 30})
log('COMPLETE PBMC: seven methods')
