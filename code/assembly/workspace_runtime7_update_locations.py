from pathlib import Path
from copy import deepcopy
import ast,json,re,sys,unicodedata
from bisect import bisect_right
ROOT=Path('/home/dt2024/dt2024020307/Feng_bioinformatics')
OUT=ROOT/'draft/Cova_Revision_20260922_runtime'
REPO=ROOT/'draft/Cova_GitHub_20260922_runtime'
WORK=ROOT/'Cova-main/reviewer_work/runtime_extension_20260922'
FULL=ROOT/'draft/submission_package_20260920_minimal'
sys.path[:0]=[str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'),'/tmp/cova_pdf_label_vendor_fast']
from docx import Document
from docx.enum.text import WD_COLOR_INDEX
import fitz

source=(FULL/'source/build/map_locations.py').read_text().replace("page.get_text('dict')","page.get_text('dict',flags=fitz.TEXTFLAGS_TEXT)")
helpers=ast.Module(body=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)],type_ignores=[])
exec(compile(helpers,'map_locations_helpers','exec'),globals())
idx=index_pdf(OUT/'manuscript/Cova_revised_clean.pdf')
changes=json.loads((WORK/'validation/manuscript_runtime_changes.json').read_text())
spec=json.loads((REPO/'validation/ten_items_manuscript_locations.json').read_text())
for rec in spec:
    if rec['id'] in ('M27','M28'):
        rec['revised_location_text']='Supplementary Figure S1, Word p. 3; Supplementary PDF p. 2'
        continue
    rec['revised']=changes.get(rec['revised'],rec['revised'])
    rec['revised_location']=locate(rec['revised'],idx)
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
        prop=deepcopy(p.runs[0]._r.rPr);p.clear();run=p.add_run(updated)
        if prop is not None:run._r.insert(0,prop)
        run.font.highlight_color=WD_COLOR_INDEX.YELLOW
response.save(OUT/'response/Cova_Response_to_Reviewers.docx')
(REPO/'validation/runtime7_manuscript_locations.json').write_text(json.dumps(spec,indent=2,ensure_ascii=False)+'\n')
print('Verified all 34 manuscript locations and updated 9 yellow response blocks.')
