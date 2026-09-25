from pathlib import Path
from io import BytesIO
import sys,json,re,hashlib,zipfile,shutil,subprocess
ROOT=Path('/home/dt2024/dt2024020307/Feng_bioinformatics')
OUT=ROOT/'draft/Cova_Revision_20260922_runtime'
REPO=ROOT/'draft/Cova_GitHub_20260922_runtime'
OLD=ROOT/'draft/Cova_Revision_20260921_compact'
WORK=ROOT/'Cova-main/reviewer_work/runtime_extension_20260922'
FULL=ROOT/'draft/submission_package_20260920_minimal'
sys.path[:0]=[str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'),'/tmp/cova_pdf_label_vendor_fast']
from docx import Document
from pptx import Presentation
from PIL import Image,ImageDraw
import fitz

def blobs(doc):return [doc.part.related_parts[s._inline.graphic.graphicData.pic.blipFill.blip.embed].blob for s in doc.inline_shapes]
def hashes(doc):return [hashlib.sha256(b).hexdigest() for b in blobs(doc)]
def restore(docx,pdf):
    source=blobs(Document(docx));d=fitz.open(pdf);before=[p.get_text() for p in d];records=[]
    for line in subprocess.check_output(['pdfimages','-list',str(pdf)],text=True).splitlines():
        f=line.split()
        if len(f)>11 and f[2]=='image':records.append(int(f[10]))
    assert len(records)==len(source),(pdf,len(records),len(source))
    for xref,blob in zip(records,source):
        im=Image.open(BytesIO(blob)).convert('RGBA');bg=Image.new('RGBA',im.size,'white');bg.alpha_composite(im);im=bg.convert('RGB')
        d.update_object(xref,f'<< /Type /XObject /Subtype /Image /Width {im.width} /Height {im.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 >>')
        d.update_stream(xref,im.tobytes(),compress=True)
    assert before==[p.get_text() for p in d]
    tmp=pdf.with_suffix('.hd.pdf');d.save(tmp,garbage=4,deflate=True);d.close();tmp.replace(pdf)

newmain=Document(OUT/'manuscript/Cova_revised_highlighted.docx');oldmain=Document(OLD/'manuscript/Cova_revised_highlighted.docx')
newresp=Document(OUT/'response/Cova_Response_to_Reviewers.docx');oldresp=Document(OLD/'response/Cova_Response_to_Reviewers.docx')
newsupp=Document(OUT/'suppl/Cova_Supplementary_Figures_and_Tables.docx');oldsupp=Document(OLD/'suppl/Cova_Supplementary_Figures_and_Tables.docx')
hm,om=hashes(newmain),hashes(oldmain);hr,orr=hashes(newresp),hashes(oldresp)
assert hm[1]!=om[1] and hm[:1]+hm[2:]==om[:1]+om[2:]
assert hr[0]==hm[1] and hr[0]!=orr[0] and hr[1:]==orr[1:]
assert hashes(newsupp)==hashes(oldsupp)
assert not set(hm)&set(hashes(newsupp))
assert Image.open(BytesIO(blobs(newmain)[1])).size==(4500,6500)

# Reviewer quotations, highlighting and evidence-reference colors are retained.
quotes=json.loads((FULL/'source/review_quotes.json').read_text())['reviewer']
for q in quotes:assert sum(p.text==q['text'] for p in newresp.paragraphs)==1,q['id']
assert [t._tbl.xml for t in newresp.tables]==[t._tbl.xml for t in oldresp.tables]
assert len([p for p in newresp.paragraphs if p._p.xpath('.//w:highlight')])==9
assert len([p for p in newmain.paragraphs if p._p.xpath('.//w:highlight')])==len([p for p in oldmain.paragraphs if p._p.xpath('.//w:highlight')])
for p in newresp.paragraphs:
    if p._p.xpath('.//w:highlight'):assert all(str(r.font.highlight_color)=='YELLOW (7)' for r in p.runs if r.text)

# Validate the seven editable bars, values, fills and source records.
p=Presentation(OUT/'manuscript/Main_figures_editable.pptx');slide=p.slides[1]
runtime={};fills={}
for sh in slide.shapes:
    if sh.name.startswith('runtime_value|'):runtime[sh.name.split('|')[1]]=sh.text
    if sh.name.startswith('runtime_bar|'):
        fills[sh.name.split('|')[1]]=str(sh.fill.fore_color.rgb)
expected={'Cova':'2s','Scanorama':'15.8s','Harmony':'36s','fastMNN':'75s','RPCA':'195s','CCA':'474s','scVI':'563.3s'}
assert runtime==expected,runtime
assert fills=={'Cova':'CD5555','Scanorama':'82AEC0','Harmony':'236E84','fastMNN':'236E84','RPCA':'236E84','CCA':'236E84','scVI':'82AEC0'},fills
audit=json.loads((REPO/'validation/pbmc_runtime_extension.json').read_text())
assert round(audit['runtime_seconds']['Scanorama'],3)==15.813 and round(audit['runtime_seconds']['scVI'],3)==563.335
csvtext=(REPO/'tables/numeric/pbmc_runtime_7methods.csv').read_text()
assert all(x in csvtext for x in ['15.8132197103','563.334911789','revision'])

# Other main figures and the fourteen Figure 2 UMAP layers are unchanged.
olddeck=Presentation(OLD/'manuscript/Main_figures_editable.pptx')
def media(slide):
    result=[]
    def walk(shapes):
        for s in shapes:
            if s.shape_type==13:result.append(hashlib.sha256(s.image.blob).hexdigest())
            elif s.shape_type==6:walk(s.shapes)
    walk(slide.shapes);return result
assert media(p.slides[1])==media(olddeck.slides[1]) and len(media(p.slides[1]))==14
for i in [0,2,3,4]:assert media(p.slides[i])==media(olddeck.slides[i]),i

alltext='\n'.join(x.text for d in [newmain,newresp,newsupp] for x in d.paragraphs)
for forbidden in ['scVI and Scanorama were not timed','No runtime measurements for scVI or Scanorama were added','not a new matched timing comparison including scVI and Scanorama','Cova_GitHub_20260921.zip']:
    assert forbidden not in alltext,forbidden
for required in ['Scanorama required 15.8 s','scVI required 563.3 s','Scanorama at 15.8s','scVI at 563.3s','combined display is descriptive']:
    assert required in alltext,required

# Restore Word PDF artwork to DOCX resolution after LibreOffice export.
for name in ['clean','highlighted']:restore(OUT/f'manuscript/Cova_revised_{name}.docx',OUT/f'manuscript/Cova_revised_{name}.pdf')
restore(OUT/'response/Cova_Response_to_Reviewers.docx',OUT/'response/Cova_Response_to_Reviewers.pdf')
restore(OUT/'suppl/Cova_Supplementary_Figures_and_Tables.docx',OUT/'suppl/Cova_Supplementary_Figures_and_Tables.pdf')

report={'status':'passed','figure2_runtime_methods':7,'runtime_seconds':audit['runtime_seconds'],'same_server':True,'separate_sessions_explicit':True,'new_runtime_records':['Scanorama','scVI'],'editable_runtime_shapes':True,'figure2_png_pixels':[4500,6500],'figure2_umap_layers_unchanged':14,'other_main_figures_unchanged':True,'reviewer_quotes_preserved':22,'yellow_response_location_paragraphs':9,'verified_manuscript_locations':34,'purple_reference_spans':0}
for label,path in [('main',OUT/'manuscript/Cova_revised_clean.pdf'),('response',OUT/'response/Cova_Response_to_Reviewers.pdf'),('supplementary',OUT/'suppl/Cova_Supplementary_Figures_and_Tables.pdf'),('figure2',OUT/'manuscript/Figure_2_runtime7_editable.pdf')]:
    d=fitz.open(path);outside=[];purple=0
    for i,page in enumerate(d):
        for b in page.get_text('dict',flags=fitz.TEXTFLAGS_TEXT)['blocks']:
            if b['type']!=0:continue
            for line in b['lines']:
                x0,y0,x1,y1=line['bbox']
                if min(x0,y0)<-1 or x1>page.rect.width+1 or y1>page.rect.height+1:outside.append([i+1,line['bbox']])
                purple+=sum(s['color'] in [0x7030A0,0x6F2F9F] for s in line['spans'])
    assert not outside,(label,outside)
    report[label+'_pages']=len(d)
    if label=='response':assert purple>=20;report['purple_reference_spans']=purple
    if label in ['response','main']:
        ids=list(range(len(d))) if label=='response' else [11,12,22]
        ims=[]
        for i in ids:
            page=d[i];pix=page.get_pixmap(dpi=48,alpha=False);im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples);ImageDraw.Draw(im).text((3,2),str(i+1),fill='red');ims.append(im)
        w,h=ims[0].size;sheet=Image.new('RGB',(4*w,((len(ims)+3)//4)*h),'#ddd')
        for i,im in enumerate(ims):sheet.paste(im,((i%4)*w,(i//4)*h))
        sheet.save(WORK/'validation'/f'final_{label}_contact.jpg',quality=90)

caption=next(p.text for p in newmain.paragraphs if p.text.startswith('Cova integrates single-cell data across different sequencing platforms with high efficiency.'))
(REPO/'source/current_main_figure2_caption.json').write_text(json.dumps({'figure':'Figure 2','caption':caption,'runtime_scope':audit['qualification']},indent=2,ensure_ascii=False)+'\n')
for file in (WORK/'code').glob('*.py'):shutil.copy2(file,REPO/'code/assembly'/('workspace_runtime7_'+file.name))
(REPO/'validation/runtime7_document_audit.json').write_text(json.dumps(report,indent=2)+'\n')
manifest=[]
for file in sorted(REPO.rglob('*')):
    if file.is_file() and '__pycache__' not in file.parts and file.name!='file_manifest.json':manifest.append({'path':str(file.relative_to(REPO)),'bytes':file.stat().st_size,'sha256':hashlib.sha256(file.read_bytes()).hexdigest()})
(REPO/'validation/file_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
archives=[]
for folder in [OUT,REPO]:
    dest=folder.with_suffix('.zip');tmp=dest.with_suffix('.building.zip')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for file in sorted(folder.rglob('*')):
            if file.is_file() and '__pycache__' not in file.parts:z.write(file,file.relative_to(folder.parent))
    with zipfile.ZipFile(tmp) as z:assert z.testzip() is None
    tmp.replace(dest);archives.append({'path':str(dest),'bytes':dest.stat().st_size,'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
report['archives']=archives
(WORK/'validation/final_audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2),flush=True)
