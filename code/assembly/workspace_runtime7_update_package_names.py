from pathlib import Path
from copy import deepcopy
import json,sys
ROOT=Path('/home/dt2024/dt2024020307/Feng_bioinformatics');OUT=ROOT/'draft/Cova_Revision_20260922_runtime';WORK=ROOT/'Cova-main/reviewer_work/runtime_extension_20260922'
sys.path.insert(0,str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'))
from docx import Document
from docx.enum.text import WD_COLOR_INDEX
old='Cova_GitHub_20260921.zip';new='Cova_GitHub_20260922_runtime.zip';changes={}
for rel in ['manuscript/Cova_revised_highlighted.docx','response/Cova_Response_to_Reviewers.docx','suppl/Cova_Supplementary_Figures_and_Tables.docx']:
    path=OUT/rel;d=Document(path);hits=0
    for p in d.paragraphs:
        if old not in p.text:continue
        before=p.text;after=before.replace(old,new);prop=deepcopy(p.runs[0]._r.rPr) if p.runs else None;yellow=bool(p._p.xpath('.//w:highlight'))
        p.clear();r=p.add_run(after)
        if prop is not None:r._r.insert(0,prop)
        if yellow:r.font.highlight_color=WD_COLOR_INDEX.YELLOW
        changes[before]=after;hits+=1
    assert hits==1,(rel,hits);d.save(path)
# Regenerate clean manuscript from the same updated highlighted source.
d=Document(OUT/'manuscript/Cova_revised_highlighted.docx')
for p in d.paragraphs:
    for r in p.runs:r.font.highlight_color=None
d.save(OUT/'manuscript/Cova_revised_clean.docx')
runtime=json.loads((WORK/'validation/manuscript_runtime_changes.json').read_text());runtime.update(changes)
(WORK/'validation/manuscript_runtime_changes.json').write_text(json.dumps(runtime,indent=2,ensure_ascii=False)+'\n')
print('Updated the three delivered archive-name references.')
