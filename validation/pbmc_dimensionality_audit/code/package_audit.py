"""Package the PBMC dimension audit without changing submitted scientific values."""
from pathlib import Path
import csv
import hashlib
import json
import re
import shutil
import sys
import zipfile

ROOT = Path.cwd()
WORK = ROOT / 'Cova-main/reviewer_work/pbmc_score_audit_20260922'
OUT = ROOT / 'draft/PBMC_score_audit_20260922'
REPO = ROOT / 'draft/Cova_GitHub_20260922_runtime'
REV = ROOT / 'Cova-main/reviewer_work/original_metrics_20260920'
REPRO = ROOT / 'Cova-main/reproduction'
sys.path.insert(0, str(ROOT / 'Cova-main/reviewer_work/build_editable_ppt/vendor'))
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment


def read_csv(p):
    with p.open(newline='') as f:
        return list(csv.DictReader(f))


def write_csv(p, rows):
    with p.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def load(p):
    return json.loads(p.read_text())


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def md_table(headers, rows):
    return '\n'.join(['| ' + ' | '.join(headers) + ' |',
                       '| ' + ' | '.join(['---'] * len(headers)) + ' |'] +
                      ['| ' + ' | '.join(map(str, row)) + ' |' for row in rows])


for sub in ['code', 'results', 'validation', 'tables', 'provenance']:
    (OUT / sub).mkdir(parents=True, exist_ok=True)
for sub in ['code', 'results', 'validation']:
    shutil.copytree(WORK / sub, OUT / sub, dirs_exist_ok=True)
for name in ['audit.log', 'cova_audit.log']:
    shutil.copy2(WORK / name, OUT / 'validation' / name)

display = {'cca': 'CCA', 'rpca': 'RPCA', 'harmony': 'Harmony', 'mnn': 'fastMNN'}
names = {'lisi_batch': 'LISI (batch)', 'lisi_celltype': 'LISI (cell type)',
         'asw_batch': 'ASW (batch)', 'asw_celltype': 'ASW (cell type)'}
keys = {'lisi_batch': 'iLISI', 'lisi_celltype': 'cLISI',
        'asw_batch': 'ASW_batch', 'asw_celltype': 'ASW_celltype'}
legacy = {(r['method'], r['metric']): r for r in
          read_csv(REPRO / 'comparison/figure2_3_metric_comparison.csv') if r['figure'] == 'Figure2A'}
checks = load(WORK / 'validation/input_identity.json')
allrows = []
summary = []
for check in checks:
    m = check['method']
    full = load(WORK / f'results/{m}_stored_full50.json')['metrics']
    first = load(WORK / f'results/{m}_stored_first30.json')['metrics']
    exported = load(WORK / f'results/{m}_exported_csv30.json')['metrics']
    current = load(REV / f'results/PBMC_{m}.json')
    assert check['same_cell_order'] and check['same_batch_labels'] and check['same_type_labels']
    assert check['max_abs_csv_vs_rds_first30'] < 1e-12
    for k in keys:
        old = legacy[m, k]
        assert abs(full[k] - float(old['reproduced'])) < 1e-12
        # The original figure truncated these positive values at its stated precision.
        unit = float(old['display_unit'])
        assert 0 <= full[k] - float(old['original']) < unit
        assert abs(first[k] - exported[k]) < 1e-12
        assert abs(exported[k] - current[keys[k]]) < 1e-12
        allrows.append(dict(method=display[m], metric=names[k],
            first_version_display=float(old['original']),
            saved_20260905_full50=float(old['reproduced']),
            audit_full50=full[k], audit_first30=first[k], audit_exported_csv30=exported[k],
            current_table_full_precision=current[keys[k]],
            change_30_minus_50=first[k]-full[k],
            replay50_minus_saved=full[k]-float(old['reproduced']),
            replay30_minus_current=exported[k]-current[keys[k]]))
    summary.append(dict(method=display[m],
        first_version_LISI_batch=float(legacy[m, 'lisi_batch']['original']),
        full50_LISI_batch=full['lisi_batch'], first30_LISI_batch=first['lisi_batch'],
        current_R1_display=f"{current['iLISI']:.3f}",
        stored_dimensions=50, original_code_evaluated_dimensions=50,
        revision_evaluated_dimensions=30, cells=10434, batches=9,
        reduction=check['reduction'], embedding_rds=check['rds_path'],
        revision_embedding_csv=check['current_csv_path'],
        metadata_csv=str(ROOT / 'Cova-main/reviewer_work/reviewer_1a_state_of_art/pbmc/input/metadata.csv'),
        cell_order_and_labels='identical',
        max_abs_coordinate_export_difference=check['max_abs_csv_vs_rds_first30'],
        cause='The same fitted embedding was evaluated in all 50 versus its first 30 dimensions.'))
