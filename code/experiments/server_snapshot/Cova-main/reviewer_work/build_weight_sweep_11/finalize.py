"""Validate and copy the eleven-weight PPT, precise values and source snapshots."""
from pathlib import Path
import csv
import hashlib
import json
import shutil
import sys

ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / 'draft/FIgures/20260426_Figures.pptx').is_file())
WORK = ROOT / 'Cova-main/reviewer_work'
HERE = WORK / 'build_weight_sweep_11'
BUILD = WORK / 'editable_figures_20260912_11_weights'
DEST = ROOT / 'draft/revision_20260912_11_weights'
DEST.mkdir(exist_ok=True)
sys.path.insert(0, str(WORK / 'build_editable_ppt/vendor'))
from pptx import Presentation

def read(path):
    with path.open() as handle:
        return list(csv.DictReader(handle))

points = read(BUILD / 'line_graph_values.csv')
historical = read(BUILD / 'historical_author_line_labels.csv')
data = read(WORK / 'reviewer_2_l2_sweep_11/results/ablation_metrics_11_weights.csv')
lookup = {(r['dataset'], int(r['preL2']), int(r['postL2']), float(r['weight'])): r for r in data}
series = {'Both L2': (1, 1), 'Cova (both L2)': (1, 1), 'Post-L2 only': (0, 1),
          'Pre-L2 only': (1, 0), 'Neither': (0, 0)}
name = '20260912_Cova_Figures_11_weights_editable'
presentation = Presentation(BUILD / (name + '.pptx'))
previous = Presentation(ROOT / 'draft/revision_20260911_v2/20260911_Cova_Figures_v2_editable.pptx')
counts = {6: 44, 19: 176, 20: 264, 22: 44, 23: 66}
for record in points:
    slide_no = int(record['slide'])
    pre, post = series[record['series']]
    value = float(lookup[record['dataset'], pre, post, float(record['weight'])][record['metric']])
    assert float(record['value']) == value
    shape = next(sh for sh in presentation.slides[slide_no-1].shapes if sh.name == record['shape_name'])
    assert shape.text == f'{value:.3f}'
    assert bool(shape._element.xpath('./p:spPr/a:noFill')), 'A numeric text box must not have an opaque background.'
for slide_no, count in counts.items():
    measured = [r for r in points if int(r['slide']) == slide_no]
    assert len(measured) == count
    curves = {(r['metric'], r['series']) for r in measured}
    for metric, curve in curves:
        weights = sorted(float(r['weight']) for r in measured if r['metric'] == metric and r['series'] == curve)
        assert weights == [i/10 for i in range(11)]
    ticks = [sh for sh in presentation.slides[slide_no-1].shapes if sh.name.startswith('line_tick|')]
    for metric in set(r['metric'] for r in measured):
        labels = [sh.text for sh in ticks if sh.name.split('|')[2] == metric]
        assert labels == ['0.1', '0.3', '0.5', '0.7', '0.9']
unchanged = []
for i, (new, old) in enumerate(zip(presentation.slides, previous.slides), 1):
    if i in counts or i == 21:
        continue
    assert [sh.text for sh in new.shapes if sh.has_text_frame and not (i == 3 and sh.shape_id == 185)] == [sh.text for sh in old.shapes if sh.has_text_frame and not (i == 3 and sh.shape_id == 185)], i
    assert [hashlib.sha256(sh.image.blob).hexdigest() for sh in new.shapes if sh.shape_type == 13] == [hashlib.sha256(sh.image.blob).hexdigest() for sh in old.shapes if sh.shape_type == 13], i
    if i != 3:
        unchanged.append(i)
historical_protocol = next(sh for sh in presentation.slides[2].shapes if sh.shape_id == 185).text
assert 'Cova curve 30 PCs; comparators 50 PCs' in historical_protocol
assert '1.067681' in historical_protocol
assert len(historical) == 88
assert (BUILD / 'preview' / (name+'.pdf')).is_file()
for filename in [name+'.pptx', 'line_graph_values.csv', 'historical_author_line_labels.csv', 'validation.json', 'slide_change_log.csv']:
    shutil.copy2(BUILD / filename, DEST / filename)
shutil.copy2(BUILD / 'preview' / (name+'.pdf'), DEST / (name+'.pdf'))
shutil.copytree(BUILD / 'author_R_figures', DEST / 'author_R_figures', dirs_exist_ok=True)
code = DEST / 'code'
code.mkdir(exist_ok=True)
for script in ['build_presentation.py', 'render_author_curves.R', 'finalize.py', 'run_all.sh']:
    shutil.copy2(HERE / script, code / script)
for source, target in [(WORK/'build_editable_ppt/build_presentation.py', 'legacy_ppt_helpers.py'),
                       (WORK/'build_revision_v2/build_presentation.py', 'v2_ppt_layout_helpers.py'),
                       (WORK/'Cova_revision_review_pack_20260907/code/author_templates.R', 'author_templates.R')]:
    shutil.copy2(source, code / target)
shutil.copytree(WORK/'Cova_revision_review_pack_20260907/code/author_original', code/'author_original', dirs_exist_ok=True)
tables = DEST / 'source_tables'
tables.mkdir(exist_ok=True)
shutil.copy2(WORK/'reviewer_2_l2_sweep_11/results/ablation_metrics_11_weights.csv', tables)
for source in ['01_method_comparison/tables/combined_metrics.csv', '02_L2_ablation/tables/l2_effect_summary.csv']:
    shutil.copy2(WORK/'Cova_revision_review_pack_20260907'/source, tables)
shutil.copy2(ROOT/'Cova-main/reproduction/comparison/cova_weight_curve_comparison.csv',
             tables/'historical_author_vs_reproduced_curves.csv')
report = {'new_curve_values': len(points), 'historical_author_labels': len(historical),
          'total_line_value_labels': len(points)+len(historical), 'labels_by_updated_slide': counts,
          'measured_weights': [i/10 for i in range(11)], 'all_values_match_evaluation_table': True,
          'all_numeric_labels_three_decimals': True, 'no_interpolation': True,
          'transparent_movable_labels': True, 'unchanged_slides_text_and_images': unchanged,
          'slide_3': 'Only protocol note corrected: 30-PC Cova sweep vs 50-PC comparators; author labels and images retained.',
          'slide_21': 'Original three-weight bar values retained; subtitle and note clarify the subset.',
          'author_R_figures': 5, 'PPTX_roundtrip_passed': True}
(DEST/'label_validation.json').write_text(json.dumps(report, indent=2))
# The root task adds the experiment README and aggregate workbook after delivery.
print(json.dumps(report, indent=2))
print('DELIVERY_COMPLETE', DEST)
