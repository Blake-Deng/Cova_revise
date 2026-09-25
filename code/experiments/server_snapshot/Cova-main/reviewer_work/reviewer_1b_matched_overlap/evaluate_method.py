"""Evaluate matched pancreas embeddings, with content-bound restart checkpoints."""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import anndata as ad
import numpy as np
import pandas as pd
import scanpy as sc
from scib.metrics import ilisi_graph, silhouette_batch
from scib.metrics.clustering import get_resolutions
from sklearn.metrics import silhouette_samples
from sklearn.neighbors import NearestNeighbors

from evaluation_common import METRICS, atomic_csv, evaluate_embedding, log, write_json


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def validate_scores(frame, celltypes):
    if frame.celltype.duplicated().any() or set(frame.celltype) != set(celltypes):
        raise ValueError('Per-cell-type output has missing or duplicate populations')
    for name in ('F1', 'ASW_scaled', 'cross_type_neighbor_fraction'):
        values = frame[name].to_numpy(dtype=float)
        if not np.isfinite(values).all() or ((values < -1e-8) | (values > 1 + 1e-8)).any():
            raise ValueError(f'Invalid per-cell-type metric: {name}')
    if not np.isfinite(frame.best_resolution.to_numpy(dtype=float)).all():
        raise ValueError('Missing best Leiden resolution')


def shared_mixing(embedding, metadata, counts, checkpoint, identity):
    shared_types = counts.index[counts.gt(0).all(axis=1)].tolist()
    keep = metadata.celltype.isin(shared_types).to_numpy()
    result = dict(identity, shared_celltypes=shared_types, shared_cells=int(keep.sum()))
    # Graph LISI uses 90 shortest-path neighbors, so smaller subsets are not evaluated.
    if keep.sum() <= 90 or len(shared_types) == 0 or metadata.tech.nunique() < 2:
        result.update(shared_iLISI=None, shared_ASW_batch=None,
                      shared_status='not_applicable',
                      shared_reason='Requires shared populations, more than 90 cells and at least two batches')
        write_json(checkpoint, result)
        return result
    if checkpoint.exists():
        previous = read_json(checkpoint)
        if previous.get('evaluation_id') != identity['evaluation_id']:
            raise ValueError('Shared-population checkpoint identity mismatch')
        result.update(previous)
    obs = metadata.loc[keep].copy()
    for key in ('tech', 'celltype'):
        obs[key] = obs[key].astype('category').cat.remove_unused_categories()
    matrix = ad.AnnData(np.zeros((len(obs), 1), dtype=np.float32), obs=obs)
    matrix.obsm['X_eval'] = embedding[keep]
    for metric in ('shared_iLISI', 'shared_ASW_batch'):
        if metric in result:
            continue
        log(f'METRIC {identity["method"]} {metric} cells={len(obs)}')
        if metric == 'shared_iLISI':
            graph = sc.pp.neighbors(matrix, n_neighbors=15, use_rep='X_eval', random_state=0, copy=True)
            value = ilisi_graph(graph, 'tech', 'knn', k0=90, n_cores=1, scale=True)
        else:
            value = silhouette_batch(matrix, 'tech', 'celltype', 'X_eval', verbose=False)
        value = float(value)
        if not np.isfinite(value):
            raise ValueError(f'Non-finite shared-population metric: {metric}')
        result[metric] = value
        write_json(checkpoint, result)
    result['shared_status'] = 'complete'
    write_json(checkpoint, result)
    return result


