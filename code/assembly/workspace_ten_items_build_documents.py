from pathlib import Path
from copy import deepcopy
import sys,json,re,shutil
ROOT=Path('/home/dt2024/dt2024020307/Feng_bioinformatics')
OUT=ROOT/'draft/Cova_Revision_20260921_compact'
REPO=ROOT/'draft/Cova_GitHub_20260921'
WORK=ROOT/'Cova-main/reviewer_work/ten_items_20260921'
BEFORE=WORK/'before/Cova_Revision_20260921_compact'
FULL=ROOT/'draft/submission_package_20260920_minimal'
sys.path[:0]=[str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'),'/tmp/cova_pdf_label_vendor_fast',str(REPO/'code/assembly'),str(FULL/'source/build')]
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH,WD_COLOR_INDEX
from common import configure,par,table
from ten_items import references,FIGURES,INDEX,tables,pages_for
from PIL import Image

PURPLE=re.compile(r'(?:Supplementary (?:Figures?|Tables?)|Repository Tables?|main Figure) [SD]?\d+[ABCD]?(?:[–,-](?:[SD])?\d+[ABCD]?| and [SD]\d+[ABCD]?|, [SD]\d+[ABCD]?)*')
def replace(p,text,response=False):
    prop=deepcopy(p.runs[0]._r.rPr) if p.runs else None
    yellow=bool(p._p.xpath('.//w:highlight'))
    p.clear();ranges=[(m.start(),m.end()) for m in PURPLE.finditer(text)] if response else []
    lead=re.match(r'^(Response:|\(\d\) [^.]+\.)',text)
    cuts={0,len(text)}|{v for a,b in ranges for v in (a,b)}
    if lead:cuts.add(lead.end())
    for a,b in zip(sorted(cuts),sorted(cuts)[1:]):
        r=p.add_run(text[a:b])
        if prop is not None:r._r.insert(0,deepcopy(prop))
        if response:
            r.font.color.rgb=RGBColor.from_string('7030A0') if any(x<=a and b<=y for x,y in ranges) else RGBColor(0,0,0)
            r.bold=bool(lead and a<lead.end())
        if yellow:r.font.highlight_color=WD_COLOR_INDEX.YELLOW

# Preserve all scientific prose; edit destinations only.
changes={}
d=Document(BEFORE/'manuscript/Cova_revised_highlighted.docx')
for p in d.paragraphs:
    old=p.text;new=references(old)
    if old.startswith('Population-specific evaluation showed'):
        a='(Supplementary Figure S1D; Supplementary Figures S4–S9 and Supplementary Table S3 and Repository Table D14)'
        b='(Supplementary Figure S1D; Supplementary Figures S4–S6; Supplementary Tables S2–S3; Repository Tables D09, D14)'
        assert a in old;new=old.replace(a,b)
    if old.startswith('We evaluated the two L2 steps'):
        new=new.replace('Supplementary Table S4 and Repository Tables D10, D11 and D12 and Repository Tables D15–D16','Supplementary Table S4 and Repository Tables D10–D12, D15–D16')
    if new!=old:changes[old]=new;replace(p,new)
d.save(OUT/'manuscript/Cova_revised_highlighted.docx')
for p in d.paragraphs:
    for r in p.runs:r.font.highlight_color=None
d.save(OUT/'manuscript/Cova_revised_clean.docx')
(WORK/'validation/manuscript_reference_changes.json').write_text(json.dumps(changes,indent=2)+'\n')

r=Document(BEFORE/'response/Cova_Response_to_Reviewers.docx')
quotes={q['text'] for q in json.loads((FULL/'source/review_quotes.json').read_text())['reviewer']}
for p in r.paragraphs:
    if p.text in quotes or p._p.xpath('.//w:highlight'):continue
    old=p.text;new=references(old)
    if old=='Corresponding Supplementary Table S2A: same comparison.':new='Corresponding Repository Table D01: the full numerical comparison.'
    if old=='Corresponding Supplementary Table S1: design summary and full composition.':new='Corresponding Supplementary Table S1: population size and batch coverage.'
    if old=='Corresponding Supplementary Table S4A: summary of the complete effect table.':new='Corresponding Supplementary Table S4: normalization-effect summary; the complete effect table is Repository Table D10.'
    if old.startswith('Figure R2. Matched pancreas comparisons.'):
        new=old[:old.index('Shared-population mixing')]+ 'Shared-population mixing is reported in Repository Table D06. Population coverage and per-type F1 are in Supplementary Tables S1–S3; full aggregate metrics and exclusive-population diagnostics are in Repository Tables D04–D06 and D09.'
    if old.startswith('These results identify epsilon'):
        new=old.replace('(Figure R2; Supplementary Tables S2B–S2D, S3)','(Figure R2; Supplementary Tables S2–S3; Repository Tables D04–D06, D09)')
    if old.startswith('Figure R5. Weight sensitivity'):
        new=old.replace('Full values are in Supplementary Table S4.','Full values are in Repository Tables D10–D12.')
    if new!=old:replace(p,new,response=True)
r.save(OUT/'response/Cova_Response_to_Reviewers.docx')

# Supplementary: editable Word tables and unchanged high-resolution figure art.
supp=Document();configure(supp)
par(supp,'Supplementary information: 6 figures and 4 tables',size=15,bold=True)
par(supp,'Cova: an ultra-fast covariance aligner for single-cell data integration',size=11)
par(supp,'Ten numbered items. Figures S2 and S4 each span two pages. Each table occupies one page. Main figures are not repeated. Complete records and figure code are in Cova_GitHub_20260921.zip (Repository Tables D01–D22).',size=10)
page_map={'FS1':[3],'FS2A':[4],'FS2B':[5],'FS2':[4,5],'FS3':[6],'FS4A':[7],'FS4B':[8],'FS4':[7,8],'FS5':[9],'FS6':[10],'TS1':[11],'TS2':[12],'TS3':[13],'TS4':[14]}
table(supp,['Reviewer comment','Core evidence; Word pages','Complete records'],[[a,b+'\nPages: '+pages_for(b,page_map),c] for a,b,c in INDEX],widths=[1.4,3.5,1.86],size=9)
par(supp,'Figure correspondence: R1 = main Figure 2; R2 = Supplementary S1; R3/R4 = S2A/S2B; R5 = S3. Outer A/B labels identify the paired pages; letters within an artwork retain their panel meanings.',size=9)
par(supp,'Complete data and reproduction details: Repository Tables D01–D22, the two population_batch_counts_*.csv files, and Additional_data_tables_editable.pptx/pdf. Table descriptions below identify the relevant records.',size=9)
supp.add_page_break();par(supp,'Supplementary Methods',size=13,bold=True)
old=Document(BEFORE/'suppl/Cova_Supplementary_Figures_and_Tables.docx');active=False
for p in old.paragraphs:
    if p.text=='Supplementary Methods':active=True;continue
    if p.text=='Supplementary Figure S1':break
    if active and p.text:
        t=references(p.text)
        pp=par(supp,t,size=9.5 if len(t)>=65 else 10,bold=len(t)<65,keep=len(t)<65)
        pp.paragraph_format.space_after=Pt(3)
        pp.paragraph_format.line_spacing=1.02
oldimgs=json.loads((ROOT/'Cova-main/reviewer_work/compact_submission_20260921/validation/supplementary_images.json').read_text())
byid={x['id']:x for x in oldimgs};sourceids=['S1','S2A','S2B','S3','S4A','S4B','S7','S9'];images=[]
for (sid,_,title),oldid in zip(FIGURES,sourceids):
    rec=byid[oldid];path=Path(rec['source']);caption=references(rec['caption'])
    supp.add_page_break();par(supp,'Supplementary Figure '+sid,size=12,bold=True,keep=True)
    p=supp.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    with Image.open(path) as im:w,h=im.size
    p.add_run().add_picture(str(path),width=Inches(min(6.7,8.35*w/h)))
    par(supp,'Supplementary Figure '+sid+'. '+caption,size=10)
    images.append(dict(id=sid,source=str(path),caption=caption))
records=tables()
for rec in records:
    supp.add_page_break();par(supp,'Supplementary Table '+rec['id']+'. '+rec['title'],size=12,bold=True,keep=True)
    table(supp,rec['headers'],rec['rows'],widths=rec['widths'],size=9 if rec['id'] in ['S2','S3'] else 10)
    par(supp,rec['note'],size=10)
supp.save(OUT/'suppl/Cova_Supplementary_Figures_and_Tables.docx')
(WORK/'validation/supplementary_images.json').write_text(json.dumps(images,indent=2)+'\n')
(WORK/'validation/word_page_map.json').write_text(json.dumps(page_map,indent=2)+'\n')
assert len(supp.tables)==5 and len(supp.inline_shapes)==8
assert sum(p.text in quotes for p in r.paragraphs)==22
print('Updated cross-references; preserved reviewer quotations, response artwork and yellow manuscript markings.')
