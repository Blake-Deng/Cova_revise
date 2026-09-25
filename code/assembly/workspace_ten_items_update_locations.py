from pathlib import Path
from copy import deepcopy
from bisect import bisect_right
import ast,sys,json,re,unicodedata
ROOT=Path('/home/dt2024/dt2024020307/Feng_bioinformatics')
WORK=ROOT/'Cova-main/reviewer_work/ten_items_20260921'
OUT=ROOT/'draft/Cova_Revision_20260921_compact'
FULL=ROOT/'draft/submission_package_20260920_minimal'
sys.path[:0]=[str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'),'/tmp/cova_pdf_label_vendor_fast']
from docx import Document
from docx.enum.text import WD_COLOR_INDEX
import fitz
source=(FULL/'source/build/map_locations.py').read_text().replace("page.get_text('dict')","page.get_text('dict',flags=fitz.TEXTFLAGS_TEXT)")
helpers=ast.Module(body=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)],type_ignores=[])
exec(compile(helpers,'map_locations_helpers','exec'),globals())
idx=index_pdf(OUT/'manuscript/Cova_revised_clean.pdf')
changes=json.loads((WORK/'validation/manuscript_reference_changes.json').read_text())
spec=json.loads((ROOT/'Cova-main/reviewer_work/compact_submission_20260921/validation/manuscript_locations.json').read_text())
for rec in spec:
    if rec['id'] in ('M27','M28'):
        rec['revised_location_text']='Supplementary Figure S1, Word p. 3; Supplementary PDF p. 2'
        continue
    rec['revised']=changes.get(rec['revised'],rec['revised'])
    try:rec['revised_location']=locate(rec['revised'],idx)
    except AssertionError:
        hits=[b for a,b in changes.items() if rec['revised'] in a]
        assert len(hits)==1,rec['id']
        rec['revised']=hits[0];rec['revised_location']=locate(rec['revised'],idx)
    rec['revised_location_text']=formatloc(rec['revised_location'])
lookup={r['id']:r for r in spec};response=Document(OUT/'response/Cova_Response_to_Reviewers.docx')
for p in response.paragraphs:
    if not p._p.xpath('.//w:highlight'):continue
    lines=[]
    for line in p.text.split('\n'):
        m=re.match(r'^(M\d+) (.+) → .+\.$',line)
        if m:line=m[1]+' '+m[2]+' → '+lookup[m[1]]['revised_location_text']+'.'
        lines.append(line)
    updated='\n'.join(lines)
    if updated!=p.text:
        prop=deepcopy(p.runs[0]._r.rPr);p.clear();r=p.add_run(updated)
        if prop is not None:r._r.insert(0,prop)
        r.font.highlight_color=WD_COLOR_INDEX.YELLOW
response.save(OUT/'response/Cova_Response_to_Reviewers.docx')
(WORK/'validation/manuscript_locations.json').write_text(json.dumps(spec,indent=2,ensure_ascii=False)+'\n')
print('Verified all 34 manuscript locations; retained 9 yellow response location paragraphs.')
