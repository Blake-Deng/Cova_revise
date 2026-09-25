"""Package measured scores and experiment source alongside the editable deck."""
from pathlib import Path
import json
import shutil
import sys

WORK = Path(__file__).resolve().parent
REVIEW = WORK.parent
ROOT = REVIEW.parents[1]
DEST = ROOT / 'draft/revision_20260912_11_weights'
sys.path.insert(0, str(REVIEW / 'build_editable_ppt/vendor'))
import pandas as pd
from openpyxl.styles import Font, PatternFill

report = json.loads((DEST / 'label_validation.json').read_text())
assert report['new_curve_values'] == 594
assert report['all_values_match_evaluation_table']
res = WORK / 'results'
tables = DEST / 'source_tables'
tables.mkdir(exist_ok=True)
for name in ['ablation_metrics_11_weights.csv', 'ablation_metrics_11_weights.xlsx',
             'weight_inventory.csv', 'metric_legend.csv', 'evaluation_complete.json']:
    shutil.copy2(res / name, tables / name)
shutil.copy2(WORK / 'README.md', DEST / 'README.md')
shutil.copy2(WORK / 'source_weight_index.csv', tables)
shutil.copy2(res / 'embedding_input_manifest.json', tables)
historical_path = ROOT / 'Cova-main/reproduction/comparison/cova_weight_curve_comparison.csv'
shutil.copy2(historical_path, tables / 'historical_original_and_reproduced_scores.csv')
code = DEST / 'code/experiment'
code.mkdir(parents=True, exist_ok=True)
for name in ['run_weights.R', 'run_pipeline.sh', 'run_pancreas_early.sh',
             'evaluate_sweep.py', 'package_results.py', 'EVALUATION_USAGE.md']:
    shutil.copy2(WORK / name, code)
shutil.copy2(REVIEW / 'evaluation_common.py', code)
shutil.copy2(REVIEW / 'evaluation_env.sh', code)
shutil.copy2(ROOT / 'Cova-main/cova.R', code)
shutil.copytree(WORK / 'smoke', DEST / 'validation/smoke', dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('*.rds', '*.emb.csv'))
shutil.copytree(res / 'provenance', DEST / 'validation/new_result_provenance', dirs_exist_ok=True)

scores = pd.read_csv(res / 'ablation_metrics_11_weights.csv', float_precision='round_trip')
points = pd.read_csv(DEST / 'line_graph_values.csv', float_precision='round_trip')
history = pd.read_csv(historical_path, float_precision='round_trip')
metrics = ['iLISI', 'cLISI', 'ASW_batch', 'ASW_celltype', 'isolated_F1', 'isolated_ASW']
notes = pd.DataFrame({'Note': [
    'The 11 parameter settings are 0.0, 0.1, ..., 1.0; the original R code plots them at indices 1:11.',
    'Numeric cells preserve full precision; metric display format is 0.000.',
    'PPT labels, lines and markers are editable shapes. Editing a label alone does not move its point; regenerate from the table for numeric changes.',
    'All new curves use the original 30-dimensional ablation. The 50-dimensional matched benchmark is separate.',
    'Historical original and reproduced scores use the author metric protocol and are separate from scaled scIB metrics.',
    'The 594 new PPT value labels include repeated views of the same measured scores.',
    'PBMC isolated-label metrics are blank because they were not evaluated.',
]})
with pd.ExcelWriter(DEST / '20260912_Cova_11_weight_values.xlsx', engine='openpyxl') as writer:
    notes.to_excel(writer, sheet_name='Read me', index=False)
    scores.to_excel(writer, sheet_name='All 88 results', index=False)
    points.to_excel(writer, sheet_name='594 PPT value labels', index=False)
    for dataset in ['PBMC', 'pancreas']:
        for pre, post, mode in [(1, 1, 'both'), (1, 0, 'pre_only'), (0, 1, 'post_only'), (0, 0, 'neither')]:
            frame = scores[(scores.dataset == dataset) & (scores.preL2 == pre) & (scores.postL2 == post)]
            frame[['weight'] + metrics].sort_values('weight').to_excel(
                writer, sheet_name=f'{dataset}_{mode}', index=False)
    history.to_excel(writer, sheet_name='Historical original reproduced', index=False)
    pd.read_csv(res / 'weight_inventory.csv').to_excel(writer, sheet_name='Provenance', index=False)
    pd.read_csv(res / 'metric_legend.csv').to_excel(writer, sheet_name='Metric legend', index=False)
    pd.read_csv(WORK / 'source_weight_index.csv').to_excel(writer, sheet_name='Original index to weight', index=False)
    for sheet in writer.book.worksheets:
        sheet.freeze_panes = 'A2'
        sheet.auto_filter.ref = sheet.dimensions
        for header in sheet[1]:
            header.font = Font(bold=True, color='FFFFFF')
            header.fill = PatternFill('solid', fgColor='CD5555')
            name = header.value
            sheet.column_dimensions[header.column_letter].width = 22 if name != 'Note' else 110
            if name in metrics or name in ('value', 'display_value', 'original', 'reproduced', 'difference'):
                for cell in list(sheet.columns)[header.column - 1][1:]:
                    cell.number_format = '0.000'
            elif name == 'weight':
                for cell in list(sheet.columns)[header.column - 1][1:]:
                    cell.number_format = '0.0'
print('PACKAGE_COMPLETE', DEST)
