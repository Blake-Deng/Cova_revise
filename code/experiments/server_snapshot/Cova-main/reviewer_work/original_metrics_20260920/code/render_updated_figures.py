"""Render the updated editable PPTX, then use those exact pages in the response."""
from pathlib import Path
import subprocess,json,sys,hashlib
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[4]
OUT=ROOT/'draft/response_letter_20260920_original_metrics'
sys.path.insert(0,'/tmp/cova_pdf_label_vendor_fast')
sys.path.insert(0,str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'))
import fitz
from PIL import Image,ImageChops,ImageStat
from pptx import Presentation
ppt=OUT/'presentation/20260920_Cova_Figures_original_metrics_editable.pptx'
pdf=ppt.with_suffix('.pdf')
if not pdf.exists() or pdf.stat().st_mtime<ppt.stat().st_mtime:
 subprocess.run(['libreoffice','-env:UserInstallation=file:///tmp/cova_original_metrics_lo','--headless','--convert-to','pdf','--outdir',str(ppt.parent),str(ppt)],check=True)
assert pdf.exists()
rendered=fitz.open(pdf);original=fitz.open(ROOT/'20260426_Figures_revision.pdf')
assert len(rendered)==len(original)==9
def pictures(shapes):
 for sh in shapes:
  if sh.shape_type==13:yield sh
  if sh.shape_type==6:yield from pictures(sh.shapes)
def sample(blob):
 im=Image.open(BytesIO(blob)).convert('RGBA');bg=Image.new('RGBA',im.size,'white');bg.alpha_composite(im)
 return bg.convert('RGB').resize((48,48),Image.Resampling.LANCZOS)
presentation=Presentation(ppt);restored=[]
for sn in [2,3]:
 source_pics=list(pictures(presentation.slides[sn-1].shapes));thumbs=[sample(sh.image.blob) for sh in source_pics]
 page=rendered[sn-1];images=page.get_image_info(xrefs=True)
 assert len(images)==len(source_pics)
 for i,record in enumerate(images):
  thumbnail=sample(rendered.extract_image(record['xref'])['image'])
  differences=[sum(ImageStat.Stat(ImageChops.difference(thumbnail,t)).mean)/3 for t in thumbs]
  ranked=sorted(range(len(differences)),key=differences.__getitem__)
  assert ranked[0]==i and differences[i]<2 and differences[ranked[1]]>3,(sn,i,differences)
  page.replace_image(record['xref'],stream=source_pics[i].image.blob)
  restored.append(dict(slide=sn,picture=i,source_pixels=list(source_pics[i].image.size),
                       source_sha256=hashlib.sha256(source_pics[i].image.blob).hexdigest()))
# PyMuPDF's image replacement inserts an invisible dummy occurrence; clean
# resources before extracting pages and retain the original placement geometry.
merged=fitz.open()
for i in range(9):merged.insert_pdf(original if i+1 in [1,4,5,7] else rendered,from_page=i,to_page=i)
temporary=pdf.with_suffix('.final.pdf');merged.save(temporary,garbage=4,deflate=True);merged.close();rendered.close();temporary.replace(pdf)
mapping=[('R1_PBMC_uploaded',2),('R2_pancreas_uploaded',3),('R3_L2_PBMC',8),('R4_L2_pancreas',9),('R5_weight_sensitivity',6)]
source=fitz.open(pdf)
for sn in [2,3]:
 for image_record in source[sn-1].get_image_info(xrefs=True):
  if image_record['bbox'][0]!=image_record['bbox'][2] and image_record['bbox'][1]!=image_record['bbox'][3]:
   assert image_record['width']==800 and image_record['height']==800
(OUT/'validation/umap_original_pixels.json').write_text(json.dumps(restored,indent=2)+'\n')
for stem,sn in mapping:
 page=fitz.open();page.insert_pdf(source,from_page=sn-1,to_page=sn-1);page.save(OUT/'figures'/f'{stem}.pdf',garbage=4,deflate=True);page.close()
source.close()
def render(item):
 stem,sn=item
 img=OUT/'figures'/f'{stem}.png'
 document=fitz.open(OUT/'figures'/f'{stem}.pdf')
 document[0].get_pixmap(dpi=600,alpha=False).save(img)
 document.close()
 with Image.open(img) as im:
  pixels=list(im.size)
  im.thumbnail((800,1200));im.convert('RGB').save(OUT/'validation'/f'{stem}_preview.jpg',quality=90)
 return dict(figure=stem.split('_')[0],pptx=ppt.name,slide=sn,source_pdf=stem+'.pdf',render_dpi=600,pixels=pixels,png_sha256=hashlib.sha256(img.read_bytes()).hexdigest())
with ThreadPoolExecutor(max_workers=3) as pool:records=list(pool.map(render,mapping))
(OUT/'validation/hd_image_sources.json').write_text(json.dumps(records,indent=2)+'\n')
print(json.dumps(records,indent=2))
