#!/usr/bin/env python3
"""Stage the archived experiment sources in an isolated, configurable workspace."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def adapt(text, suffix):
    if suffix == '.R':
        # Nonexistent .libPaths entries are ignored by R; prefer R_LIBS_USER
        # on a new machine. Only Python/reference paths need substitution.
        for old in ['/home/toolkit/alt/bin/python3.11', '/home/toolkit/local_py311/bin/python3.11']:
            for quote in ['"', "'"]:
                text = text.replace(quote + old + quote, 'Sys.getenv("RETICULATE_PYTHON", "python3")')
        text = text.replace("'/home/toolkit/local_r453/lib64/R/library/pbmcref.SeuratData/azimuth'",
                            'Sys.getenv("COVA_PBMC_REFERENCE", system.file("azimuth", package="pbmcref.SeuratData"))')
        text = text.replace("'/home/database/data/atlas/HCL_2020_analysis/step02_go_out'",
                            'Sys.getenv("COVA_HCL_ATLAS")')
    elif suffix == '.py':
        replacements = {
            "'/home/toolkit/local/bin/Rscript'": "os.environ.get('COVA_RSCRIPT', 'Rscript')",
            "'/home/toolkit/tools/saw-8.2.2/anaconda_3.10/bin/python'": "os.environ.get('COVA_SCVI_PYTHON', sys.executable)",
            "'/home/toolkit/tools/saw-8.2.2/anaconda_3.10/lib'": "os.environ.get('COVA_SCVI_LD_LIBRARY_PATH', '')",
        }
        for old, new in replacements.items():
            if old in text:
                text = text.replace(old, new)
                if 'import sys\n' not in text and 'import sys,' not in text:
                    text = 'import sys\n' + text
    return text


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workspace', required=True, type=Path)
    p.add_argument('--input-root', type=Path, help='Root containing the six frozen inputs; symlinked after SHA-256 checks')
    p.add_argument('--copy-inputs', action='store_true', help='Copy large files instead of linking them')
    args = p.parse_args()
    dest = args.workspace.resolve()
    if dest == REPO or REPO in dest.parents:
        p.error('Choose an output workspace outside the release archive.')
    if dest.exists() and any(dest.iterdir()):
        p.error('Workspace must be empty; existing experiments are never overwritten.')
    inputs = json.loads((HERE / 'data/external_inputs.json').read_text())
    # Validate all supplied inputs before creating a partially linked workspace.
    if args.input_root:
        for row in inputs:
            source = args.input_root.resolve() / row['path']
            if not source.is_file() or source.stat().st_size != row['bytes'] or sha(source) != row['sha256']:
                raise RuntimeError('Frozen input missing or checksum mismatch: ' + str(source))
    dest.mkdir(parents=True, exist_ok=True)
    for source in sorted((HERE / 'server_snapshot').rglob('*')):
        target = dest / source.relative_to(HERE / 'server_snapshot')
        if source.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif source.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
    edits = []
    for path in sorted(dest.rglob('*')):
        if path.is_file() and path.suffix in {'.R', '.py'}:
            old = path.read_text()
            new = adapt(old, path.suffix)
            if new != old:
                path.write_text(new)
                edits.append(dict(file=str(path.relative_to(dest)), original_sha256=hashlib.sha256(old.encode()).hexdigest(),
                                  staged_sha256=sha(path), changes='interpreter/reference-path configuration only'))
    if args.input_root:
        for row in inputs:
            source = args.input_root.resolve() / row['path']
            target = dest / row['path']
            target.parent.mkdir(parents=True, exist_ok=True)
            if args.copy_inputs:
                shutil.copy2(source, target)
            else:
                target.symlink_to(source)
    review = dest / 'Cova-main/reviewer_work'
    for group in ['reviewer_1a_state_of_art', 'reviewer_2_l2_ablation',
                  'reviewer_2_l2_ablation_extra', 'reviewer_2_l2_sweep_11']:
        (review / group / 'results').mkdir(parents=True, exist_ok=True)
    (review / 'reviewer_1a_state_of_art/pbmc/results').mkdir(parents=True, exist_ok=True)
    (dest / 'workspace_manifest.json').write_text(json.dumps(dict(
        release=str(REPO), external_inputs_linked=bool(args.input_root), path_adaptations=edits,
        scientific_protocol='Unchanged archived fitting scripts; final scoring is a separate stage.'), indent=2) + '\n')
    print(json.dumps(dict(workspace=str(dest), path_adaptations=len(edits),
                          inputs_bound=len(inputs) if args.input_root else 0)))


if __name__ == '__main__':
    main()
