#!/usr/bin/env python3
"""Evaluate all 126 saved representations with the original four metric functions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workspace', required=True, type=Path)
    p.add_argument('--rscript', default=os.environ.get('COVA_RSCRIPT', 'Rscript'))
    p.add_argument('--jobs', type=int, default=2)
    p.add_argument('--manifest-only', action='store_true')
    p.add_argument('--only', help='One exact job ID for a focused replay')
    args = p.parse_args()
    if args.jobs < 1:
        p.error('--jobs must be positive')
    root = args.workspace.resolve()
    review = root / 'Cova-main/reviewer_work'
    out = root / 'final_original_metrics'
    for part in ['jobs', 'results', 'logs']:
        (out / part).mkdir(parents=True, exist_ok=True)
    evaluator = REPO / 'code/evaluate_original_metrics.R'
    evaluator_hash = sha(evaluator) + sha(REPO / 'code/original_evaluateMethod.R')
    jobs = []

    def add(id, emb, meta, cells, dims, subset='all', batch='Method', ctype='CellType'):
        if args.only and args.only != id:
            return
        assert emb.is_file() and meta.is_file(), (emb, meta)
        job = dict(id=id, embedding=str(emb), metadata=str(meta), cells=cells, dimensions=dims,
                   subset=subset, batch_column=batch, type_column=ctype,
                   embedding_sha256=sha(emb), metadata_sha256=sha(meta), evaluator_sha256=evaluator_hash)
        job['provenance'] = hashlib.sha256(json.dumps(job, sort_keys=True).encode()).hexdigest()
        jobs.append(job)

    for row in rows(REPO / 'tables/numeric/l2_all_88_embeddings.csv'):
        w = round(float(row['weight']), 1)
        origin = 'reviewer_2_l2_ablation' if w in (.1, .5, 1.) else 'reviewer_2_l2_ablation_extra' if w in (.3, .7) else 'reviewer_2_l2_sweep_11'
        add(row['method'], review / origin / 'results' / (row['method'] + '.emb.csv'),
            review / 'reviewer_2_l2_sweep_11/results/metadata' / (row['dataset'] + '_metadata.csv'),
            int(row['cells']), int(row['dimensions']))
    pb = review / 'reviewer_1a_state_of_art/pbmc'
    for method in ['cca', 'rpca', 'harmony', 'mnn', 'scvi', 'scanorama']:
        add('PBMC_' + method, pb / ('input' if method in ['cca', 'rpca', 'harmony', 'mnn'] else 'results') / (method + '_embedding.csv'),
            pb / 'input/metadata.csv', 10434, 30)
    for scenario in ['full', 'controlled']:
        inp = review / 'reviewer_1b_matched_overlap/full' / scenario / 'input'
        for row in rows(REPO / ('tables/numeric/pancreas_' + scenario + '_8_methods.csv')):
            for subset in ['all', 'shared']:
                add('pancreas_' + scenario + '_' + row['method'] + '_' + subset,
                    inp.parent / 'methods' / row['method'] / 'embedding.csv', inp / 'metadata.csv',
                    int(row['cells']), 50, subset, 'tech', 'celltype')
    assert len(jobs) == (1 if args.only else 126), 'Unknown job ID or incomplete experiment grid'
    for job in jobs:
        (out / 'jobs' / (job['id'] + '.json')).write_text(json.dumps(job, indent=2) + '\n')
    (out / ('input_manifest_subset.json' if args.only else 'input_manifest.json')).write_text(json.dumps(jobs, indent=2) + '\n')
    if args.manifest_only:
        print('Prepared and hash-checked', len(jobs), 'jobs')
        return
    env = dict(os.environ, OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', LC_ALL='C', LANG='C')

    def run(job):
        target = out / 'results' / (job['id'] + '.json')
        if target.exists():
            assert json.loads(target.read_text())['provenance'] == job['provenance'], 'Stale result: ' + job['id']
            return
        temporary = target.with_suffix('.tmp.json')
        with (out / 'logs' / (job['id'] + '.log')).open('w') as log:
            subprocess.run([args.rscript, str(evaluator), str(out / 'jobs' / (job['id'] + '.json')), str(temporary)],
                           env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        result = json.loads(temporary.read_text())
        result.update(id=job['id'], provenance=job['provenance'])
        assert sha(Path(job['embedding'])) == job['embedding_sha256']
        assert sha(Path(job['metadata'])) == job['metadata_sha256']
        temporary.write_text(json.dumps(result, indent=2) + '\n')
        temporary.replace(target)
        print('COMPLETE', job['id'], flush=True)

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for future in [pool.submit(run, job) for job in jobs]:
            future.result()
    (out / ('subset_status.json' if args.only else 'status.json')).write_text(json.dumps(dict(status='complete', jobs=len(jobs))))


if __name__ == '__main__':
    main()
