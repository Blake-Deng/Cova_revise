from pathlib import Path
import re
import anndata as ad
import pandas as pd
import matplotlib.pyplot as plt
from evaluation_common import METRICS, evaluate_embedding, atomic_csv, log, write_json, write_legend

root = Path(__file__).resolve().parent
res = root / 'results'
pbmc = pd.read_csv(root / 'pbmc_metadata.csv', index_col='cell')
pan = ad.read_h5ad(root / '../reviewer_1a_state_of_art/downloads/human_pancreas_norm_complexBatch.h5ad', backed='r')
pan_meta = pan.obs[['tech', 'celltype']].rename(columns={'tech': 'Method', 'celltype': 'CellType'}).copy()
pan.file.close()
rows = []
for dataset, meta in [('PBMC', pbmc), ('pancreas', pan_meta)]:
    paths = sorted(res.glob(f'{dataset}_*.emb.csv'))
    if len(paths) != 12:
        raise ValueError(f'Expected 12 embeddings for {dataset}, found {len(paths)}')
    for path in paths:
        method = path.name.removesuffix('.emb.csv')
        frame = pd.read_csv(path, index_col='cell')
        if not frame.index.is_unique or set(frame.index) != set(meta.index):
            raise ValueError(f'Cell identities do not match for {method}')
        row = evaluate_embedding(frame.loc[meta.index].to_numpy(), meta, 'Method', 'CellType',
                                 res / 'metric_checkpoints' / f'{method}.json',
                                 {'dataset': dataset, 'method': method}, dataset == 'pancreas')
        pre, post, weight = re.search(r'_pre([01])_post([01])_w(01|05|1)$', method).groups()
        row.update(preL2=int(pre), postL2=int(post), weight={'01': 0.1, '05': 0.5, '1': 1.0}[weight])
        rows.append(row)
        atomic_csv(pd.DataFrame(rows), res / 'ablation_metrics_partial.csv')
df = pd.DataFrame(rows)
for metric in METRICS:
    sub = df.dropna(subset=[metric])
    datasets = list(sub.dataset.unique())
    fig, axes = plt.subplots(1, len(datasets), figsize=(6 * len(datasets), 4), squeeze=False)
    for ax, dataset in zip(axes.flat, datasets):
        for (pre, post), group in sub[sub.dataset == dataset].groupby(['preL2', 'postL2']):
            group = group.sort_values('weight')
            ax.plot(group.weight, group[metric], 'o-', label=f'pre-L2={pre}, post-L2={post}')
        ax.set(title=dataset, xlabel='Correction weight (w)', ylabel=metric)
        ax.set_xticks([0.1, 0.5, 1.0])
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(res / f'ablation_{metric}.pdf')
    plt.close(fig)
write_legend(res / 'metric_legend.csv')
atomic_csv(df, res / 'ablation_metrics.csv')
write_json(res / 'evaluation_complete.json', {'embeddings': len(rows), 'figures': 6, 'status': 'complete'})
log('COMPLETE ablation: 24 embeddings, 6 figures')
