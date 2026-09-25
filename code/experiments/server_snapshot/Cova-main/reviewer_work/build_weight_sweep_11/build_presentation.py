"""Build the 11-measured-weight revision with movable PowerPoint labels.

The author's original slide layers and the V2 editable layout are retained.
Python assembles editable Office shapes; the companion R script reuses the
author's actual base-R plotting expressions to render standalone figures.
"""
from pathlib import Path
import ast
import csv
import hashlib
import json
import math
import sys

ROOT = next(p for p in Path(__file__).resolve().parents
            if (p / 'draft/FIgures/20260426_Figures.pptx').is_file())
WORK = ROOT / 'Cova-main/reviewer_work'
HERE = WORK / 'build_weight_sweep_11'
sys.path.insert(0, str(WORK / 'build_editable_ppt/vendor'))
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.dml import MSO_LINE_DASH_STYLE

OUT = WORK / 'editable_figures_20260912_11_weights'
OUT.mkdir(exist_ok=True)
ASSETS = WORK / 'editable_figures_20260911_v2/assets'
PACK = WORK / 'Cova_revision_review_pack_20260907'
MATCHED = WORK / 'reviewer_1b_matched_overlap/full'
DATA = WORK / 'reviewer_2_l2_sweep_11/results/ablation_metrics_11_weights.csv'
SOURCE = ROOT / 'draft/revision_20260911_v2/20260911_Cova_Figures_v2_editable.pptx'
OUTPUT = OUT / '20260912_Cova_Figures_11_weights_editable.pptx'
prs = Presentation(SOURCE)
for sid in list(prs.slides._sldIdLst)[5:]:
    prs.part.drop_rel(sid.rId)
    prs.slides._sldIdLst.remove(sid)

RED, GRAY, BLACK = 'CD5555', 'B3B3B3', '222222'
METHODS = ['cova', 'cca', 'rpca', 'harmony', 'mnn', 'scvi', 'scanorama', 'pca']
NAMES = ['Cova', 'CCA', 'RPCA', 'Harmony', 'fastMNN', 'scVI', 'Scanorama', 'PCA']
METRICS = ['iLISI', 'cLISI', 'ASW_batch', 'ASW_celltype', 'isolated_F1', 'isolated_ASW']
LABELS = dict(zip(METRICS, ['Graph iLISI', 'Graph cLISI', 'Batch ASW', 'Cell-type ASW', 'Isolated-label F1', 'Isolated-label ASW']))
SHORT = dict(zip(METRICS, ['iLISI', 'cLISI', 'Batch ASW', 'Type ASW', 'Isol. F1', 'Isol. ASW']))
DASHES = [None, MSO_LINE_DASH_STYLE.DASH, MSO_LINE_DASH_STYLE.ROUND_DOT,
          MSO_LINE_DASH_STYLE.DASH_DOT, MSO_LINE_DASH_STYLE.LONG_DASH,
          MSO_LINE_DASH_STYLE.LONG_DASH_DOT]
styles = [(1, 1, RED, None, 'circle', 'Both L2'),
          (0, 1, '888888', DASHES[1], 'square', 'Post-L2 only'),
          (1, 0, BLACK, DASHES[2], 'square', 'Pre-L2 only'),
          (0, 0, '555555', DASHES[3], 'cross', 'Neither')]
WEIGHTS = [i / 10 for i in range(11)]
changes, source_tables, line_points = [], set(), []

def import_functions(path, names):
    parsed = ast.parse(path.read_text())
    selected = [n for n in parsed.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert set(n.name for n in selected) == names
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(path), 'exec'), globals())

import_functions(WORK / 'build_editable_ppt/build_presentation.py', {
    'textbox', 'line', 'rect', 'delete', 'notes', 'new_slide', 'footer', 'format_value', 'table'})
import_functions(WORK / 'build_revision_v2/build_presentation.py', {
    'read', 'annotate', 'caption', 'dot_panel', 'score_table', 'comparison_pancreas',
    'legends', 'umap_slide', 'per_type', 'rare_slide', 'coverage_slide',
    'exclusive_slide', 'effect_slide'})

