from pathlib import Path
from copy import deepcopy
import sys,json,re,ast,unicodedata
from bisect import bisect_right
ROOT=Path('/home/dt2024/dt2024020307/Feng_bioinformatics')
FULL=ROOT/'draft/submission_package_20260920_minimal'
OUT=ROOT/'draft/Cova_Revision_20260921_compact'
REPO=ROOT/'draft/Cova_GitHub_20260921'
WORK=ROOT/'Cova-main/reviewer_work/compact_submission_20260921'
sys.path[:0]=[str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'),'/tmp/cova_pdf_label_vendor_fast',str(REPO/'code/assembly')]
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_COLOR_INDEX
import fitz
from rebuild_figure_decks import REF,expand_ids,page_ranges

# Match final Word page numbers to figure/table headings.
pdf=fitz.open(WORK/'validation/Cova_Supplementary_Figures_and_Tables.pdf')
pages={};seq=[]
for i,page in enumerate(pdf):
    for line in page.get_text().splitlines():
        m=re.match(r'^Supplementary Figure (S\d+[AB]?)\s*$',line.strip())
        if m:pages['F'+m[1]]=[i+1]
        m=re.match(r'^Supplementary Table (S\d+[ABCD])\.',line.strip())
        if m:seq.append((m[1],i+1))
seq=seq[next(i for i,x in enumerate(seq) if x[0]=='S1A'):]
assert len(seq)==13,seq
for i,(sid,start) in enumerate(seq):
    end=seq[i+1][1]-1 if i+1<len(seq) else len(pdf)
    pages['T'+sid]=list(range(start,max(start,end)+1))
for kind,limit in [('F',10),('T',5)]:
    for n in range(1,limit):
        key=kind+'S'+str(n);parts=[p for k,ps in pages.items() if re.fullmatch(key+'[ABCD]',k) for p in ps]
        if parts:pages[key]=sorted(set(parts))
docpath=OUT/'suppl/Cova_Supplementary_Figures_and_Tables.docx';d=Document(docpath)
rows=json.loads((WORK/'validation/index_rows.json').read_text())
for row,(comment,core,data) in zip(list(d.tables[0].rows)[1:],rows):
    numbers=[]
    for m in REF.finditer(core):
        kind='F' if m[1].startswith('Figure') else 'T'
        for sid in expand_ids(m[2]):numbers+=pages[kind+sid]
    value=core+'\nPages: '+(page_ranges(numbers) if numbers else 'see response')
    row.cells[1].text=value
    for p in row.cells[1].paragraphs:
        p.paragraph_format.space_after=Pt(1);p.paragraph_format.line_spacing=1
        for r in p.runs:r.font.name='Times New Roman';r.font.size=Pt(9)
d.save(docpath)
(WORK/'validation/word_page_map.json').write_text(json.dumps(pages,indent=2)+'\n')

# Use the same line-number matching procedure as yesterday, suppressing image
# decoding during PDF text extraction.
source=(FULL/'source/build/map_locations.py').read_text().replace("page.get_text('dict')","page.get_text('dict',flags=fitz.TEXTFLAGS_TEXT)")
tree=ast.parse(source);helpers=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)],type_ignores=[])
exec(compile(helpers,'map_locations_helpers','exec'),globals())
idx=index_pdf(OUT/'manuscript/Cova_revised_clean.pdf')
changes=json.loads((WORK/'validation/manuscript_reference_changes.json').read_text())
spec=json.loads((FULL/'validation/manuscript_locations.json').read_text())
for rec in spec:
    if rec['id'] in ('M27','M28'):
        page=pages['FS1'][0]
        rec['revised_location_text']=f'Supplementary Figure S1, Word p. {page}; Supplementary PDF p. 2'
        rec['relocated_to_supplementary']=True
        continue
    rec['revised']=changes.get(rec['revised'],rec['revised'])
    try:rec['revised_location']=locate(rec['revised'],idx)
    except AssertionError:
        # A location entry can refer to only one sentence in an edited paragraph.
        oldtext=rec['revised'];hit=[(a,b) for a,b in changes.items() if oldtext in a]
        if len(hit)!=1:raise
        rec['revised']=hit[0][1];rec['revised_location']=locate(rec['revised'],idx)
    rec['revised_location_text']=formatloc(rec['revised_location'])

response=Document(OUT/'response/Cova_Response_to_Reviewers.docx');lookup={r['id']:r for r in spec}
for p in response.paragraphs:
    if not p._p.xpath('.//w:highlight'):continue
    lines=[]
    for line in p.text.split('\n'):
        m=re.match(r'^(M\d+) (.+) → .+\.$',line)
        if m:
            rec=lookup[m[1]];prefix=m[1]+' '+m[2]
            prefix=prefix.replace('— Figure 4','— Figure 3').replace('— Figure 5','— Figure 4').replace('— Figure 6','— Figure 5')
            if m[1] in ('M27','M28'):prefix=prefix.replace('— Figure 3 title / legend','— Pancreas figure title / legend (relocated)')
            line=prefix+' → '+rec['revised_location_text']+'.'
        lines.append(line)
    text='\n'.join(lines)
    if text!=p.text:
        prop=deepcopy(p.runs[0]._r.rPr);p.clear();run=p.add_run(text)
        if prop is not None:run._r.insert(0,prop)
        run.font.highlight_color=WD_COLOR_INDEX.YELLOW
response.save(OUT/'response/Cova_Response_to_Reviewers.docx')
(WORK/'validation/manuscript_locations.json').write_text(json.dumps(spec,indent=2,ensure_ascii=False)+'\n')
print('Updated Word index and all 34 manuscript-change locations; yellow highlighting retained.')