write_csv(OUT / 'tables/D17_part2_PBMC_dimension_provenance.csv', summary)
write_csv(OUT / 'tables/D17_part3_PBMC_all_four_metrics.csv', allrows)

versions = load(WORK / 'validation/package_versions.json')
oldsession = (REPRO / 'provenance/step03_session_end.txt').read_text()
newsession = (REV / 'validation/R_sessionInfo.txt').read_text()
versionrows = []
for p, v in versions.items():
    before = re.search(r'\b' + re.escape(p) + r'_([^\s]+)', oldsession).group(1)
    after = re.search(r'\b' + re.escape(p) + r'_([^\s]+)', newsession).group(1)
    # R packageVersion normalizes the DESCRIPTION version 1.6-4 to 1.6.4.
    assert before.replace('-', '.') == after.replace('-', '.') == v.replace('-', '.')
    versionrows.append(dict(package=p, reproduction_20260905=before, revision_20260920=after, audit_20260922=v))
versionrows.insert(0, dict(package='R', reproduction_20260905='4.2.0',revision_20260920='4.2.0',audit_20260922='4.2.0'))
write_csv(OUT / 'tables/D17_part4_evaluation_environment.csv', versionrows)

cova = read_csv(WORK / 'results/cova_replay_scope.csv')
cova_scope = load(WORK / 'validation/cova_replay_scope.json')
assert cova_scope['exact_revision_metric_replay']
historical_cova_replay = load(WORK / 'results/saved_cova_w05.json')
aligned_cova_replay = load(WORK / 'results/revision_cova_w05_aligned.json')
for row in cova:
    assert abs(historical_cova_replay[row['metric']] - float(row['saved_20260905'])) < 1e-12
    assert abs(aligned_cova_replay[row['metric']] - float(row['current_20260920'])) < 1e-12
    row['metric'] = names[row['metric']]
    for k in list(row):
        if k != 'metric':
            row[k] = float(row[k])
write_csv(OUT / 'tables/Cova_replay_comparator.csv', cova)

sources = [
 REPRO/'rds/step02_allmethod_obj.rds', REPRO/'rds/step03_evaluate_all_list.rds',
 REPRO/'rds/step03_coval_result_list.rds', REPRO/'rds/step03_coval_map.rds',
 REPRO/'rds/step03_evaluate_coval_list.rds',
 ROOT/'Cova-main/src/step03_pbmcsca_coval.R',
 ROOT/'Cova-main/reviewer_work/reviewer_1a_state_of_art/export_pbmc_benchmark.R',
 ROOT/'Cova-main/reviewer_work/reviewer_1a_state_of_art/pbmc/input/metadata.csv',
 ROOT/'draft/response_letter_20260920_original_metrics/validation/packaged_replay_PBMC_cova.json',
 REV/'code/audit_release.py',
 ROOT/'Cova-main/reviewer_work/submission_minimal_20260920/code/package_code.py']
for m in display:
    sources.extend([ROOT/f'Cova-main/reviewer_work/reviewer_1a_state_of_art/pbmc/input/{m}_embedding.csv',
                    REV/f'jobs/PBMC_{m}.json',REV/f'results/PBMC_{m}.json'])
