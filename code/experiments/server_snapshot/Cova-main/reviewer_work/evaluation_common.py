"""Shared scIB evaluation with atomic checkpoints after each metric."""
import json
from datetime import datetime
from pathlib import Path

import anndata as ad
import numpy as np
import pandas as pd
import scanpy as sc
from scib.metrics import (
    ilisi_graph, clisi_graph, silhouette, silhouette_batch,
    isolated_labels_f1, isolated_labels_asw,
)

METRICS = ['iLISI', 'cLISI', 'ASW_batch', 'ASW_celltype', 'isolated_F1', 'isolated_ASW']


def log(message):
    print(f'{datetime.now().isoformat(timespec="seconds")} {message}', flush=True)


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, indent=2, allow_nan=False))
    temporary.replace(path)


def atomic_csv(frame, path):
    path = Path(path)
    temporary = path.with_suffix('.tmp')
    frame.to_csv(temporary, index=False)
    temporary.replace(path)


def evaluate_embedding(emb, meta, batch_key, label_key, checkpoint, identity, isolated):
    emb = np.asarray(emb)
    if emb.ndim != 2 or len(emb) != len(meta) or not np.isfinite(emb).all():
        raise ValueError(f'Invalid embedding: {identity}, {emb.shape}, metadata={len(meta)}')
    checkpoint = Path(checkpoint)
    row = json.loads(checkpoint.read_text()) if checkpoint.exists() else dict(identity)
    row.update(cells=emb.shape[0], dimensions=emb.shape[1])
    required = METRICS if isolated else METRICS[:4]
    if all(key in row for key in required):
        log(f'SKIP completed {identity}')
        return row
    obs = meta.copy()
    obs.index = obs.index.astype(str)
    for key in (batch_key, label_key):
        if obs[key].isna().any():
            raise ValueError(f'Missing labels in {key}')
        obs[key] = obs[key].astype('category')
    a = ad.AnnData(np.zeros((len(obs), 1), dtype=np.float32), obs=obs)
    a.obsm['X_eval'] = emb
    log(f'START {identity} cells={len(obs)} dimensions={emb.shape[1]}')
    # scIB graph LISI uses a 15-neighbor graph and 90 shortest-path neighbors.
    graph = None
    for key in required:
        if key in row:
            continue
        log(f'METRIC {identity} {key}')
        if key in ('iLISI', 'cLISI'):
            if graph is None:
                graph = sc.pp.neighbors(a, n_neighbors=15, use_rep='X_eval', random_state=0, copy=True)
            fn, label = (ilisi_graph, batch_key) if key == 'iLISI' else (clisi_graph, label_key)
            value = fn(graph, label, 'knn', k0=90, n_cores=1, scale=True)
        elif key == 'ASW_batch':
            value = silhouette_batch(a, batch_key, label_key, 'X_eval', verbose=False)
        elif key == 'ASW_celltype':
            value = silhouette(a, label_key, 'X_eval')
        elif key == 'isolated_F1':
            sc.pp.neighbors(a, use_rep='X_eval', n_neighbors=90, random_state=123)
            value = isolated_labels_f1(a, label_key, batch_key, 'X_eval', verbose=False)
        else:
            value = isolated_labels_asw(a, label_key, batch_key, 'X_eval', verbose=False)
        value = float(value)
        if not np.isfinite(value):
            raise ValueError(f'Non-finite metric: {identity} {key}={value}')
        row[key] = value
        write_json(checkpoint, row)
        log(f'SAVED {identity} {key}={value:.8f}')
    return row


def write_legend(path):
    atomic_csv(pd.DataFrame({
        'metric': METRICS,
        'direction': ['higher'] * 6,
        'scale': ['0-1'] * 6,
        'note': [
            'scIB scaled graph iLISI; higher batch mixing',
            'scIB scaled graph cLISI; higher cell-type preservation; not raw LISI',
            'scIB scaled batch ASW; higher batch mixing within cell types',
            'scIB scaled cell-type ASW; higher biological separation',
            'scIB isolated-label F1; pancreas only',
            'scIB scaled isolated-label ASW; pancreas only',
        ],
    }), path)
