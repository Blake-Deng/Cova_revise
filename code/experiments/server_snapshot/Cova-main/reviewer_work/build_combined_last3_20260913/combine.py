"""Combine the last three slides as twelve groups of editable native shapes."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import argparse
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[3]
WORK = ROOT / 'Cova-main/reviewer_work'
sys.path.insert(0, str(WORK / 'build_editable_ppt/vendor'))
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE_TYPE

SOURCE = ROOT / 'draft/revision_20260912_11_weights/20260912_Cova_Figures_11_weights_editable.pptx'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--portrait', action='store_true', help='Use the original portrait page ratio with three columns and four rows.')
args = parser.parse_args()
suffix = '_portrait' if args.portrait else ''
OUT = ROOT / f'draft/revision_20260913_combined/20260913_Cova_12_panels_editable{suffix}.pptx'
source = Presentation(SOURCE)
assert len(source.slides) == 23
prs = Presentation(SOURCE)
for sid in list(prs.slides._sldIdLst):
    prs.part.drop_rel(sid.rId)
    prs.slides._sldIdLst.remove(sid)
prs.slide_width = Inches(15 if args.portrait else 20)
prs.slide_height = Inches(21+2/3 if args.portrait else 14.5)
slide = prs.slides.add_slide(prs.slide_layouts[6])
slide._element.set('showMasterSp', '0')
slide.background.fill.solid()
slide.background.fill.fore_color.rgb = RGBColor(255, 255, 255)

def textbox(shapes, x, y, w, h, value, size, bold=False, align=PP_ALIGN.LEFT):
    sh = shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    sh.name = value
    tf = sh.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = value
    p.font.name = 'Arial'
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = RGBColor.from_string('222222')
    p.alignment = align
    return sh

page_text_width = 14.1 if args.portrait else 19.1
textbox(slide.shapes, .42, .24, page_text_width, .35, 'L2 normalization and weight sensitivity', 22)
textbox(slide.shapes, .42, .73, page_text_width, .23,
        '30-dimensional protocol | Curves: both L2 steps enabled; 11 measured weights (0.0-1.0, step 0.1).', 12)

specs = []
for sn, ds, count in [(22, 'PBMC', 4), (23, 'Pancreas', 6)]:
    for i in range(count):
        specs.append((sn, 2+53*i, 2+53*(i+1), ds))
specs += [(21, 2, 34, 'PBMC'), (21, 34, 76, 'Pancreas')]

manifest = []
all_source_labels = {}
for index, (sn, first, end, ds) in enumerate(specs):
    original = list(source.slides[sn-1].shapes)[first:end]
    assert all(sh.shape_type != MSO_SHAPE_TYPE.PICTURE for sh in original)
    letter = chr(65+index)
    columns = 3 if args.portrait else 4
    col, row = index % columns, index // columns
    x, y = .35 + col*4.88, 1.23 + row*(4.9 if args.portrait else 4.16)
    width, height = 4.66, 4.60 if args.portrait else 3.80
    xmin = min(sh.left for sh in original)/914400
    ymin = min(sh.top for sh in original)/914400
    xmax = max(sh.left+sh.width for sh in original)/914400
    ymax = max(sh.top+sh.height for sh in original)/914400
    sx, sy = width/(xmax-xmin), height/(ymax-ymin)
    # Curve fonts follow horizontal scale; bar labels remain readable despite
    # compacted horizontal spacing. Geometry stays in independent Office shapes.
    font_scale = sx if sn != 21 else 1.15
    group = slide.shapes.add_group_shape()
    group.name = f'Panel {letter}: {ds} | ' + ('L2 main effects' if sn == 21 else original[0].text)
    source_texts = []
    for sh in original[1:]:
        element = deepcopy(sh._element)
        assert not element.xpath('.//@r:embed'), 'Raster or external object is not allowed.'
        next_id = max(int(e.get('id')) for e in slide._element.xpath('.//p:cNvPr'))+1
        prop = element.xpath('.//p:cNvPr')[0]
        prop.set('id', str(next_id))
        prop.set('name', f'panel_{letter}|{sh.name}')
        for e in element.iter():
            if e.tag.rsplit('}', 1)[-1] in ('rPr', 'defRPr', 'endParaRPr') and e.get('sz'):
                e.set('sz', str(round(int(e.get('sz'))*font_scale)))
        group.shapes._spTree.insert_element_before(element, 'p:extLst')
        clone = group.shapes[-1]
        clone.left = Inches(x+(sh.left/914400-xmin)*sx)
        clone.top = Inches(y+(sh.top/914400-ymin)*sy)
        clone.width = max(1, round(sh.width*sx))
        clone.height = max(1, round(sh.height*sy))
        if sh.has_text_frame:
            source_texts.append(sh.text)
            assert clone.text == sh.text
            # Bar labels have short text but benefit from a fixed line height.
            if sn == 21 and sh.text:
                clone.text_frame.word_wrap = False
                clone.height = max(clone.height, Inches(.19))
        if sh.name.startswith('line_value|'):
            all_source_labels[clone.name] = sh.text
        # Keep round point markers round under the panel height adjustment.
        if sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE and sh.width < Inches(.10) and sh.height < Inches(.10):
            center_y = clone.top+clone.height//2
            clone.height = clone.width
            clone.top = center_y-clone.height//2
    title = f'{letter}   {ds} | ' + ('L2 main effects' if sn == 21 else original[0].text)
    textbox(group.shapes, x, y-.055, width, .28, title, 12, bold=True)
    group.shapes._recalculate_extents()
    manifest.append({'panel': letter, 'source_slide': sn, 'source_shape_slice': [first, end],
                     'title': title, 'source_shapes': len(original),
                     'copied_body_text_count': len(source_texts), 'body_texts': source_texts})

textbox(slide.shapes, .42, 21.10 if args.portrait else 13.92, page_text_width, .23,
        'K-L: mean absolute L2 effects across w = 0.1, 0.5 and 1.0; magnitude indicates impact, not improvement.', 11)
slide.notes_slide.notes_text_frame.text = (
    'Twelve original panels from slides 21-23, rearranged on one slide. '
    + ('Portrait layout, three columns by four rows, same page ratio as the original deck. ' if args.portrait else '') +
    'A-D: PBMC weight sensitivity. E-J: pancreas weight sensitivity. '
    'K-L: PBMC and pancreas L2 main effects. All panels are groups of native editable shapes; '
    'select within a group or ungroup to edit individual labels, markers, lines and bars. '
    'All 110 curve value labels retain the source three-decimal text. '
    'Each curve uses 11 measured weights from 0.0 to 1.0 by 0.1; connecting lines guide the eye. '
    'Bars retain the original three-weight summary (0.1, 0.5, 1.0). '
    'This 30-dimensional sensitivity protocol is separate from the 50-dimensional matched pancreas benchmark. '
    'Editing a text value alone does not rescale the point. Original source: '+str(SOURCE)
)
OUT.parent.mkdir(exist_ok=True)
prs.save(OUT)

check = Presentation(OUT)
assert len(check.slides) == 1
groups = [sh for sh in check.slides[0].shapes if sh.shape_type == MSO_SHAPE_TYPE.GROUP]
assert len(groups) == 12
ids = [int(e.get('id')) for e in check.slides[0]._element.xpath('.//p:cNvPr')]
assert len(ids) == len(set(ids)), 'Duplicate shape IDs'
labels = {}
for group, record in zip(groups, manifest):
    assert Counter(sh.text for sh in group.shapes if sh.has_text_frame and not sh.text.startswith(record['panel']+'   ')) == Counter(record['body_texts'])
    for sh in group.shapes:
        assert sh.left >= 0 and sh.top >= 0
        assert sh.left+sh.width <= check.slide_width and sh.top+sh.height <= check.slide_height
        assert sh.shape_type != MSO_SHAPE_TYPE.PICTURE
        if '|line_value|' in sh.name:
            labels[sh.name] = sh.text
assert labels == all_source_labels and len(labels) == 110
report = {'status': 'complete', 'slides': 1, 'editable_panel_groups': 12,
          'orientation': 'portrait' if args.portrait else 'landscape',
          'columns': 3 if args.portrait else 4, 'rows': 4 if args.portrait else 3,
          'curve_labels': 110, 'all_curve_values_preserved': True, 'all_body_text_preserved': True,
          'all_panels_native_shapes': True, 'panels': manifest,
          'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
          'pptx_sha256': hashlib.sha256(OUT.read_bytes()).hexdigest()}
(Path(__file__).parent/f'validation{suffix}.json').write_text(json.dumps(report, indent=2))
print('COMPLETE', OUT)
print('1 slide; 12 editable panel groups; 110 original three-decimal curve labels; no raster graphics.')
