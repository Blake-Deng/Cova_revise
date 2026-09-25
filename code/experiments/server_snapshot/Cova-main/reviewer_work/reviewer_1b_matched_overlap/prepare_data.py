"""Freeze matched input genes/cells and prospective population-removal rules."""
from pathlib import Path
import argparse
import hashlib
import json
import anndata as ad
import numpy as np
import pandas as pd
from scipy import io, sparse

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / 'reviewer_1a_state_of_art/downloads/human_pancreas_norm_complexBatch.h5ad'
RULES = {'acinar': ['celseq'], 'delta': ['celseq2'],
         'gamma': ['celseq2', 'inDrop1', 'inDrop2', 'inDrop3', 'inDrop4']}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['smoke', 'full'], required=True)
    args = parser.parse_args()
    genes = (ROOT / 'data/genes.txt').read_text().splitlines()
    assert len(genes) == len(set(genes)) == 2000
    source_hash = sha(SOURCE)
    a = ad.read_h5ad(SOURCE)
    assert a.obs_names.is_unique and a.var_names.is_unique
    assert set(genes).issubset(a.var_names)
    counts = sparse.csr_matrix(a.layers['counts'], dtype=np.float64)
    assert np.isfinite(counts.data).all() and (counts.data >= 0).all()
    audit = []
    for batch in sorted(a.obs.tech.unique()):
        values = counts[a.obs.tech.to_numpy() == batch].data
        audit.append({'tech': str(batch), 'positive_entries': len(values),
                      'fraction_noninteger_gt_1e_3': float(np.mean(abs(values-values.round()) > .001))})
    pd.DataFrame(audit).to_csv(ROOT / 'data/count_layer_audit.csv', index=False)
    counts = counts[:, a.var_names.get_indexer(genes)].tocsr()
    metadata = a.obs[['tech', 'celltype']].astype(str).copy()
    metadata.index.name = 'cell'
    for scenario in ['full', 'controlled']:
        out = ROOT / args.mode / scenario / 'input'
        out.mkdir(parents=True, exist_ok=True)
        keep = np.ones(a.n_obs, dtype=bool)
        if scenario == 'controlled':
            for label, batches in RULES.items():
                keep &= ~((metadata.celltype == label) & ~metadata.tech.isin(batches)).to_numpy()
        selected = metadata.loc[keep].copy()
        if args.mode == 'smoke':
            rng = np.random.default_rng(123)
            selected_cells = []
            for _, part in selected.groupby(['tech', 'celltype'], sort=True):
                take = min(len(part), 35)
                selected_cells.extend(rng.choice(part.index.to_numpy(), take, replace=False))
            chosen = set(selected_cells)
            # Every local 50-PC fit requires enough cells, independent of cell-type composition.
            for _, part in selected.groupby('tech', sort=True):
                present = [c for c in part.index if c in chosen]
                if len(present) < 120:
                    remaining = [c for c in part.index if c not in chosen]
                    chosen.update(rng.choice(remaining, 120-len(present), replace=False))
            selected = selected.loc[selected.index.isin(chosen)]
        assert selected.groupby('tech').size().min() > 100
        positions = metadata.index.get_indexer(selected.index)
        x = counts[positions].tocsr()
        assert np.all(np.asarray(x.sum(axis=1)).ravel() > 0)
        profile = pd.crosstab(selected.celltype, selected.tech)
        profile.to_csv(out / 'celltype_batch_counts.csv')
        if scenario == 'controlled':
            assert (profile.loc[['acinar', 'delta']].gt(0).sum(axis=1) == 1).all()
            assert profile.loc['gamma'].gt(0).sum() == 5
        spec = {'mode': args.mode, 'scenario': scenario, 'seed': 123, 'dimensions': 50,
                'cells': len(selected), 'genes': len(genes), 'source_sha256': source_hash,
                'genes_sha256': sha(ROOT / 'data/genes.txt'), 'rules': RULES if scenario == 'controlled' else {},
                'input_note': 'Supplied counts layer retained without rounding. Some technologies have fractional values; not verified raw integer counts.',
                'normalization': 'log1p(10000 * supplied_count / selected_gene_library_size)'}
        marker = out / 'complete.json'
        if marker.exists():
            old = json.loads(marker.read_text())
            assert all(old[k] == v for k, v in spec.items()), 'Input specification changed'
            for name, digest in old['files'].items():
                assert sha(out / name) == digest
            print('INPUT_VERIFIED', args.mode, scenario, len(selected), flush=True)
            continue
        io.mmwrite(str(out / 'counts.mtx'), x)
        selected.reset_index().to_csv(out / 'metadata.csv', index=False)
        (out / 'cells.txt').write_text('\n'.join(selected.index) + '\n')
        (out / 'genes.txt').write_text('\n'.join(genes) + '\n')
        subset = ad.AnnData(x.astype(np.float32), obs=selected,
                           var=pd.DataFrame(index=pd.Index(genes, name='gene')))
        subset.layers['counts'] = subset.X.copy()
        size = np.asarray(subset.X.sum(axis=1)).ravel()
        subset.X = sparse.diags(10000 / size) @ subset.X
        subset.X.data = np.log1p(subset.X.data)
        subset.X = subset.X.tocsr()
        subset.write_h5ad(out / 'input.h5ad', compression='gzip')
        spec['files'] = {name: sha(out / name) for name in
                         ['counts.mtx', 'cells.txt', 'genes.txt', 'metadata.csv', 'input.h5ad']}
        marker.write_text(json.dumps(spec, indent=2))
        print('INPUT_COMPLETE', args.mode, scenario, x.shape, flush=True)


if __name__ == '__main__':
    main()
