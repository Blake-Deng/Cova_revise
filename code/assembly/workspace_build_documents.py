from pathlib import Path
from copy import deepcopy
from collections import Counter
import sys,re,json,shutil
ROOT=Path('/home/dt2024/dt2024020307/Feng_bioinformatics')
FULL=ROOT/'draft/submission_package_20260920_minimal'
PREV=ROOT/'draft/Cova_Suppl_Response_20260920_indexed'
OUT=ROOT/'draft/Cova_Revision_20260921_compact'
REPO=ROOT/'draft/Cova_GitHub_20260921'
WORK=ROOT/'Cova-main/reviewer_work/compact_submission_20260921'
sys.path[:0]=[str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'),'/tmp/cova_pdf_label_vendor_fast',str(FULL/'source/build'),str(REPO/'code/assembly')]
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH,WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from common import configure,par,table
from rebuild_figure_decks import references,TABLE_PARTS
from PIL import Image

REF=re.compile(r'(?:Supplementary (?:Figures?|Tables?)|Repository Tables?) [SD]\d+[ABCD]?(?:[–,-](?:[SD])?\d+[ABCD]?| and [SD]\d+[ABCD]?|, [SD]\d+[ABCD]?)*')
def fill(p,text,purple=False,yellow=False):
    first=deepcopy(p.runs[0]._r.rPr) if p.runs else None
    p.clear()
    ranges=[(m.start(),m.end()) for m in REF.finditer(text)] if purple else []
    lead=re.match(r'^(Response:|\(\d\) [^.]+\.)',text)
    cuts={0,len(text)}|{v for a,b in ranges for v in (a,b)}
    if lead:cuts.add(lead.end())
    for a,b in zip(sorted(cuts),sorted(cuts)[1:]):
        r=p.add_run(text[a:b])
        if first is not None:r._r.insert(0,deepcopy(first))
        r.font.color.rgb=RGBColor.from_string('7030A0') if any(x<=a and y>=b for x,y in ranges) else RGBColor(0,0,0)
        if purple:r.bold=bool(lead and a<lead.end())
        if yellow:r.font.highlight_color=WD_COLOR_INDEX.YELLOW

# The manuscript text is changed only where figure/table destinations change.
old=Document(FULL/'manuscript/Cova_revised_highlighted.docx');paras=list(old.paragraphs)
changes={}
for i,p in enumerate(paras):
    if i in [159,160,161,162]:continue
    t=p.text
    # The PBMC artwork is no longer duplicated in Supplementary.
    if i==158:t=t.replace('Supplementary Figure S1 and Table S1 provide the same expanded comparison.','Supplementary Table S2A provides the numerical comparison.')
    else:t=references(t)
    def mainref(m):
        n=int(m[1]);letter=m[2]
        return 'Supplementary Figure S1'+letter if n==3 else 'Figure '+str(n-1)+letter
    t=re.sub(r'(?<!Supplementary )\bFigure ([3-6])([A-Z]?)',mainref,t)
    if i==114:t+=' Complete tables (D01–D22) and figure code accompany this revision in Cova_GitHub_20260921.zip.'
    if t!=p.text:
        changes[p.text]=t
        fill(p,t,yellow=True)
for i in [159,160,161,162]:paras[i]._p.getparent().remove(paras[i]._p)
assert len(old.inline_shapes)==5
old.save(OUT/'manuscript/Cova_revised_highlighted.docx')
for p in old.paragraphs:
    for r in p.runs:r.font.highlight_color=None
old.save(OUT/'manuscript/Cova_revised_clean.docx')
(WORK/'validation/manuscript_reference_changes.json').write_text(json.dumps(changes,indent=2,ensure_ascii=False)+'\n')

# Response figures stay in place. Only destinations and the archive access note
# change. Yellow manuscript locations are updated after rendering the manuscript.
r=Document(PREV/'response/Cova_Response_to_Reviewers.docx')
quotes=json.loads((FULL/'source/review_quotes.json').read_text())['reviewer']
quote_text={q['text'] for q in quotes}
for p in r.paragraphs:
    if p.text in quote_text or p._p.xpath('.//w:highlight'):continue
    before=p.text
    if before=='Figure R1 — Supplementary Figure S1 (main Figure 2)':after='Figure R1 — main Figure 2 (not repeated in the Supplementary)'
    elif before=='Figure R2 — Supplementary Figure S2 (main Figure 3)':after='Figure R2 — Supplementary Figure S1 (moved from main Figure 3)'
    else:after=references(before,indexed=True)
    if before.startswith('Page and line citations refer to'):
        after+=' Complete tables and figure code are provided in Cova_GitHub_20260921.zip; Repository Tables D01–D22 are indexed in tables/catalog.json.'
    if after!=before:fill(p,after,purple=True)
r.save(OUT/'response/Cova_Response_to_Reviewers.docx')

# Supplementary Word: 9 numbered figure groups and 4 core table groups.
figs=[f for f in json.loads((REPO/'source/figure_correspondence.json').read_text()) if f['new_supp']]
figsource={f['id']:f for f in json.loads((FULL/'validation/supplementary_figures.json').read_text())}
sections={s['id']:s for s in json.loads((REPO/'source/table_sections.json').read_text())}
d=Document();configure(d)
par(d,'Supplementary information: core evidence',size=15,bold=True)
par(d,'Cova: an ultra-fast covariance aligner for single-cell data integration',size=11)
par(d,'Nine figure groups and four tables. Paired parts remain on separate pages for readability. Main figures are not repeated here. Complete data and figure code are provided in Cova_GitHub_20260921.zip (Repository Tables D01–D22).',size=10)
indexrows=[
 ['1(a): PBMC comparison','Main Figure 2 / Response R1; Table S2A','D02, D17, D22'],
 ['1(b): population overlap','Figures S1, S4, S8; Tables S1, S2B–S2D','D17–D20'],
 ['1(c): rare / isolated populations','Figures S5–S7, S9; Table S3','D14, D20'],
 ['2: L2 ablation','Figure S2; Table S4A','D15–D16, D21'],
 ['3: interpretation','Figures S1, S9; Tables S2D, S3C','See 1(b)/(c)'],
 ['4: Weight guidance','Figure S3; Tables S4B–S4C','D15–D16'],
 ['5 / Minor comments','Response; no additional RAG benchmark','D13: workflow; D22: metric definitions']]
table(d,['Reviewer comment','Core figures / tables; Word pages','Complete records'],[[a,b+'\nPages: 00–00',c] for a,b,c in indexrows],widths=[1.35,3.65,1.76],size=9)
par(d,'Figure correspondence: R1 = main Figure 2; R2 = Supplementary S1; R3/R4 = S2A/S2B; R5 = S3. Outer A/B labels identify paired pages; panel letters inside each artwork retain their original meaning.',size=9)
d.add_page_break();par(d,'Supplementary Methods',size=13,bold=True)
source=Document(PREV/'suppl/Cova_Supplementary_Figures_and_Tables.docx')
active=False
for p in source.paragraphs:
    if p.text=='Supplementary Methods':active=True;continue
    if p.text=='Supplementary Figure S1':break
    if active and p.text:
        t=references(p.text,indexed=True)
        t=t.replace('The protocol inventory is in Repository Table D17, removal rules in Supplementary Table S1C, and prevalence and exact batch membership in Repository Table D20.','Removal rules are in Supplementary Table S1C; prevalence and exact batch membership are in Repository Table D20.')
        # All main figure references in copied Supplementary methods remain valid
        # except the former supplementary duplicate of PBMC.
        if len(p.text)<65:par(d,t,bold=True,keep=True)
        else:par(d,t,size=10)
image_manifest=[]
for fig in figs:
    rec=figsource[fig['old_supp']];sid=fig['new_supp']
    d.add_page_break();par(d,'Supplementary Figure '+sid,size=12,bold=True,keep=True)
    image=FULL/rec['file'];p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    with Image.open(image) as im:w,h=im.size
    p.add_run().add_picture(str(image),width=Inches(min(6.70,8.35*w/h)))
    caption=references(rec['caption']);par(d,'Supplementary Figure '+sid+'. '+caption,size=10)
    image_manifest.append({'id':sid,'source':str(image),'caption':caption})
table_manifest=[]
for sid,oldid,block in TABLE_PARTS:
    sec=sections[oldid];counter=0;pending=[]
    for kind,data in sec['blocks']:
        if kind=='text':pending.append(data);continue
        counter+=1
        if counter!=block:pending=[];continue
        d.add_page_break()
        title=sec['title']
        if sid=='S1A':title='Controlled population design (summary).'
        if sid=='S1B':title='Complete and controlled population counts.'
        par(d,'Supplementary Table '+sid+'. '+title,bold=True,keep=True)
        for note in pending:par(d,references(note),size=9)
        table(d,data['headers'],data['rows'],widths=data['widths'],size=8.5 if len(data['headers'])>=7 else 9)
        table_manifest.append({'id':sid,'original':oldid,'block':block,'data':data})
        pending=[]
d.save(OUT/'suppl/Cova_Supplementary_Figures_and_Tables.docx')
for file in ['Supplementary_editable.pptx','Main_figures_editable.pptx']:
    shutil.copy2(REPO/'outputs/figure_decks'/file,OUT/('suppl/Cova_Supplementary_Figures_and_Tables.pptx' if file.startswith('Supplementary') else 'manuscript/Main_figures_editable.pptx'))
(WORK/'validation/supplementary_images.json').write_text(json.dumps(image_manifest,indent=2)+'\n')
(WORK/'validation/retained_tables.json').write_text(json.dumps(table_manifest,indent=2)+'\n')
(WORK/'validation/index_rows.json').write_text(json.dumps(indexrows,indent=2)+'\n')
# Review comments and response scientific prose are never rewritten here.
for q in quotes:assert sum(p.text==q['text'] for p in r.paragraphs)==1,q['id']
oldr=Document(PREV/'response/Cova_Response_to_Reviewers.docx')
assert [p._p.xml for p in oldr.paragraphs if p._p.xpath('.//w:highlight')]==[p._p.xml for p in r.paragraphs if p._p.xpath('.//w:highlight')]
assert [t._tbl.xml for t in oldr.tables]==[t._tbl.xml for t in r.tables]
print('Prepared manuscript (5 figures), unchanged response artwork, Supplementary (9 figure groups + 4 tables).')
