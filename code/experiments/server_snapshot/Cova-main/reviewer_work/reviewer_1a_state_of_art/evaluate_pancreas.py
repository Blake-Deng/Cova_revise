from pathlib import Path
import anndata as ad
import pandas as pd
from evaluation_common import evaluate_embedding, atomic_csv, log, write_json, write_legend

root = Path(__file__).resolve().parent
out = root / 'results'
base = ad.read_h5ad(root / 'downloads/human_pancreas_norm_complexBatch.h5ad', backed='r')
meta = base.obs[['tech', 'celltype']].copy()
base.file.close()
rows = []
for name in ('scanorama', 'scVI', 'cca', 'rpca', 'harmony', 'mnn', 'cova'):
    if name in ('scanorama', 'scVI'):
        path, key = ('scanorama_pancreas.h5ad', 'X_scanorama') if name == 'scanorama' else ('scvi_pancreas.h5ad', 'X_scVI')
        a = ad.read_h5ad(out / path, backed='r')
        frame = pd.DataFrame(a.obsm[key], index=a.obs_names)
        a.file.close()
    else:
        frame = pd.read_csv(out / f'{name}_embedding.csv', index_col=0)
    if not frame.index.is_unique or set(frame.index) != set(meta.index):
        raise ValueError(f'Cell identities do not match for {name}')
    row = evaluate_embedding(frame.loc[meta.index].to_numpy(), meta, 'tech', 'celltype',
                             out / 'metric_checkpoints' / f'{name}.json', {'method': name}, True)
    rows.append(row)
    atomic_csv(pd.DataFrame(rows), out / 'pancreas_metrics_partial.csv')
assert len(rows) == 7
atomic_csv(pd.DataFrame(rows), out / 'pancreas_metric_summary.csv')
write_legend(out / 'metric_legend.csv')
write_json(out / 'evaluation_complete.json', {'methods': len(rows), 'status': 'complete'})
log('COMPLETE pancreas: 7 methods')
