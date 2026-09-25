#!/usr/bin/env python3
"""Explicit stages for fitting, historical population metrics, and final scoring.

Use --dry-run to inspect commands. All results go to an isolated workspace.
Historical scIB aggregate scores are intermediates, never final LISI/ASW tables.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workspace', type=Path, required=True)
    p.add_argument('--stage', choices=['pbmc-export', 'pbmc-methods', 'pancreas-smoke', 'pancreas-fit',
                                     'l2-fit', 'l2-population-metrics', 'final-score', 'all'], required=True)
    p.add_argument('--jobs', type=int, default=2)
    p.add_argument('--python', default=sys.executable, help='Python with Scanpy/scIB/Scanorama')
    p.add_argument('--scvi-python', default=os.environ.get('COVA_SCVI_PYTHON', sys.executable))
    p.add_argument('--rscript', default=os.environ.get('COVA_RSCRIPT', 'Rscript'))
    p.add_argument('--dry-run', action='store_true')
    args = p.parse_args()
    if args.jobs < 1:
        p.error('--jobs must be positive')
    root = args.workspace.resolve()
    if not (root / 'workspace_manifest.json').is_file():
        p.error('Run prepare_workspace.py first.')
    review = root / 'Cova-main/reviewer_work'
    env = dict(os.environ, COVA_RSCRIPT=args.rscript, COVA_SCVI_PYTHON=args.scvi_python,
               PYTHONPATH=str(review) + (os.pathsep + os.environ['PYTHONPATH'] if os.environ.get('PYTHONPATH') else ''),
               RETICULATE_PYTHON=os.environ.get('RETICULATE_PYTHON', args.python),
               OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
               NUMBA_NUM_THREADS='1', COVA_EVAL_THREADS='1', MPLBACKEND='Agg',
               LC_ALL='C', LANG='C')
    logs = root / 'release_logs'
    if not args.dry_run:
        logs.mkdir(exist_ok=True)

    def run(label, command):
        command = [str(x) for x in command]
        print(label + ': ' + ' '.join(shlex.quote(x) for x in command), flush=True)
        if not args.dry_run:
            with (logs / (label + '.log')).open('a') as out:
                subprocess.run(command, cwd=root, env=env, stdout=out, stderr=subprocess.STDOUT, check=True)

    def pool(jobs):
        with ThreadPoolExecutor(max_workers=args.jobs) as executor:
            futures = [executor.submit(run, label, command) for label, command in jobs]
            for f in futures:
                f.result()

    r1 = review / 'reviewer_1a_state_of_art'
    matched = review / 'reviewer_1b_matched_overlap'
    l2 = review / 'reviewer_2_l2_ablation'
    extra = review / 'reviewer_2_l2_ablation_extra'
    sweep = review / 'reviewer_2_l2_sweep_11'
    stages = (['pbmc-export', 'l2-fit', 'pbmc-methods', 'pancreas-smoke', 'pancreas-fit',
               'l2-population-metrics', 'final-score'] if args.stage == 'all' else [args.stage])
    for stage in stages:
        if stage == 'pbmc-export':
            run(stage, [args.rscript, r1 / 'export_pbmc_benchmark.R', r1])
        elif stage == 'pbmc-methods':
            run(stage, [args.python, r1 / 'run_pbmc_benchmark.py'])
        elif stage.startswith('pancreas-'):
            mode = 'smoke' if stage == 'pancreas-smoke' else 'full'
            run(stage, [args.python, matched / 'run_queue.py', '--mode', mode, '--jobs', args.jobs])
        elif stage == 'l2-fit':
            # These three archives jointly generate 3 + 2 + 6 weights.
            run('l2-original-three-weights', [args.rscript, l2 / 'run_l2_ablation.R', root])
            run('l2-extra-two-weights', [args.rscript, extra / 'run_extra.R', root, 'both'])
            for group in [l2, extra]:
                run('export-' + group.name, [args.rscript, l2 / 'export_embeddings.R', group])
            pool([(f'l2-six-weights-{dataset}-{pre}-{post}',
                   [args.rscript, sweep / 'run_weights.R', root, dataset, pre, post])
                  for dataset in ['PBMC', 'pancreas'] for pre in [0, 1] for post in [0, 1]])
        elif stage == 'l2-population-metrics':
            run('export-pbmc-labels', [args.rscript, l2 / 'export_pbmc_meta.R', root])
            run('l2-original-scib', [args.python, l2 / 'evaluate_l2_ablation.py'])
            # The sweep aggregator expects these two dataset-specific files.
            for dataset in ['pbmc', 'pancreas']:
                run('l2-extra-scib-' + dataset, [args.python, extra / 'evaluate_extra.py', dataset])
            run('l2-six-weights-scib', [args.python, sweep / 'evaluate_sweep.py', '--workers', args.jobs])
        elif stage == 'final-score':
            run(stage, [args.python, HERE / 'rescore_final.py', '--workspace', root,
                        '--rscript', args.rscript, '--jobs', args.jobs])
    if not args.dry_run:
        print('Requested stages completed. Final response values require final-score and build_final_tables.py.')


if __name__ == '__main__':
    main()
