"""Make data-value labels 11 pt and vertical (read bottom to top)."""
from pathlib import Path
from copy import deepcopy
import json
import re
import sys
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'))
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.shapes import MSO_SHAPE_TYPE

SRC = ROOT/'draft/revision_20260913_combined/20260913_Cova_12_panels_editable_portrait.pptx'
OUT = ROOT/'draft/revision_20260913_combined/20260913_Cova_12_panels_editable_portrait_vertical11pt.pptx'
prs = Presentation(SRC)
assert len(prs.slides)==1
numeric = re.compile(r'^[-+]?\d+(?:\.\d+)?$')

def walk(shapes):
    for sh in shapes:
        yield sh
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from walk(sh.shapes)

groups=[sh for sh in prs.slides[0].shapes if sh.shape_type==MSO_SHAPE_TYPE.GROUP]
assert len(groups)==12
changed=[]
for group_index, group in enumerate(groups):
    group_left=group.left
    for sh in walk(group.shapes):
        if not sh.has_text_frame or not numeric.fullmatch(sh.text.strip()):
            continue
        # Curve labels have stable source names. Bar labels are the numeric
        # text boxes to the right of bars; y-axis tick labels stay horizontal.
        is_curve = '|line_value|' in sh.name
        is_bar_value = group_index in (10,11) and sh.left > group_left + Inches(.38)
        if not (is_curve or is_bar_value):
            continue
        old_left, old_top, old_width, old_height = sh.left, sh.top, sh.width, sh.height
        center_x=old_left+old_width//2; center_y=old_top+old_height//2
        # Layout the original horizontal string in a wider box, then rotate
        # the whole text box 270 degrees so it reads from bottom to top.
        sh.width=max(old_width, Inches(.55))
        sh.height=Inches(.18)
        sh.left=center_x-sh.width//2; sh.top=center_y-sh.height//2
        sh.rotation=270
        for para in sh.text_frame.paragraphs:
            for run in para.runs:
                run.font.size=Pt(11)
                run.font.name='Arial'
        sh.text_frame.word_wrap=False
        sh.text_frame.margin_left=sh.text_frame.margin_right=0
        sh.text_frame.margin_top=sh.text_frame.margin_bottom=0
        sh.name = sh.name + f'|vertical11pt_{len(changed)+1}'
        changed.append({'group':group_index+1,'name':sh.name,'text':sh.text,
                        'rotation':sh.rotation,'font_pt':11})
assert len(changed)==130, len(changed)
prs.save(OUT)

check=Presentation(OUT);assert len(check.slides)==1
actual=[]
for gi,g in enumerate([sh for sh in check.slides[0].shapes if sh.shape_type==MSO_SHAPE_TYPE.GROUP]):
    for sh in walk(g.shapes):
        if sh.has_text_frame and numeric.fullmatch(sh.text.strip()) and '|vertical11pt_' in sh.name:
            if '|vertical11pt_' in sh.name:
                sizes=[run.font.size.pt for p in sh.text_frame.paragraphs for run in p.runs if run.font.size]
                assert sh.rotation==270 and sizes and all(abs(x-11)<1e-9 for x in sizes),(sh.name,sizes,sh.rotation)
                actual.append(sh.text)
        assert sh.left>=0 and sh.top>=0 and sh.left+sh.width<=check.slide_width and sh.top+sh.height<=check.slide_height,(sh.name,sh.left/914400,sh.top/914400)
assert len(actual)==130
report={'status':'complete','slides':1,'changed_numeric_data_labels':len(changed),'font_pt':11,
        'rotation_degrees':270,'reading_direction':'bottom_to_top','axis_and_titles_unchanged':True,
        'source':str(SRC),'output':str(OUT)}
(Path(__file__).parent/'vertical_labels_validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