def per_celltype(embedding, metadata, profile, cache, method):
    result_file = cache / 'per_celltype_metrics.csv'
    if result_file.exists():
        saved = pd.read_csv(result_file, dtype={'celltype': str})
        validate_scores(saved, profile.index)
        return saved
    matrix = ad.AnnData(np.zeros((len(metadata), 1), dtype=np.float32), obs=metadata.copy())
    matrix.obsm['X_eval'] = embedding
    scores = profile.copy()
    scores['F1'] = -1.0
    scores['best_resolution'] = np.nan
    graph_ready = False
    for resolution in get_resolutions(n=10, max=2):
        checkpoint = cache / f'clusters_{resolution}.csv'
        if checkpoint.exists():
            clusters = pd.read_csv(checkpoint, dtype=str).set_index('cell')
            if clusters.index.has_duplicates or set(clusters.index) != set(metadata.index):
                raise ValueError('Cluster checkpoint cell IDs mismatch')
            clusters = clusters.loc[metadata.index, 'cluster']
            if clusters.isna().any():
                raise ValueError('Cluster checkpoint contains missing labels')
        else:
            if not graph_ready:
                sc.pp.neighbors(matrix, use_rep='X_eval', n_neighbors=90, random_state=123)
                graph_ready = True
            log(f'CLUSTER {method} resolution={resolution}')
            sc.tl.leiden(matrix, resolution=resolution, key_added='cluster', random_state=0)
            clusters = matrix.obs.cluster.astype(str)
            atomic_csv(pd.DataFrame({'cell': metadata.index, 'cluster': clusters.to_numpy()}), checkpoint)
        table = pd.crosstab(metadata.celltype, clusters).reindex(scores.index, fill_value=0)
        f1 = (2 * table / (table.sum(axis=0).to_numpy()[None, :] + scores.cells.to_numpy()[:, None])).max(axis=1)
        improved = f1 > scores.F1
        scores.loc[improved, 'best_resolution'] = float(resolution)
        scores['F1'] = np.maximum(scores.F1, f1)
    per_cell_file = cache / 'cell_neighborhood_and_asw.csv'
    if per_cell_file.exists():
        per_cell = pd.read_csv(per_cell_file, dtype={'cell': str}).set_index('cell')
        if per_cell.index.has_duplicates or set(per_cell.index) != set(metadata.index):
            raise ValueError('Per-cell checkpoint cell IDs mismatch')
        per_cell = per_cell.loc[metadata.index]
    else:
        log(f'METRIC {method} per-cell ASW and cross-type neighbors')
        asw = (silhouette_samples(embedding, metadata.celltype) + 1) / 2
        neighbors = NearestNeighbors(n_neighbors=31, metric='euclidean', n_jobs=1).fit(embedding)
        indices = neighbors.kneighbors(embedding, return_distance=False)
        # Duplicate coordinates can displace self from the returned neighbors.
        # Remove self by row ID explicitly, then retain exactly 30 other cells.
        other = np.vstack([row[row != i][:30] for i, row in enumerate(indices)])
        if other.shape != (len(metadata), 30) or (other == np.arange(len(metadata))[:, None]).any():
            raise ValueError('Neighbor selection failed to exclude the query cell')
        labels = metadata.celltype.to_numpy()
        cross_type = (labels[other] != labels[:, None]).mean(axis=1)
        per_cell = pd.DataFrame({'ASW_scaled': asw, 'cross_type_neighbor_fraction': cross_type}, index=metadata.index)
        atomic_csv(per_cell.rename_axis('cell').reset_index(), per_cell_file)
    for key in ('ASW_scaled', 'cross_type_neighbor_fraction'):
        values = per_cell[key].to_numpy(dtype=float)
        if not np.isfinite(values).all() or ((values < -1e-8) | (values > 1 + 1e-8)).any():
            raise ValueError(f'Invalid per-cell checkpoint metric: {key}')
        scores[key] = per_cell[key].groupby(metadata.celltype, observed=True).mean()
    scores['method'] = method
    scores = scores.rename_axis('celltype').reset_index()
    validate_scores(scores, profile.index)
    atomic_csv(scores, result_file)
    return scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--method', required=True)
    args = parser.parse_args()
    source, output = args.input.resolve(), args.output.resolve()
    metadata_file, genes_file = source / 'metadata.csv', source / 'genes.txt'
    embedding_file = output / 'embedding.csv'
    files = {'embedding': embedding_file, 'metadata': metadata_file, 'genes': genes_file,
             'evaluator': Path(__file__).resolve(),
             'evaluation_common': Path(__file__).resolve().parent.parent / 'evaluation_common.py'}
    hashes = {name: sha256(path) for name, path in files.items()}
    identity = {'method': args.method, 'input_directory': str(source), 'sha256': hashes,
                'protocol': {'dimensions': 50, 'lisi_graph_neighbors': 15, 'lisi_k0': 90,
                             'leiden_graph_neighbors': 90, 'leiden_resolutions': list(get_resolutions(n=10, max=2)),
                             'cross_type_neighbors': 30, 'cross_type_metric': 'euclidean',
                             'cross_type_self_excluded': True, 'rare_fraction_threshold': 0.01}}
    identity['evaluation_id'] = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    completion = output / 'evaluation_complete.json'
    expected_outputs = ('metrics.json', 'per_celltype_metrics.csv', 'celltype_batch_counts.csv')
    if completion.exists():
        saved = read_json(completion)
        if saved.get('evaluation_id') == identity['evaluation_id']:
            expected = saved.get('output_sha256', {})
            if all((output / name).is_file() and sha256(output / name) == expected.get(name) for name in expected_outputs):
                log(f'SKIP complete evaluation {args.method} {source}')
                return
        completion.unlink()
        log('Previous evaluation marker invalidated; content-bound checkpoints will be checked')
    cache = output / '.evaluation_cache' / identity['evaluation_id']
    cache.mkdir(parents=True, exist_ok=True)
    write_json(cache / 'identity.json', identity)
    metadata = pd.read_csv(metadata_file, dtype=str)
    if not {'cell', 'tech', 'celltype'}.issubset(metadata.columns):
        raise ValueError('Metadata must contain cell, tech and celltype')
    metadata = metadata[['cell', 'tech', 'celltype']]
    if metadata.isna().any().any() or metadata.eq('').any().any() or metadata.cell.duplicated().any():
        raise ValueError('Metadata contains duplicate cell IDs or missing values')
    metadata = metadata.set_index('cell')
    genes = genes_file.read_text().splitlines()
    if len(genes) != 2000 or len(set(genes)) != len(genes) or any(not gene.strip() for gene in genes):
        raise ValueError('Expected exactly 2000 unique nonempty input genes')
    frame = pd.read_csv(embedding_file, dtype={'cell': str})
    if 'cell' not in frame or frame.cell.isna().any() or frame.cell.duplicated().any():
        raise ValueError('Embedding must have unique, nonmissing cell IDs in column cell')
    frame = frame.set_index('cell')
    if set(frame.index) != set(metadata.index):
        raise ValueError('Embedding cell IDs do not match the input metadata')
    embedding = frame.loc[metadata.index].to_numpy(dtype=float)
    if embedding.shape != (len(metadata), 50) or not np.isfinite(embedding).all():
        raise ValueError(f'Expected finite embedding with 50 dimensions; received {embedding.shape}')
    if len(metadata) <= 90 or not 1 < metadata.celltype.nunique() < len(metadata) or metadata.tech.nunique() < 2:
        raise ValueError('Evaluation requires more than 90 cells, at least two cell types and two batches')
    counts = pd.crosstab(metadata.celltype, metadata.tech)
    presence = counts.gt(0).sum(axis=1)
    profile = pd.DataFrame({'cells': counts.sum(axis=1), 'batches_present': presence})
    profile['total_batches'] = counts.shape[1]
    profile['fraction'] = profile.cells / len(metadata)
    profile['rare_below_1pct'] = profile.fraction < 0.01
    profile['batch_exclusive'] = presence == 1
    profile['shared_all_batches'] = presence == counts.shape[1]
    profile['partially_overlapping'] = (presence > 1) & (presence < counts.shape[1])
    profile['scib_isolated'] = presence == presence.min()
    profile['batches'] = [json.dumps(counts.columns[counts.loc[label].gt(0)].tolist()) for label in counts.index]
    metric_checkpoint = cache / 'all_metrics.json'
    if metric_checkpoint.exists() and read_json(metric_checkpoint).get('evaluation_id') != identity['evaluation_id']:
        raise ValueError('Metric checkpoint identity mismatch')
    metric_identity = {'method': args.method, 'evaluation_id': identity['evaluation_id']}
    metrics = evaluate_embedding(embedding, metadata, 'tech', 'celltype', metric_checkpoint, metric_identity, isolated=True)
    metrics.update(identity)
    for key in METRICS:
        if not np.isfinite(metrics[key]) or not -1e-8 <= metrics[key] <= 1 + 1e-8:
            raise ValueError(f'Invalid aggregate metric: {key}={metrics[key]}')
    shared = shared_mixing(embedding, metadata, counts, cache / 'shared_metrics.json', identity)
    if shared['shared_status'] == 'complete':
        for key in ('shared_iLISI', 'shared_ASW_batch'):
            if not np.isfinite(shared[key]) or not -1e-8 <= shared[key] <= 1 + 1e-8:
                raise ValueError(f'Invalid shared-population metric: {key}={shared[key]}')
    metrics.update({key: value for key, value in shared.items() if key.startswith('shared_')})
    scores = per_celltype(embedding, metadata, profile, cache, args.method)
    isolated = scores.loc[scores.scib_isolated.astype(str).str.lower().eq('true')]
    for column, aggregate in (('F1', 'isolated_F1'), ('ASW_scaled', 'isolated_ASW')):
        if not np.isclose(isolated[column].mean(), metrics[aggregate], atol=1e-7, rtol=0):
            raise ValueError(f'Per-type {column} does not reproduce scIB {aggregate}')
    if hashes != {name: sha256(path) for name, path in files.items()}:
        raise ValueError('Inputs or evaluation code changed during evaluation; results were not published')
    metrics['population_summary'] = {'celltypes': len(profile), 'batch_exclusive': int(profile.batch_exclusive.sum()),
                                     'shared_all_batches': int(profile.shared_all_batches.sum()),
                                     'partially_overlapping': int(profile.partially_overlapping.sum()),
                                     'rare_below_1pct': int(profile.rare_below_1pct.sum()),
                                     'scib_isolated_types': profile.index[profile.scib_isolated].tolist()}
    write_json(output / 'metrics.json', metrics)
    atomic_csv(scores, output / 'per_celltype_metrics.csv')
    atomic_csv(counts.rename_axis('celltype').reset_index(), output / 'celltype_batch_counts.csv')
    write_json(completion, dict(identity, status='complete', cells=len(metadata), dimensions=50,
                               celltypes=len(profile), finished_at=datetime.now(timezone.utc).isoformat(),
                               output_sha256={name: sha256(output / name) for name in expected_outputs},
                               validation={'finite_metrics': True, 'isolated_aggregate_agrees_with_per_type': True,
                                           'exact_cell_ID_set': True, 'self_neighbors_excluded': True}))
    log(f'COMPLETE evaluation {args.method} {source} cells={len(metadata)} celltypes={len(profile)}')


if __name__ == '__main__':
    main()
