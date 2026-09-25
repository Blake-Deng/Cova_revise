"""Assemble source tables and code; export aligned matrices for plotting only."""
from pathlib import Path
import hashlib
import json
import shutil
import xml.etree.ElementTree as ET
import zipfile
import anndata as ad
import pandas as pd
import numpy as np

WORK = Path(__file__).resolve().parents[1]
REPO = WORK.parent
BASE = REPO.parent
PACK = WORK / 'Cova_revision_review_pack_20260907'
BUILD = WORK / '.review_pack_build'
C1 = WORK / 'reviewer_1a_state_of_art'
C2 = WORK / 'reviewer_2_l2_ablation'
FOLDERS = ['01_method_comparison','02_L2_ablation','03_method_clarity','04_weight_guidance','05_reference_RAG']
for folder in FOLDERS:
    for sub in ['code','tables','figures']:
        (PACK / folder / sub).mkdir(parents=True, exist_ok=True)
(PACK / 'provenance').mkdir(exist_ok=True)
(PACK / 'code').mkdir(exist_ok=True)
(BUILD / 'umap_inputs').mkdir(parents=True, exist_ok=True)
manifest = []


def copy(source, destination):
    source, destination = Path(source), PACK / destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    manifest.append({'source': str(source.relative_to(BASE)),
                     'pack_file': str(destination.relative_to(PACK)),
                     'bytes': source.stat().st_size,
                     'sha256': hashlib.sha256(source.read_bytes()).hexdigest()})


sources = {
    '01_method_comparison': [
        C1/'results/pancreas_metric_summary.csv', C1/'pbmc/results/pbmc_metric_summary.csv',
        C1/'results/metric_legend.csv', C1/'celltype_analysis/per_celltype_metrics.csv',
        C1/'celltype_analysis/rare_specific_metrics.csv', C1/'celltype_analysis/celltype_profile.csv',
        C1/'celltype_analysis/celltype_batch_counts.csv', C1/'pbmc/results/protocol.json'],
    '02_L2_ablation': [C2/'results/ablation_metrics.csv', C2/'results/metric_legend.csv',
        C2/'analysis/l2_factorial_effects.csv', C2/'analysis/l2_effect_summary.csv'],
    '04_weight_guidance': [REPO/'reproduction/comparison/cova_weight_curve_comparison.csv'],
    '05_reference_RAG': [REPO/'reproduction/comparison/figure5_cluster_count_comparison.csv'],
}
for folder, paths in sources.items():
    for p in paths:
        copy(p, f'{folder}/tables/{p.name}')
for folder, origin in zip(FOLDERS, [C1,C2,WORK/'reviewer_3_method_clarity',WORK/'reviewer_4_weight_guidance',WORK/'reviewer_5_rag_scope']):
    for p in origin.iterdir():
        if p.suffix in ['.R','.py','.sh']:
            copy(p, f'{folder}/code/{p.name}')
for p in WORK.glob('evaluation*.*'):
    copy(p, f'code/original_evaluation/{p.name}')
for p in (REPO/'src').iterdir():
    if p.suffix in ['.R','.py']:
        copy(p, f'code/author_original/{p.name}')
copy(REPO/'cova.R', 'code/author_original/cova.R')
for p in Path(__file__).parent.iterdir():
    if p.suffix in ['.py','.R','.sh']:
        copy(p, f'code/{p.name}')
