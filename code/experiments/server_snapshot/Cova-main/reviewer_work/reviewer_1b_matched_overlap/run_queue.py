"""Bounded, resumable method/evaluation queue for the two pancreas scenarios."""
from pathlib import Path
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time
import threading
import pandas as pd

ROOT = Path(__file__).resolve().parent
METHODS = ['cova', 'scanorama', 'scvi', 'pca', 'harmony', 'mnn', 'rpca', 'cca']
SCENARIOS = ['full', 'controlled']
LOG_LOCK = threading.Lock()


def log(text):
    with LOG_LOCK:
        print(datetime.now().isoformat(timespec='seconds'), text, flush=True)


def write_json(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2))
    temporary.replace(path)


def execute(command, logfile, env=None):
    with logfile.open('a') as stream:
        stream.write('\nSTART '+datetime.now().isoformat()+'\n'); stream.flush()
        result = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, cwd=ROOT, env=env)
    if result.returncode:
        raise RuntimeError(f'Exit {result.returncode}: {logfile}')


def job(mode, scenario, method):
    base = ROOT / mode / scenario
    inp, out = base / 'input', base / 'methods' / method
    out.mkdir(parents=True, exist_ok=True)
    log(f'START {mode}/{scenario}/{method}')
    handoff = ROOT / mode / 'worker_handoff.json'
    if handoff.exists():
        record = json.loads(handoff.read_text()).get('workers', {}).get(f'{scenario}/{method}')
        if record:
            log(f'ADOPT {scenario}/{method} existing {record["stage"]} pid={record["pid"]}')
            stat = Path('/proc') / str(record['pid']) / 'stat'
            while stat.exists():
                try:
                    fields = stat.read_text().split(') ', 1)[1].split()
                    if fields[0] == 'Z' or fields[19] != record['start_ticks']:
                        break
                except FileNotFoundError:
                    break
                time.sleep(3)
            log(f'ADOPT_FINISHED {scenario}/{method}; verifying saved outputs')
    environment = None
    if method in ['scvi', 'scanorama']:
        command = [sys.executable, str(ROOT / 'run_python_method.py'), '--input', str(inp),
                   '--output', str(out), '--method', method, '--epochs', '2' if mode == 'smoke' else '200']
        if method == 'scvi':
            command[0] = '/home/toolkit/tools/saw-8.2.2/anaconda_3.10/bin/python'
            environment = dict(os.environ)
            environment['LD_LIBRARY_PATH'] = '/home/toolkit/tools/saw-8.2.2/anaconda_3.10/lib'
            environment['PYTHONPATH'] = ''
    else:
        command = ['/home/toolkit/local/bin/Rscript', str(ROOT / 'run_r_method.R'),
                   '--input', str(inp), '--output', str(out), '--method', method,
                   '--dims', '50', '--seed', '123', '--weight', '0.1']
    execute(command, out / 'run.log', environment)
    log(f'EMBEDDING_DONE {mode}/{scenario}/{method}; evaluating')
    execute([sys.executable, str(ROOT / 'evaluate_method.py'), '--input', str(inp),
             '--output', str(out), '--method', method], out / 'evaluation.log')
    log(f'COMPLETE {mode}/{scenario}/{method}')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--mode', required=True, choices=['smoke', 'full'])
    p.add_argument('--jobs', type=int, default=3)
    args = p.parse_args()
    mode_dir = ROOT / args.mode
    mode_dir.mkdir(exist_ok=True)
    with (mode_dir / 'queue.lock').open('w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            log('Another queue is active'); return
        if args.mode == 'full':
            assert (ROOT / 'smoke/complete.json').exists(), 'Full queue requires successful smoke'
        execute([sys.executable, str(ROOT / 'prepare_data.py'), '--mode', args.mode], mode_dir / 'prepare.log')
        pending = [(scenario, method) for scenario in SCENARIOS for method in METHODS]
        state = {'mode': args.mode, 'pid': os.getpid(), 'started': datetime.now().isoformat(),
                 'total': len(pending), 'concurrency': args.jobs,
                 'complete': [], 'failed': [], 'state': 'running'}
        write_json(mode_dir / 'status.json', state)
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futures = {pool.submit(job, args.mode, *item): item for item in pending}
            for future in as_completed(futures):
                item = '/'.join(futures[future])
                try:
                    future.result(); state['complete'].append(item)
                except Exception as exc:
                    state['failed'].append({'job': item, 'error': str(exc)})
                    log(f'FAILED {item}: {exc}')
                write_json(mode_dir / 'status.json', state)
        if state['failed']:
            state['state'] = 'failed'; write_json(mode_dir / 'status.json', state)
            raise SystemExit(1)
        aggregate, populations = [], []
        for scenario, method in pending:
            out = mode_dir / scenario / 'methods' / method
            assert (out / 'evaluation_complete.json').exists()
            scores = json.loads((out / 'metrics.json').read_text())
            row = {k: v for k, v in scores.items() if not isinstance(v, (list, dict))}
            row.update(scenario=scenario, method=method)
            aggregate.append(row)
            pertype = pd.read_csv(out / 'per_celltype_metrics.csv')
            pertype['scenario'] = scenario; pertype['method'] = method
            populations.append(pertype)
        assert len(aggregate) == 16
        pd.DataFrame(aggregate).to_csv(mode_dir / 'aggregate_metrics.csv', index=False)
        pd.concat(populations, ignore_index=True).to_csv(mode_dir / 'per_celltype_metrics.csv', index=False)
        state['state'] = 'complete'; state['finished'] = datetime.now().isoformat()
        state['protocol_sha256'] = hashlib.sha256((ROOT / 'PROTOCOL.md').read_bytes()).hexdigest()
        write_json(mode_dir / 'status.json', state)
        write_json(mode_dir / 'complete.json', state)
        log('ALL_METHODS_AND_EVALUATIONS_COMPLETE')


if __name__ == '__main__':
    main()
