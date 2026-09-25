from pathlib import Path
import anndata as ad
import numpy as np
import pandas as pd
import scanpy as sc
import matplotlib.pyplot as plt
from sklearn.metrics import silhouette_samples
from scib.metrics.clustering import get_resolutions
from evaluation_common import atomic_csv, write_json, log

root = Path(__file__).resolve().parent
out = root / 'celltype_analysis'
out.mkdir(exist_ok=True)
base = ad.read_h5ad(root / 'downloads/human_pancreas_norm_complexBatch.h5ad', backed='r')
meta = base.obs[['tech','celltype']].copy()
base.file.close()
counts = pd.crosstab(meta.celltype, meta.tech)
presence = counts.gt(0).sum(axis=1)
profile = pd.DataFrame({'cells': counts.sum(axis=1), 'batches_present': presence})
profile['fraction'] = profile.cells / len(meta)
profile['rare_below_1pct'] = profile.fraction < .01
profile['dataset_specific'] = presence == 1
profile['scib_isolated'] = presence == presence.min()
atomic_csv(counts.rename_axis('celltype').reset_index(), out / 'celltype_batch_counts.csv')
atomic_csv(profile.rename_axis('celltype').reset_index(), out / 'celltype_profile.csv')
summary = pd.read_csv(root / 'results/pancreas_metric_summary.csv').set_index('method')
rows = []
for method in summary.index:
    method_dir = out / method
    method_dir.mkdir(exist_ok=True)
    result_path = method_dir / 'scores.csv'
    if result_path.exists():
        rows.append(pd.read_csv(result_path))
        continue
    if method in ('scanorama','scVI'):
        name, key = ('scanorama_pancreas.h5ad','X_scanorama') if method == 'scanorama' else ('scvi_pancreas.h5ad','X_scVI')
        src = ad.read_h5ad(root / 'results' / name, backed='r')
        frame = pd.DataFrame(src.obsm[key], index=src.obs_names).loc[meta.index]
        src.file.close()
    else:
        frame = pd.read_csv(root / 'results' / f'{method}_embedding.csv', index_col=0).loc[meta.index]
    a = ad.AnnData(np.zeros((len(meta),1), dtype=np.float32), obs=meta.copy())
    a.obsm['X_eval'] = frame.to_numpy()
    sc.pp.neighbors(a, use_rep='X_eval', n_neighbors=90, random_state=123)
    scores = profile.copy()
    scores['F1'] = 0.0
    scores['best_resolution'] = np.nan
    for resolution in get_resolutions(n=10, max=2):
        path = method_dir / f'clusters_{resolution}.csv'
        if path.exists():
            clusters = pd.read_csv(path, index_col='cell').loc[meta.index,'cluster'].astype(str)
        else:
            log(f'CLUSTER {method} resolution={resolution}')
            sc.tl.leiden(a, resolution=resolution, key_added='cluster', random_state=0)
            clusters = a.obs.cluster
            atomic_csv(pd.DataFrame({'cell': meta.index, 'cluster': clusters.to_numpy()}), path)
        tab = pd.crosstab(meta.celltype, clusters).reindex(scores.index, fill_value=0)
        # Standard one-vs-rest F1: 2*TP/(true population size + predicted cluster size).
        f1 = (2 * tab / (tab.sum(axis=0).to_numpy()[None,:] + scores.cells.to_numpy()[:,None])).max(axis=1)
        improved = f1 > scores.F1
        scores.loc[improved, 'best_resolution'] = resolution
        scores['F1'] = np.maximum(scores.F1, f1)
    values = silhouette_samples(a.obsm['X_eval'], meta.celltype)
    scores['ASW_scaled'] = pd.Series((values+1)/2, index=meta.index).groupby(meta.celltype, observed=True).mean()
    # Verify the isolated-label subset reproduces the previously saved scIB aggregate.
    isolated = scores.loc[scores.scib_isolated]
    assert np.isclose(isolated.F1.mean(), summary.loc[method,'isolated_F1'], atol=1e-7), method
    assert np.isclose(isolated.ASW_scaled.mean(), summary.loc[method,'isolated_ASW'], atol=1e-7), method
    scores['method'] = method
    scores = scores.rename_axis('celltype').reset_index()
    atomic_csv(scores, result_path)
    rows.append(scores)
    atomic_csv(pd.concat(rows), out / 'per_celltype_partial.csv')
    log(f'DONE {method}: {len(scores)} cell types; scIB aggregate verified')
df = pd.concat(rows)
assert len(df) == len(profile)*7
atomic_csv(df, out / 'per_celltype_metrics.csv')
atomic_csv(df[df.rare_below_1pct | df.dataset_specific | df.scib_isolated], out / 'rare_specific_metrics.csv')
for metric in ('F1','ASW_scaled'):
    table = df.pivot(index='celltype', columns='method', values=metric)
    fig, ax = plt.subplots(figsize=(9,7))
    im = ax.imshow(table.to_numpy(), vmin=0, vmax=1, cmap='viridis', aspect='auto')
    ax.set_xticks(range(len(table.columns)), table.columns, rotation=40, ha='right')
    ax.set_yticks(range(len(table.index)), table.index)
    ax.set_title(f'Pancreas per-cell-type {metric}')
    fig.colorbar(im, ax=ax)
    fig.tight_layout()
    fig.savefig(out / f'celltype_{metric}.pdf')
    plt.close(fig)
write_json(out / 'complete.json', {'methods': 7, 'celltypes': len(profile), 'rows': len(df)})
log('COMPLETE per-cell-type analysis')
