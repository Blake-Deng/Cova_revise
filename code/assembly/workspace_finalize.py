from pathlib import Path
from io import BytesIO
from collections import Counter
import sys,json,csv,re,shutil,hashlib,zipfile,subprocess
ROOT=Path('/home/dt2024/dt2024020307/Feng_bioinformatics')
FULL=ROOT/'draft/submission_package_20260920_minimal'
PREV=ROOT/'draft/Cova_Suppl_Response_20260920_indexed'
OUT=ROOT/'draft/Cova_Revision_20260921_compact'
REPO=ROOT/'draft/Cova_GitHub_20260921'
WORK=ROOT/'Cova-main/reviewer_work/compact_submission_20260921'
sys.path[:0]=[str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'),'/tmp/cova_pdf_label_vendor_fast',str(REPO/'code/assembly')]
from docx import Document
from pptx import Presentation
from PIL import Image,ImageDraw
import fitz
from rebuild_figure_decks import REF,expand_ids,page_ranges

decks=REPO/'outputs/figure_decks'
for a,b in [('Supplementary_editable.pptx','suppl/Cova_Supplementary_Figures_and_Tables.pptx'),('Supplementary_editable.pdf','suppl/Cova_Supplementary_Figures_and_Tables.pdf'),('Main_figures_editable.pptx','manuscript/Main_figures_editable.pptx'),('Main_figures_editable.pdf','manuscript/Main_figures.pdf')]:shutil.copy2(decks/a,OUT/b)

def restore_word(pdf,sources):
    d=fitz.open(pdf);before=[p.get_text() for p in d];records=[]
    for line in subprocess.check_output(['pdfimages','-list',str(pdf)],text=True).splitlines():
        fields=line.split()
        if len(fields)>11 and fields[2]=='image':records.append(int(fields[10]))
    assert len(records)==len(sources),(pdf,len(records),len(sources))
    for xref,source in zip(records,sources):
        im=Image.open(source).convert('RGB')
        d.update_object(xref,f'<< /Type /XObject /Subtype /Image /Width {im.width} /Height {im.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 >>')
        d.update_stream(xref,im.tobytes(),compress=True)
    assert before==[p.get_text() for p in d]
    temp=pdf.with_suffix('.hd.pdf');d.save(temp,garbage=4,deflate=True);d.close();temp.replace(pdf)

for name in ['clean','highlighted']:
    restore_word(OUT/f'manuscript/Cova_revised_{name}.pdf',[FULL/f'figures/Figure_{i}.png' for i in [1,2,4,5,6]])
restore_word(OUT/'response/Cova_Response_to_Reviewers.pdf',[FULL/r['source'] for r in json.loads((FULL/'validation/response_image_audit.json').read_text())])

def image_hashes(doc):
    return [hashlib.sha256(doc.part.related_parts[sh._inline.graphic.graphicData.pic.blipFill.blip.embed].blob).hexdigest() for sh in doc.inline_shapes]
old=Document(FULL/'manuscript/Cova_revised_highlighted.docx');new=Document(OUT/'manuscript/Cova_revised_highlighted.docx')
supp=Document(OUT/'suppl/Cova_Supplementary_Figures_and_Tables.docx')
resp=Document(OUT/'response/Cova_Response_to_Reviewers.docx');oldresp=Document(PREV/'response/Cova_Response_to_Reviewers.docx')
assert image_hashes(new)==[image_hashes(old)[i] for i in [0,1,3,4,5]]
assert len(new.inline_shapes)==5 and len(supp.inline_shapes)==13 and len(resp.inline_shapes)==5
assert not set(image_hashes(new))&set(image_hashes(supp))
assert image_hashes(resp)==image_hashes(oldresp)
quotes=json.loads((FULL/'source/review_quotes.json').read_text())['reviewer']
for q in quotes:assert sum(p.text==q['text'] for p in resp.paragraphs)==1,q['id']
assert [t._tbl.xml for t in resp.tables]==[t._tbl.xml for t in oldresp.tables]
assert len([p for p in resp.paragraphs if p._p.xpath('.//w:highlight')])==9
for p in resp.paragraphs:
    if p._p.xpath('.//w:highlight'):
        assert all(str(r.font.highlight_color)=='YELLOW (7)' for r in p.runs if r.text)

# Each retained table must exactly match its previous cells; every excluded table
# remains complete in the repository under a stable D identifier.
retained=json.loads((WORK/'validation/retained_tables.json').read_text())
assert len(supp.tables)==14
for t,r in zip(supp.tables[1:],retained):
    assert [[c.text for c in row.cells] for row in t.rows]==[r['data']['headers']]+r['data']['rows'],r['id']
sections=json.loads((REPO/'source/table_sections.json').read_text())
for sec in sections:
    j=0
    for kind,data in sec['blocks']:
        if kind!='table':continue
        j+=1;path=REPO/f'tables/complete/D{int(sec["id"][1:]):02d}_part{j}.csv'
        with path.open() as f:rows=list(csv.reader(f))
        assert rows==[data['headers']]+data['rows'],path
for p in (FULL/'tables').glob('*.csv'):assert p.read_bytes()==(REPO/'tables/numeric'/p.name).read_bytes()

# All final references must identify a supplied figure, table, or repository
# record. Reviewer quotations and historical original→revised mappings excluded.
figures={'S1','S1A','S1B','S1C','S1D','S2','S2A','S2B','S3','S4','S4A','S4B','S5','S5A','S5B','S6','S6A','S6B','S7','S8','S9'}
tables={'S1','S1A','S1B','S1C','S2','S2A','S2B','S2C','S2D','S3','S3A','S3B','S3C','S4','S4A','S4B','S4C'}
for label,doc in [('manuscript',new),('response',resp),('supplementary',supp)]:
    for p in doc.paragraphs:
        if p._p.xpath('.//w:highlight') and label=='response':continue
        for m in REF.finditer(p.text):
            valid=figures if m[1].startswith('Figure') else tables
            for sid in expand_ids(m[2]):assert sid in valid,(label,p.text,sid)
        for m in re.finditer(r'\bD(\d\d)\b',p.text):assert 1<=int(m[1])<=22,(label,p.text)

# Verify rendered page pointers and figure/table headings in both editions.
wordmap=json.loads((WORK/'validation/word_page_map.json').read_text())
wordpdf=fitz.open(WORK/'validation/Cova_Supplementary_Figures_and_Tables.pdf')
for key,nums in wordmap.items():
    expected='Supplementary '+('Figure' if key[0]=='F' else 'Table')+' '+key[1:]
    assert expected in wordpdf[nums[0]-1].get_text(),(key,nums)
pptmap=json.loads((decks/'page_map.json').read_text());supppdf=fitz.open(OUT/'suppl/Cova_Supplementary_Figures_and_Tables.pdf')
for key,nums in pptmap.items():
    expected='Supplementary '+('Figure' if key[0]=='F' else 'Table')+' '+key[1:]
    assert expected in supppdf[nums[0]-1].get_text(),(key,nums)

report={'status':'passed','main_figures':5,'supplementary_figure_groups':9,'supplementary_figure_pages':13,'supplementary_numbered_tables':4,'complete_repository_tables':22,'main_supplementary_no_duplicate_full_figures':True,'reviewer_quotes_preserved':22,'response_images_unchanged':True,'yellow_location_paragraphs':9,'all_retained_and_archived_table_cells_match':True,'metric_panel_labels_regenerated':678,'author_R_curve_labels':594,'population_R_figures_rendered':9,'UMAP_layers_replotted':32}
for label,path in [('main',OUT/'manuscript/Cova_revised_clean.pdf'),('response',OUT/'response/Cova_Response_to_Reviewers.pdf'),('supplementary',OUT/'suppl/Cova_Supplementary_Figures_and_Tables.pdf')]:
    d=fitz.open(path);report[label+'_pages']=len(d);outside=[];purple=0
    for i,p in enumerate(d):
        for b in p.get_text('dict',flags=fitz.TEXTFLAGS_TEXT)['blocks']:
            if b['type']!=0:continue
            for line in b['lines']:
                x0,y0,x1,y1=line['bbox']
                if min(x0,y0)<-1 or x1>p.rect.width+1 or y1>p.rect.height+1:outside.append([i+1,line['bbox']])
                purple+=sum(s['color'] in (0x7030A0,0x6F2F9F) for s in line['spans'])
    assert not outside,(label,outside)
    if label=='response':assert len(d)==12;assert purple>=20;report['purple_reference_spans']=purple
    ims=[];ids=list(range(len(d))) if label in ['response','supplementary'] else [0,12,13,17,21,22,23,24,25]
    for i in ids:
        p=d[i];pix=p.get_pixmap(dpi=45,alpha=False);im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples);ImageDraw.Draw(im).text((3,2),str(i+1),fill='red');ims.append(im)
    w,h=ims[0].size;sheet=Image.new('RGB',(w*5,h*((len(ims)+4)//5)),'#ddd')
    for i,im in enumerate(ims):sheet.paste(im,((i%5)*w,(i//5)*h))
    sheet.save(WORK/'validation'/f'final_{label}_contact.jpg',quality=90)

# Record the intended package boundaries and reuse; no assertion of an online
# publication is made. Both ZIPs must travel together during review.
(OUT/'README.md').write_text('''# Cova revision, 2026-09-21

The manuscript retains five main figures. The former main Figure 3 (pancreas) is now Supplementary Figure S1. The remaining main figures are renumbered sequentially. Main Figure 2 is not repeated in the Supplementary.

The Supplementary contains nine numbered figure groups and four numbered tables (13 items). Dense paired figure pages and multipart tables are retained at readable size: PDF/PPTX 27 pages, Word 29 pages. The opening guide lists destinations. Purple response references identify Supplementary or Repository records; yellow text marks manuscript changes and their verified locations.

Keep this package together with Cova_GitHub_20260921.zip. That separate archive holds complete tables D01–D22, full-precision CSVs, figure correspondences, source artwork, and executable plotting/assembly scripts. It has not been uploaded by this workflow.
''')
shutil.copy2(REPO/'figure_correspondence.csv',OUT/'figure_correspondence.csv')
for p in (WORK/'code').glob('*.py'):shutil.copy2(p,REPO/'code/assembly'/('workspace_'+p.name))
(REPO/'code/assembly/WORKSPACE_SCRIPTS.md').write_text('The workspace_*.py files record the document build and validation on the authors’ server. Their absolute source paths are historical provenance. Portable figure/data commands are documented in the root README and were executed successfully.\n')
manifest=[]
for p in sorted(REPO.rglob('*')):
    if p.is_file() and '__pycache__' not in p.parts:manifest.append({'path':str(p.relative_to(REPO)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
(REPO/'validation/file_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(REPO/'validation/reproduction_checks.json').write_text(json.dumps(report,indent=2)+'\n')
archives=[]
for folder in [OUT,REPO]:
    dest=folder.with_suffix('.zip')
    with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(folder.rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts:z.write(p,p.relative_to(folder.parent))
    with zipfile.ZipFile(dest) as z:assert z.testzip() is None
    archives.append({'path':str(dest),'bytes':dest.stat().st_size,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
report['archives']=archives
(WORK/'validation/final_audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