job = load(REV/'jobs/PBMC_pre1_post1_w05.json')
sources.extend([Path(job['embedding']),Path(job['metadata']),REV/'results/PBMC_pre1_post1_w05.json'])
manifest = [dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)) for p in sources]
(OUT/'validation/source_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
for p in [REPRO/'provenance/step02_executed.R',REPRO/'provenance/step03_executed.R',
          REPRO/'provenance/step02_session_end.txt',REPRO/'provenance/step03_session_end.txt',
          ROOT/'Cova-main/reviewer_work/reviewer_1a_state_of_art/export_pbmc_benchmark.R',
          ROOT/'Cova-main/src/step03_pbmcsca_coval.R']:
    shutil.copy2(p,OUT/'provenance'/p.name)
shutil.copy2(REV/'validation/R_sessionInfo.txt',OUT/'provenance/revision_20260920_R_sessionInfo.txt')
shutil.copy2(REV/'code/audit_release.py',OUT/'provenance/replay_comparator_audit_release.py')

table = md_table(['Method','First manuscript display','Same embedding, 50 dimensions','Same embedding, first 30 dimensions','Current R1 display'],
    [[r['method'],f"{r['first_version_LISI_batch']:.3f}",f"{r['full50_LISI_batch']:.9f}",
      f"{r['first30_LISI_batch']:.9f}",r['current_R1_display']] for r in summary])
max50 = max(abs(r['replay50_minus_saved']) for r in allrows)
max30 = max(abs(r['replay30_minus_current']) for r in allrows)
max_cova = max(abs(float(r['revision_minus_saved'])) for r in cova)
note = f'''## PBMC evaluation provenance: controlled audit dated 22 September 2026

The four saved baseline embeddings have 50 columns. The original step03 evaluator used their full width; the revision export used `emb[, 1:30]`. A controlled audit retained the same fitted coordinates, 10,434 cell IDs, cell order, batch labels (`Method`), cell-type labels (`CellType`), original evaluation function and environment, changing only the evaluated dimensions. The results explain the baseline score differences at the precision reported in the first manuscript and current Response Table R1.

{table}

These are evaluated dimensions, not a claim that every method was originally fitted in 30 dimensions. The source object is `Cova-main/reproduction/rds/step02_allmethod_obj.rds`, generated during the September 5 reproduction. Its reductions are `integrated.cca`, `integrated.rpca`, `harmony` and `integrated.mnn`. Revision CSVs are under `Cova-main/reviewer_work/reviewer_1a_state_of_art/pbmc/input/`. The maximum export discrepancy is below 5 × 10⁻¹⁴; all cell IDs and both label columns match.

All 16 baseline metric values were checked. Full-50 rescoring agrees with the saved September 5 scores to within {max50:.3g}; exported-30 rescoring agrees with the current full-precision checkpoints to within {max30:.3g}. The full-50 results reproduce the original figure's displayed values under its truncation convention; this is not a claim of bitwise agreement with the author's historical run. The author's pre-submission metric RDS files were not present in the supplied submission archive, and `/home/zhangfeng/projects/coval` was inaccessible to this account.

LISI uses `lisi::compute_lisi` (perplexity 30, nn_eps 0, Euclidean nearest-neighbor distances), followed by the arithmetic mean over cells. ASW uses `SeuratIntegrate::ScoreASW` with `Rfast` Euclidean distances and `(mean silhouette + 1)/2`. The recorded evaluation versions agree across September 5, September 20 and this audit: R 4.2.0, Seurat 5.2.1, lisi 1.0, SeuratIntegrate 0.4.1 and Rfast 2.1.5.2. Full versions, source paths, file hashes and all four metrics are supplied in the adjacent CSVs and validation records.

### Scope of the Cova replay statement

The packaged replay was compared against `original_metrics_20260920/results/PBMC_pre1_post1_w05.json`, a revision checkpoint for Cova at Weight = 0.5 with both L2 steps and 30 dimensions. All four replay scores agree exactly with that checkpoint. It was not compared against the author's first-submission full-precision output, and did not test the four baseline methods. Relative to the September 5 Cova reproduction, the largest difference across the four revision scores is {max_cova:.9g}, so even these two Cova records should not be described as identical. The Cova revision CSV uses batch-stacked cell order; its cell set and labels agree after alignment by cell ID. Detailed comparator values are in `Cova_replay_comparator.csv`.

No embeddings were refitted and no manuscript, response or figure values were overwritten in this audit.
'''
(OUT/'tables/D17_PBMC_audit_addendum.md').write_text(note)
original_d17 = (REPO/'tables/complete/D17.md').read_text()
original_d17 = original_d17.replace('PBMC extends existing embeddings at 30 dimensions.',
    'PBMC evaluates the revision comparison at 30 dimensions; the four reused baseline embeddings contain 50 stored dimensions and are evaluated using their first 30.')
original_d17 = original_d17.replace('Existing PBMC experiment; original baseline embeddings reused at 30 dimensions',
    'Existing PBMC experiment; the four baseline embeddings from the September 5 reproduction were reused, evaluating their first 30 of 50 stored dimensions. See the PBMC provenance addendum below.')
(OUT/'tables/D17_with_PBMC_audit.md').write_text(original_d17+'\n'+note)

wb = Workbook()
wb.remove(wb.active)
for title, rows in [('PBMC provenance',summary),('All four metrics',allrows),('Evaluation environment',versionrows),('Cova replay scope',cova)]:
    ws = wb.create_sheet(title)
    ws.append(list(rows[0]))
    for row in rows:
        ws.append(list(row.values()))
    ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
    for cell in ws[1]:
        cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='35546A')
        cell.alignment=Alignment(wrap_text=True,vertical='top')
    ws.row_dimensions[1].height=42
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width=min(55,max(20,len(str(col[0].value))*.8))
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if isinstance(cell.value,float):cell.number_format='0.000000000000000'
wb.save(OUT/'tables/D17_PBMC_score_provenance.xlsx')

