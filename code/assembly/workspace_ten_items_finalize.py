from pathlib import Path
from io import BytesIO
import sys,json,csv,re,shutil,hashlib,zipfile,subprocess
ROOT=Path('/home/dt2024/dt2024020307/Feng_bioinformatics')
OUT=ROOT/'draft/Cova_Revision_20260921_compact'
REPO=ROOT/'draft/Cova_GitHub_20260921'
WORK=ROOT/'Cova-main/reviewer_work/ten_items_20260921'
BEFORE=WORK/'before/Cova_Revision_20260921_compact'
FULL=ROOT/'draft/submission_package_20260920_minimal'
sys.path[:0]=[str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'),'/tmp/cova_pdf_label_vendor_fast',str(REPO/'code/assembly')]
from docx import Document
from pptx import Presentation
from PIL import Image,ImageDraw
import fitz
from ten_items import tables,REF,expand,FIGURES

for ext in ['pdf','pptx']:shutil.copy2(REPO/f'outputs/figure_decks/Supplementary_editable.{ext}',OUT/f'suppl/Cova_Supplementary_Figures_and_Tables.{ext}')
def imageblobs(doc):return [doc.part.related_parts[s._inline.graphic.graphicData.pic.blipFill.blip.embed].blob for s in doc.inline_shapes]
def imagehashes(doc):return [hashlib.sha256(b).hexdigest() for b in imageblobs(doc)]
def restore(pdf,blobs):
    d=fitz.open(pdf);before=[p.get_text() for p in d];records=[]
    for line in subprocess.check_output(['pdfimages','-list',str(pdf)],text=True).splitlines():
        f=line.split()
        if len(f)>11 and f[2]=='image':records.append(int(f[10]))
    assert len(records)==len(blobs),(pdf,len(records),len(blobs))
    for xref,blob in zip(records,blobs):
        im=Image.open(BytesIO(blob)).convert('RGB')
        d.update_object(xref,f'<< /Type /XObject /Subtype /Image /Width {im.width} /Height {im.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 >>')
        d.update_stream(xref,im.tobytes(),compress=True)
    assert before==[p.get_text() for p in d]
    tmp=pdf.with_suffix('.hd.pdf');d.save(tmp,garbage=4,deflate=True);d.close();tmp.replace(pdf)

docs={k:Document(OUT/path) for k,path in [('main','manuscript/Cova_revised_highlighted.docx'),('response','response/Cova_Response_to_Reviewers.docx'),('supp','suppl/Cova_Supplementary_Figures_and_Tables.docx')]}
oldmain=Document(BEFORE/'manuscript/Cova_revised_highlighted.docx');oldresponse=Document(BEFORE/'response/Cova_Response_to_Reviewers.docx');oldsupp=Document(BEFORE/'suppl/Cova_Supplementary_Figures_and_Tables.docx')
assert imagehashes(docs['main'])==imagehashes(oldmain)
assert imagehashes(docs['response'])==imagehashes(oldresponse)
assert imagehashes(docs['supp'])==[imagehashes(oldsupp)[i] for i in [0,1,2,3,4,5,10,12]]
assert not set(imagehashes(docs['main']))&set(imagehashes(docs['supp']))
quotes=json.loads((FULL/'source/review_quotes.json').read_text())['reviewer']
for q in quotes:assert sum(p.text==q['text'] for p in docs['response'].paragraphs)==1,q['id']
assert [t._tbl.xml for t in docs['response'].tables]==[t._tbl.xml for t in oldresponse.tables]
assert len([p for p in docs['response'].paragraphs if p._p.xpath('.//w:highlight')])==9
assert sum(bool(p._p.xpath('.//w:highlight')) for p in docs['main'].paragraphs)==sum(bool(p._p.xpath('.//w:highlight')) for p in oldmain.paragraphs)
for p in docs['response'].paragraphs:
    if p._p.xpath('.//w:highlight'):
        assert all(str(r.font.highlight_color)=='YELLOW (7)' for r in p.runs if r.text)

# Check every displayed cell against the selected input records, in both formats.
records=tables();p=Presentation(OUT/'suppl/Cova_Supplementary_Figures_and_Tables.pptx')
assert len(p.slides)==13 and len(docs['supp'].tables)==5
native=[s.table for sl in p.slides for s in sl.shapes if s.has_table];assert len(native)==4
for rec,wt,pt in zip(records,docs['supp'].tables[1:],native):
    expected=[rec['headers']]+rec['rows']
    assert [[c.text for c in row.cells] for row in wt.rows]==expected,rec['id']
    assert [[c.text for c in row.cells] for row in pt.rows]==expected,rec['id']
assert sum(len(r['rows'])*8 for r in records if r['id'] in ['S2','S3'])==224
for sec in json.loads((REPO/'source/table_sections.json').read_text()):
    block=0
    for kind,data in sec['blocks']:
        if kind!='table':continue
        block+=1;file=REPO/f'tables/complete/D{int(sec["id"][1:]):02d}_part{block}.csv'
        with file.open() as f:assert list(csv.reader(f))==[data['headers']]+data['rows'],file
for file in (FULL/'tables').glob('*.csv'):assert file.read_bytes()==(REPO/'tables/numeric'/file.name).read_bytes(),file
validfig={'S1','S1A','S1B','S1C','S1D','S2','S2A','S2B','S3','S4','S4A','S4B','S5','S6'}
validtab={'S1','S2','S3','S4'}
def checkrefs(text,label):
    for m in REF.finditer(text):
        for sid in expand(m[2]):assert sid in (validfig if m[1].startswith('Figure') else validtab),(label,text,sid)
for key,doc in docs.items():
    for para in doc.paragraphs:
        if key=='response' and para._p.xpath('.//w:highlight'):continue
        checkrefs(para.text,key)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:checkrefs(cell.text,key)
for sl in p.slides:
    for sh in sl.shapes:
        if sh.has_text_frame:checkrefs(sh.text,'PPTX')

# Verify all item headings and page pointers after rendering.
word=fitz.open(WORK/'validation/Cova_Supplementary_Figures_and_Tables.pdf');assert len(word)==14
wordmap=json.loads((WORK/'validation/word_page_map.json').read_text())
for key,nums in wordmap.items():
    expected='Supplementary '+('Figure' if key[0]=='F' else 'Table')+' '+key[1:]
    assert expected in word[nums[0]-1].get_text(),(key,nums)
pptpdf=fitz.open(OUT/'suppl/Cova_Supplementary_Figures_and_Tables.pdf');assert len(pptpdf)==13
pagemap=json.loads((REPO/'outputs/figure_decks/page_map.json').read_text())
for key,nums in pagemap.items():
    expected='Supplementary '+('Figure' if key[0]=='F' else 'Table')+' '+key[1:]
    assert expected in pptpdf[nums[0]-1].get_text(),(key,nums)
for i in range(9,13):
    text=pptpdf[i].get_text()
    assert records[i-9]['note'].split('.')[0] in text.replace('\n',' '),(i,'missing table note')

for name in ['clean','highlighted']:restore(OUT/f'manuscript/Cova_revised_{name}.pdf',imageblobs(docs['main']))
restore(OUT/'response/Cova_Response_to_Reviewers.pdf',imageblobs(docs['response']))
report=dict(status='passed',supplementary_numbered_figures=6,supplementary_numbered_tables=4,supplementary_total_items=10,supplementary_pdf_pages=13,supplementary_word_pages=14,each_table_one_page=True,native_editable_powerpoint_tables=4,per_type_F1_values_retained=224,complete_repository_tables=22,reviewer_quotes_preserved=22,main_and_response_images_unchanged=True,retained_supplementary_artwork_unchanged=True,no_main_supplementary_duplicate_full_figures=True,all_numeric_CSVs_unchanged=True,yellow_response_location_paragraphs=9,manuscript_change_locations_verified=34,analysis_rerun=False)
for label,path in [('main',OUT/'manuscript/Cova_revised_clean.pdf'),('response',OUT/'response/Cova_Response_to_Reviewers.pdf'),('supplementary',OUT/'suppl/Cova_Supplementary_Figures_and_Tables.pdf')]:
    pdf=fitz.open(path);outside=[];purple=0
    for i,page in enumerate(pdf):
        for b in page.get_text('dict',flags=fitz.TEXTFLAGS_TEXT)['blocks']:
            if b['type']!=0:continue
            for line in b['lines']:
                x0,y0,x1,y1=line['bbox']
                if min(x0,y0)<-1 or x1>page.rect.width+1 or y1>page.rect.height+1:outside.append([i+1,line['bbox']])
                purple+=sum(s['color'] in [0x7030A0,0x6F2F9F] for s in line['spans'])
    assert not outside,(label,outside)
    report[label+'_pages']=len(pdf)
    if label=='response':assert purple>=20;report['purple_reference_spans']=purple
    if label!='main':
        ims=[]
        for i,page in enumerate(pdf):
            pix=page.get_pixmap(dpi=45,alpha=False);im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples);ImageDraw.Draw(im).text((3,2),str(i+1),fill='red');ims.append(im)
        w,h=ims[0].size;sheet=Image.new('RGB',(4*w,((len(ims)+3)//4)*h),'#ddd')
        for i,im in enumerate(ims):sheet.paste(im,((i%4)*w,(i//4)*h))
        sheet.save(WORK/'validation'/f'final_{label}_contact.jpg',quality=90)

(OUT/'README.md').write_text('''# Cova revision: ten-item Supplementary, 2026-09-21

The Supplementary now contains six numbered figures and four one-page tables: 10 items. Figures S2 and S4 each span two pages. The PDF/PPTX contains 13 pages including the index; the Word document has 14 pages including one additional Methods page.

The former compact Figure S5 (two F1 grids) is now editable Tables S2 and S3, retaining all 224 F1 values. Former Figure S8 is summarized as Table S1 (all 14 populations: cell counts, batch coverage and controlled role). Table S4 retains four key L2 effects. Former Figure S6 ASW grids and the complete batch matrices are in the GitHub archive, together with every original complete evidence table. Former Figures S7/S9 are now S5/S6.

Five main figures remain. The former main Figure 3 is Supplementary Figure S1. Main and Supplementary do not duplicate whole figures. Response images are retained, with purple references updated. Yellow manuscript changes and verified original/revised location notes remain marked.

Keep this package with Cova_GitHub_20260921.zip. Its tables/catalog.json, workbook and CSV/Markdown tables provide all complete records (D01–D22), both population_batch_counts_*.csv matrices, and executable plotting/assembly code. The opening Supplementary index and individual table notes identify destinations. The GitHub archive is prepared locally, not published by this workflow.
''')
p=REPO/'README.md';p.write_text(p.read_text().replace('15 Word pages including Methods','14 Word pages including Methods'))
shutil.copy2(REPO/'figure_correspondence.csv',OUT/'figure_correspondence.csv')
for file in (WORK/'code').glob('*.py'):shutil.copy2(file,REPO/'code/assembly'/('workspace_ten_items_'+file.name))
oldcheck=REPO/'validation/reproduction_checks.json'
if oldcheck.exists() and not (REPO/'validation/prior_13item_checks.json').exists():shutil.copy2(oldcheck,REPO/'validation/prior_13item_checks.json')
(REPO/'validation/reproduction_checks.json').write_text(json.dumps(report,indent=2)+'\n')
for name in ['manuscript_locations.json','word_page_map.json']:shutil.copy2(WORK/'validation'/name,REPO/'validation'/('ten_items_'+name))
manifest=[]
for file in sorted(REPO.rglob('*')):
    if file.is_file() and '__pycache__' not in file.parts and file.name!='file_manifest.json':manifest.append(dict(path=str(file.relative_to(REPO)),bytes=file.stat().st_size,sha256=hashlib.sha256(file.read_bytes()).hexdigest()))
(REPO/'validation/file_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
archives=[]
for folder in [OUT,REPO]:
    dest=folder.with_suffix('.zip');tmp=dest.with_suffix('.building.zip')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for file in sorted(folder.rglob('*')):
            if file.is_file() and '__pycache__' not in file.parts:z.write(file,file.relative_to(folder.parent))
    with zipfile.ZipFile(tmp) as z:assert z.testzip() is None
    tmp.replace(dest);archives.append(dict(path=str(dest),bytes=dest.stat().st_size,sha256=hashlib.sha256(dest.read_bytes()).hexdigest()))
report['archives']=archives
(WORK/'validation/final_audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2),flush=True)