copy(BASE/'Bioinformatics BIOINF20261478  Major Revision.pdf', 'provenance/official_major_revision.pdf')
copy(BASE/'revision/Cova_Major_Revision_.docx', 'provenance/discussion_plan.docx')
with zipfile.ZipFile(BASE/'revision/Cova_Major_Revision_.docx') as archive:
    tree = ET.fromstring(archive.read('word/document.xml'))
    ns = {'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
    lines = [''.join(p.itertext()) for p in tree.findall('.//w:p', ns)]
    (PACK/'provenance/discussion_plan.txt').write_text('\n'.join(lines))
for p in [WORK/'EVALUATION_REPAIR_20260907.md', C1/'REMAINING_EXPERIMENTS.md']:
    copy(p, f'provenance/{p.name}')

# Freeze actual result scope, rather than implying that all analyses used one protocol.
pbmc = pd.read_csv(C1/'pbmc/results/pbmc_metric_summary.csv')
pan = pd.read_csv(C1/'results/pancreas_metric_summary.csv')
pbmc['dataset'], pan['dataset'] = 'PBMC', 'pancreas'
combined = pd.concat([pbmc, pan], ignore_index=True)
combined.method = combined.method.replace({'scVI':'scvi'})
combined.to_csv(PACK/'01_method_comparison/tables/combined_metrics.csv', index=False)
abl = pd.read_csv(C2/'results/ablation_metrics.csv')
abl[(abl.preL2==1)&(abl.postL2==1)].to_csv(PACK/'04_weight_guidance/tables/full_L2_three_weights.csv', index=False)
profile = pd.read_csv(C1/'celltype_analysis/celltype_profile.csv')
assert len(combined)==14 and len(abl)==24 and len(profile)==14
assert np.isfinite(combined[['iLISI','cLISI','ASW_batch','ASW_celltype']]).all().all()

protocol = []
for _, row in combined.iterrows():
    is_r = row.method in ['cca','rpca','harmony','mnn','cova']
    protocol.append(dict(dataset=row.dataset, method=row.method, cells=row.cells,
        metric_dimensions=row.dimensions, UMAP_dimensions=30,
        input_genes=('original Seurat 2000 HVGs' if row.dataset=='PBMC' else
                     'Seurat-selected 2000 HVGs' if is_r else 'all 19093 input genes'),
        cova_weight=(0.5 if row.dataset=='PBMC' else 0.1) if row.method=='cova' else '',
        caveat='method-specific preprocessing; pancreas gene set and dimensions are not matched'))
pd.DataFrame(protocol).to_csv(PACK/'01_method_comparison/tables/protocol_by_method.csv', index=False)

jobs = []
for dataset in ['PBMC','pancreas']:
    if dataset=='PBMC':
        meta = pd.read_csv(C1/'pbmc/input/metadata.csv', index_col='cell')
    else:
        a = ad.read_h5ad(C1/'downloads/human_pancreas_norm_complexBatch.h5ad', backed='r')
        meta = a.obs[['tech','celltype']].rename(columns={'tech':'Method','celltype':'CellType'}).copy()
        a.file.close()
    meta.rename_axis('cell').to_csv(PACK/f'01_method_comparison/tables/{dataset}_metadata.csv')
    for method in ['cca','rpca','harmony','mnn','cova','scvi','scanorama']:
        if dataset=='pancreas' and method in ['scvi','scanorama']:
            name, key = ('scvi_pancreas.h5ad','X_scVI') if method=='scvi' else ('scanorama_pancreas.h5ad','X_scanorama')
            source = C1/'results'/name
            a = ad.read_h5ad(source, backed='r')
            frame = pd.DataFrame(a.obsm[key], index=a.obs_names)
            a.file.close()
        else:
            if dataset=='pancreas': source=C1/f'results/{method}_embedding.csv'
            elif method in ['scvi','scanorama']: source=C1/f'pbmc/results/{method}_embedding.csv'
            elif method=='cova': source=C2/'results/PBMC_pre1_post1_w05.emb.csv'
            else: source=C1/f'pbmc/input/{method}_embedding.csv'
            frame = pd.read_csv(source, index_col=0)
        assert frame.index.is_unique and set(frame.index)==set(meta.index), (dataset,method)
        frame = frame.loc[meta.index].iloc[:,:30]
        assert np.isfinite(frame.to_numpy()).all() and frame.shape[1]==30
        target = BUILD/f'umap_inputs/{dataset}_{method}.csv'
        frame.rename_axis('cell').to_csv(target)
        jobs.append({'dataset':dataset,'method':method,'input':str(target),
                     'output':str(PACK/f'01_method_comparison/tables/UMAP_{dataset}_{method}.csv')})
        manifest.append({'source':str(source.relative_to(BASE)), 'pack_file':f'UMAP input {dataset}/{method} (external)',
                         'bytes':source.stat().st_size, 'sha256':hashlib.sha256(source.read_bytes()).hexdigest()})
pd.DataFrame(jobs).to_csv(BUILD/'umap_jobs.csv', index=False)
pd.DataFrame(manifest).to_csv(PACK/'provenance/source_manifest.csv', index=False)
print('PREPARED', PACK, len(jobs), 'UMAP inputs', flush=True)
