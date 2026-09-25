#!/usr/bin/env python3
"""Read-only verification of packaged source hashes, table references and file manifest."""
import argparse
import ast
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(8*1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--json-output', type=Path)
    args = p.parse_args()
    failures = []
    sources = json.loads((REPO/'validation/experiment_source_manifest.json').read_text())
    for row in sources:
        path = REPO / row['packaged']
        if not path.is_file() or sha(path) != row['sha256']:
            failures.append('Source hash mismatch: '+row['packaged'])
    files = json.loads((REPO/'validation/file_manifest.json').read_text())
    for row in files:
        path = REPO/row['path']
        if not path.is_file() or path.stat().st_size != row['bytes'] or sha(path)!=row['sha256']:
            failures.append('File manifest mismatch: '+row['path'])
    catalog = json.loads((REPO/'tables/catalog.json').read_text())
    for table in catalog:
        for path in table['csv_files']+[table['readable_table']]+table.get('additional_csv_files',[]):
            if not (REPO/path).is_file():
                failures.append('Missing evidence reference: '+path)
    py = list(REPO.rglob('*.py'))
    for path in py:
        try:
            ast.parse(path.read_text())
        except SyntaxError as exc:
            failures.append('Python syntax: '+str(path)+': '+str(exc))
    report=dict(status='failed' if failures else 'passed',source_records=len(sources),
                manifest_files=len(files),evidence_tables=len(catalog),python_sources=len(py),failures=failures)
    if args.json_output:
        args.json_output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    if failures:
        raise SystemExit(1)


if __name__=='__main__':
    main()