combined = read(PACK / '01_method_comparison/tables/combined_metrics.csv')
ablation = read(DATA)
effects = read(PACK / '02_L2_ablation/tables/l2_effect_summary.csv')
aggregate = read(MATCHED / 'aggregate_metrics.csv')
per = read(MATCHED / 'per_celltype_metrics.csv')
assert len(ablation) == 88, 'All 88 completed evaluation records are required.'
assert len({(r['dataset'], r['preL2'], r['postL2'], float(r['weight'])) for r in ablation}) == 88
for dataset in ['PBMC', 'pancreas']:
    for pre, post, *_ in styles:
        rows = [r for r in ablation if r['dataset'] == dataset and int(r['preL2']) == pre and int(r['postL2']) == post]
        assert sorted(float(r['weight']) for r in rows) == WEIGHTS
        assert all(int(r['dimensions']) == 30 for r in rows)
        assert all(math.isfinite(float(r[m])) for r in rows for m in (METRICS[:4] if dataset == 'PBMC' else METRICS))

historical_slide = prs.slides[2]
protocol_note = next(sh for sh in historical_slide.shapes if sh.shape_id == 185)
for paragraph in protocol_note.text_frame.paragraphs:
    for run in paragraph.runs:
        run.text = ('Original: Cova curve 30 PCs; comparators 50 PCs. #Cova cLISI: '
                    'reported 1.106 vs reproduced 1.067681. Original timings.')
historical_slide.notes_slide.notes_text_frame.text += (
    '\nProtocol clarification: the historical HCL Cova weight sweep used 30 PCs; '
    'the historical comparator reruns used 50 PCs. Original printed weight-curve scores are retained.')
changes.append({'slide': 3, 'title': 'Historical HCL protocol clarification',
                'change': 'Distinguish the 30-PC Cova weight curve from 50-PC comparator reruns; retain all author printed scores.',
                'sources': 'Cova-main/reproduction/comparison/cova_weight_curve_comparison.csv'})

def curve_panel(s, x, y, w, h, title, series, baselines=()):
    """Eleven true points per series, with transparent editable score labels."""
    textbox(s, x, y, w, .22, title, 10, align='center')
    px, py, pw, ph = x + .43, y + .34, w - .54, h - .84
    values = [v for weights, vals, color, dash, marker in series for v in vals] + [float(v) for v in baselines]
    low, high = min(values), max(values)
    span = max(high - low, .00025)
    low -= span * .13
    # Reserve enough vertical room for four independent three-decimal labels.
    reserve = .62 if len(series) > 1 else .20
    high = low + (high - low) * ph / (ph - reserve)
    X = lambda value: px + (value + .05) / 1.10 * pw
    Y = lambda value: py + ph - (value - low) / (high - low) * ph
    rect(s, px, py, pw, ph)
    slide_no = list(prs.slides).index(s) + 1
    metric = next(k for k, v in LABELS.items() if v == title)
    for tick in [low + (high - low) * i / 3 for i in range(4)]:
        yy = Y(tick)
        line(s, px - .04, yy, px, yy)
        textbox(s, x, yy - .055, .37, .15, format_value(tick, high-low), 7, align='right')
    for tick in [.1, .3, .5, .7, .9]:
        xx = X(tick)
        line(s, xx, py + ph, xx, py + ph + .04)
        textbox(s, xx-.13, py+ph+.065, .26, .16, f'{tick:.1f}', 8, align='center',
                name=f'line_tick|{slide_no}|{metric}|{tick:.1f}')
    textbox(s, px, py+ph+.27, pw, .18, 'Weight (w; 0.0 to 1.0 in steps of 0.1)', 7.2, align='center')
    for i, value in enumerate(baselines):
        line(s, px, Y(float(value)), px+pw, Y(float(value)), '666666', .6, DASHES[i])
    points = []
    for j, (weights, vals, color, dash, marker) in enumerate(series):
        assert weights == WEIGHTS
        series_name = styles[j][-1] if len(series) > 1 else 'Cova (both L2)'
        for i in range(len(vals)-1):
            line(s, X(weights[i]), Y(vals[i]), X(weights[i+1]), Y(vals[i+1]), color, 1.1, dash)
        for weight, value in zip(weights, vals):
            xx, yy = X(weight), Y(value)
            if marker == 'cross':
                line(s, xx-.023, yy-.023, xx+.023, yy+.023, color, 1)
                line(s, xx-.023, yy+.023, xx+.023, yy-.023, color, 1)
            else:
                rect(s, xx-.025, yy-.025, .050, .050, color, None, oval=marker=='circle')
            points.append(dict(weight=weight, value=value, x=xx, y=yy, color=color,
                               series=series_name, series_index=j))
    placed = []
    for weight in WEIGHTS:
        group = sorted([p for p in points if p['weight'] == weight], key=lambda p: p['y'], reverse=True)
        ceiling = py + ph
        for p in group:
            yy = min(p['y']-.15, ceiling-.135)
            ceiling = yy
            assert yy >= py-.015, (slide_no, metric, weight, yy, py)
            # Five characters at 6.1 pt fit a 0.30-in movable text box.
            lx = p['x']-.15
            placed.append((p, lx, yy))
            if abs(yy-(p['y']-.15)) > .02:
                line(s, p['x'], yy+.12, p['x'], p['y']-.03, p['color'], .4)
    for p, lx, yy in placed:
        txt = f'{p["value"]:.3f}'
        name = f'line_value|{slide_no}|{metric}|{p["series_index"]}|{p["weight"]:g}'
        # No white rectangle: score labels never erase underlying curve segments.
        textbox(s, lx, yy, .30, .135, txt, 6.1, p['color'], align='center', name=name)
        line_points.append({'slide': slide_no, 'dataset': 'pancreas' if slide_no in [20, 23] else 'PBMC',
                            'metric': metric, 'series': p['series'], 'weight': p['weight'],
                            'value': p['value'], 'display_value': txt,
                            'point_x_inches': p['x'], 'point_y_inches': p['y'],
                            'label_y_inches': yy, 'shape_name': name,
                            'source_csv': str(DATA.relative_to(ROOT))})