wording='''# Short document clarifications supported by this audit

This audit is an addendum, not a replacement submission package. The current manuscript, Response, Supplementary documents and ZIPs have not been overwritten. The D17 amendment supplied here is ready to merge into the next repository package.

## Response 1(a) / Supplementary PBMC methods

The expanded PBMC comparison evaluates 30 dimensions using the original LISI/ASW functions. For CCA, RPCA, Harmony and fastMNN, the original analysis evaluated all 50 stored dimensions, whereas the expanded comparison uses the first 30 of the same saved reproduction embeddings. Controlled rescoring accounts for the differences from the originally displayed scores (Repository Table D17, PBMC provenance addendum).

Use the D17 reference when this addendum is included in the distributed repository.

## Replace the ambiguous Cova replay sentence in Supplementary Methods

A replay of the packaged 30-dimensional PBMC Cova embedding (Weight = 0.5, both L2 steps enabled) reproduces all four full-precision scores in the revision evaluation checkpoint. This verifies the packaged scoring workflow for that embedding; it does not establish identity with the first submission's historical full-precision results or validate the baseline embeddings.

## Numerical treatment

Retain the current 30-dimensional Table R1 and its corresponding figures. Keep the original displayed scores as historical comparison values in D17. Do not insert the old 50-dimensional scores into the current 30-dimensional comparison. No numerical correction is supported by this audit; the necessary correction is explicit provenance and a narrower replay claim.
'''
(OUT/'proposed_document_clarifications.md').write_text(wording)
readme=f'''# PBMC score discrepancy audit — 22 September 2026

The difference is explained by evaluating the same four baseline embeddings in all 50 versus their first 30 dimensions. This was confirmed by controlled rescoring, not inferred from scripts alone.

{table}

The audit recomputed all four metrics for every baseline under three conditions: the complete saved 50-dimensional matrix, its first 30 dimensions, and the exported 30-dimensional revision CSV (12 evaluations, 48 scores). Cell IDs, labels and export coordinates were checked directly. Two additional Cova checks clarify the replay comparator. No models were refitted.

Read `tables/D17_PBMC_audit_addendum.md` for the scope and evidence. `tables/D17_PBMC_score_provenance.xlsx` provides the source paths, dimensions, all four metrics, software versions and Cova comparator values. `tables/D17_with_PBMC_audit.md` is the existing D17 plus the audit and corrected provenance wording. This addendum does not replace the current submission ZIPs.

The original figure's numbers use truncation, whereas current R1 uses rounding. This explains the display-only residuals after the dimension change has been accounted for; it does not explain the substantive 50-to-30 differences.

The previous phrase “the original PBMC Cova replay agrees exactly for all four scores” is too broad. The exact comparison was with the September 20 revision checkpoint for Cova, not the author's first-submission output. The maximum difference from our September 5 Cova reproduction is {max_cova:.9g}. See `proposed_document_clarifications.md` for precise replacement wording.

The author's historical full-precision outputs are not available here. All full-50 baseline scores agree with the September 5 reproduction and with the first figure at its displayed precision. Do not describe that as proof of bitwise identity with the historical run.

## Reproduction

From the Feng_bioinformatics workspace root, use R 4.2.0 and the recorded packages:

```bash
LC_ALL=C LD_LIBRARY_PATH=/home/toolkit/alt/lib:/home/toolkit/alt/lib64 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 Rscript Cova-main/reviewer_work/pbmc_score_audit_20260922/code/audit_dimensions.R
LC_ALL=C LD_LIBRARY_PATH=/home/toolkit/alt/lib:/home/toolkit/alt/lib64 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 Rscript Cova-main/reviewer_work/pbmc_score_audit_20260922/code/audit_cova_replay.R
```

The first script uses four independent R workers. The audit ZIP includes the executed evaluation function, audit source, result JSONs, environment records and input SHA-256 hashes; large embedding/RDS inputs remain in the workspace at their recorded paths. The initial log includes a failed Cova row-order assertion after successful baseline scoring. Cova CSVs are stored in batch order, so the dedicated Cova audit subsequently checks cell sets and aligns by cell ID; its completed log and results are included.
'''
(OUT/'README.md').write_text(readme)
validation=dict(status='passed',baseline_methods=4,baseline_conditions=3,baseline_metric_values=48,
    all_16_full50_scores_match_saved_at_1e_12=True,all_16_full50_scores_match_first_display_truncation=True,
    all_16_exported30_scores_match_current_at_1e_12=True,
    max_full50_vs_saved_difference=max50,max_exported30_vs_current_difference=max30,
    same_baseline_cells_order_and_labels=True,max_baseline_csv_coordinate_difference=max(c['max_abs_csv_vs_rds_first30'] for c in checks),
    evaluation_versions_unchanged=True,cova_replay_matches_revision_checkpoint_exactly=True,
    cova_revision_vs_september5_max_score_difference=max_cova,
    author_historical_full_precision_outputs_available=False,scientific_values_overwritten=False)
(OUT/'validation/final_audit.json').write_text(json.dumps(validation,indent=2)+'\n')
archive=OUT.with_suffix('.zip')
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(OUT.rglob('*')):
        if p.is_file():z.write(p,p.relative_to(OUT.parent))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
print(json.dumps(validation,indent=2))
print(archive)