def pbmc_comparison():
    s = new_slide('PBMC: seven-method comparison',
                  '10,434 cells; nine batches; 30 dimensions. Cova: 11 measured weights, 0.0-1.0; six baseline methods.')
    d = {r['method']: r for r in combined if r['dataset'] == 'PBMC'}
    weights = sorted([r for r in ablation if r['dataset'] == 'PBMC' and int(r['preL2']) == 1 and int(r['postL2']) == 1], key=lambda r: float(r['weight']))
    for i, metric in enumerate(METRICS[:4]):
        curve_panel(s, .27+(i%2)*3.52, 1.20+(i//2)*2.59, 3.45, 2.48, LABELS[metric],
                    [([float(r['weight']) for r in weights], [float(r[metric]) for r in weights], RED, None, 'circle')],
                    [float(d[method][metric]) for method in METHODS[1:7]])
    for j, name in enumerate(NAMES[1:7]):
        x, y = .57+(j%3)*2.3, 6.55+(j//3)*.29
        line(s, x, y+.07, x+.38, y+.07, '666666', .7, DASHES[j])
        textbox(s, x+.46, y, 1.65, .20, name, 8)
    table(s, .35, 7.42, 6.80, ['Method']+[SHORT[m] for m in METRICS[:4]],
          [[name+(' (w=0.5)' if i == 0 else '')]+[f'{float(d[m][k]):.4f}' for k in METRICS[:4]]
           for i, (m, name) in enumerate(zip(METHODS[:7], NAMES[:7]))], .295, 1.40, (0,))
    footer(s, 'Scaled scIB scores: higher is better. All 11 curve points are evaluated measurements; three-decimal labels are editable.')
    annotate(s, 'Expanded PBMC comparison', 'Eleven measured weights (0.0 through 1.0 by 0.1). No interpolation; baseline method scores retained.',
             [DATA, PACK/'01_method_comparison/tables/combined_metrics.csv'])

def l2_slide(dataset, weight_only=False):
    title = dataset+(': observed weight sensitivity' if weight_only else ': L2 normalization ablation')
    s = new_slide(title, 'Original 30-dimensional protocol; 11 measured weights: 0.0-1.0 by 0.1. '+
                  ('Both L2 steps enabled.' if weight_only else '2 x 2 pre/post-L2 design; one seed.'))
    metrics = METRICS[:4] if dataset == 'PBMC' else METRICS
    h = 3.94 if len(metrics) == 4 else 2.61
    for i, metric in enumerate(metrics):
        series = []
        for pre, post, color, dash, marker, name in (styles[:1] if weight_only else styles):
            rows = sorted([r for r in ablation if r['dataset'] == dataset and int(r['preL2']) == pre and int(r['postL2']) == post], key=lambda r: float(r['weight']))
            series.append(([float(r['weight']) for r in rows], [float(r[metric]) for r in rows], color, dash, marker))
        curve_panel(s, .27+(i%2)*3.52, 1.25+(i//2)*h, 3.45, h-.18, LABELS[metric], series)
    if not weight_only:
        for j, (_, _, color, dash, marker, name) in enumerate(styles):
            x, y = .52+(j%2)*3.45, 9.43+(j//2)*.29
            line(s, x, y+.07, x+.29, y+.07, color, 1.1, dash)
            textbox(s, x+.4, y, 2.5, .19, name, 9)
    else:
        caption(s, 9.50, 'Eleven measured settings; connecting lines guide the eye. No validated automatic selector.', 9)
    footer(s, '30-dimensional ablation, separate from the 50-dimensional matched pancreas benchmark. Expanded axes; weights are not independent replicates.')
    annotate(s, title, 'All 11 weights evaluated. Every point has a movable three-decimal label. Full precision is in line_graph_values.csv; no interpolation.', [DATA])

pbmc_comparison()             # 6
umap_slide('PBMC')            # 7
comparison_pancreas('full')   # 8
comparison_pancreas('controlled')  # 9
umap_slide('full')            # 10
umap_slide('controlled')      # 11
per_type('full', 'F1')        # 12
per_type('full', 'ASW_scaled')  # 13
per_type('controlled', 'F1')  # 14
per_type('controlled', 'ASW_scaled')  # 15
rare_slide()                 # 16
coverage_slide()             # 17
exclusive_slide()            # 18
l2_slide('PBMC')             # 19
l2_slide('pancreas')         # 20
effect_slide()               # 21
for sh in prs.slides[20].shapes:
    if sh.has_text_frame and sh.text.startswith('Mean absolute main effect across three measured weights.'):
        for para in sh.text_frame.paragraphs:
            for run in para.runs:
                run.text = run.text.replace('Mean absolute main effect across three measured weights.',
                                            'Original three-weight effects (w=0.1, 0.5, 1.0).')
prs.slides[20].notes_slide.notes_text_frame.text += '\nThe bars retain the original three-weight factor analysis; they do not summarize the new eleven-weight grid.'
l2_slide('PBMC', True)        # 22
l2_slide('pancreas', True)    # 23

assert len(prs.slides) == 23
assert len(line_points) == 594
for i, slide in enumerate(prs.slides, 1):
    if i < 6:
        continue
    for sh in slide.shapes:
        assert sh.left >= 0 and sh.top >= 0 and sh.left+sh.width <= prs.slide_width+10 and sh.top+sh.height <= prs.slide_height+10, (i, sh.name)
prs.save(OUTPUT)
reopened = Presentation(OUTPUT)
for point in line_points:
    shape = next(sh for sh in reopened.slides[point['slide']-1].shapes if sh.name == point['shape_name'])
    assert shape.text == point['display_value']
with (OUT/'line_graph_values.csv').open('w') as f:
    writer = csv.DictWriter(f, fieldnames=list(line_points[0]))
    writer.writeheader()
    writer.writerows(line_points)
with (OUT/'slide_change_log.csv').open('w') as f:
    writer = csv.DictWriter(f, fieldnames=list(changes[0]))
    writer.writeheader()
    writer.writerows(changes)

# These labels are the author's historical printed values, not newly evaluated
# scIB scores. Store separately so their different metric definitions are clear.
historical = []
historical_ids = {'raw_cLISI': range(126, 137), 'raw_iLISI': range(141, 152),
                  'raw_ASW_batch': range(152, 163), 'raw_ASW_celltype': range(163, 174)}
for slide_no in [2, 3]:
    for metric, ids in historical_ids.items():
        for i, sid in enumerate(ids):
            sh = next(sh for sh in reopened.slides[slide_no-1].shapes if sh.shape_id == sid)
            assert sh.text == f'{float(sh.text):.3f}'
            historical.append({'slide': slide_no, 'dataset': 'PBMC' if slide_no == 2 else 'HCL',
                               'metric': metric, 'weight': WEIGHTS[i], 'author_display_value': sh.text,
                               'precision': 'author printed label; full-precision score not inferred',
                               'shape_id': sid})
with (OUT/'historical_author_line_labels.csv').open('w') as f:
    writer = csv.DictWriter(f, fieldnames=list(historical[0]))
    writer.writeheader()
    writer.writerows(historical)
validation = {'slides': 23, 'pptx_reopens': True, 'new_editable_score_labels': len(line_points),
              'historical_three_decimal_labels_retained': len(historical),
              'total_line_score_labels': len(line_points)+len(historical),
              'measured_weights': WEIGHTS, 'axis_ticks': [.1, .3, .5, .7, .9],
              'labels_by_updated_slide': {i: sum(p['slide'] == i for p in line_points) for i in [6, 19, 20, 22, 23]},
              'no_interpolated_scores': True, 'native_labels_have_no_opaque_background': True,
              'effect_slide_21': 'original three-weight analysis retained and explicitly labeled',
              'data_sha256': hashlib.sha256(DATA.read_bytes()).hexdigest(),
              'source_pptx_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest()}
(OUT/'validation.json').write_text(json.dumps(validation, indent=2))
print(json.dumps(validation, indent=2))
print('PPTX_COMPLETE', OUTPUT)
