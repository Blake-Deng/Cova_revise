"""Validate and package the editable PowerPoint and its preview."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent/'vendor'))
import csv
import hashlib
import io
import json
import shutil
import subprocess
import zipfile
import xml.etree.ElementTree as ET
from pptx import Presentation
from pptx.util import Inches
from PIL import Image

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'draft/FIgures/20260426_Figures.pptx').is_file())
OUT=ROOT/'Cova-main/reviewer_work/editable_figures_20260911'
PPT=OUT/'20260911_Cova_Figures_editable.pptx'
PDF=PPT.with_suffix('.pdf')
checks=json.loads((OUT/'validation.json').read_text())
assert hashlib.sha256((ROOT/'draft/FIgures/20260426_Figures.pptx').read_bytes()).hexdigest()==checks['source_sha256']
with zipfile.ZipFile(PPT) as z:
    assert z.testzip() is None
    for name in z.namelist():
        if name.endswith(('.xml','.rels')):ET.fromstring(z.read(name))
    assert b'AlternateContent' not in z.read('ppt/slides/slide1.xml')

prs=Presentation(PPT)
edit=next(sh for sh in prs.slides[5].shapes if sh.has_text_frame and sh.text=='Graph iLISI')
old_left=edit.left
edit.left+=Inches(.1)
edit.text='EDITABILITY_CHECK'
buffer=io.BytesIO();prs.save(buffer);buffer.seek(0)
roundtrip=Presentation(buffer)
edited=next(sh for sh in roundtrip.slides[5].shapes if sh.has_text_frame and sh.text=='EDITABILITY_CHECK')
assert edited.left==old_left+Inches(.1)
assert not any(sh.has_text_frame and sh.text=='EDITABILITY_CHECK' for sh in Presentation(PPT).slides[5].shapes)
checks['native_text_edit_and_move_roundtrip']='pass (in-memory copy only)'
checks['original_pptx_unchanged']=True
checks['all_openxml_parts_parse']=True
info=subprocess.check_output(['pdfinfo',str(PDF)],text=True)
assert int(next(line.split(':',1)[1].strip() for line in info.splitlines() if line.startswith('Pages:')))==18
checks['pdf_pages']=18
for i in range(1,19):
    image=Image.open(OUT/f'preview/slide-{i:02}.png').convert('RGB')
    gray=image.convert('L')
    assert sum(gray.histogram()[:230])/(image.width*image.height)>.015
checks['nonblank_rendered_pages']=18
checks['visual_review']='All page families inspected; old formula fallbacks removed; original-page captions moved clear of figures; bar legends above plot area.'
(OUT/'validation.json').write_text(json.dumps(checks,indent=2))
code=OUT/'code';code.mkdir(exist_ok=True)
for name in ['build_presentation.py','umap_assets.R','finalize.py']:
    shutil.copy2(Path(__file__).parent/name,code/name)
shutil.copy2(ROOT/'Cova-main/reviewer_work/Cova_revision_review_pack_20260907/TABLES.xlsx',OUT/'TABLES.xlsx')
for suffix in ['pptx','pdf']:
    shutil.copy2(PPT.with_suffix('.'+suffix),ROOT/f'draft/FIgures/20260911_Figures_revision_editable.{suffix}')
manifest=[]
for p in sorted(OUT.rglob('*')):
    if p.is_file() and p.name!='delivery_manifest.csv':
        manifest.append({'file':str(p.relative_to(OUT)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
with (OUT/'delivery_manifest.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=['file','bytes','sha256']);w.writeheader();w.writerows(manifest)
archive=OUT.with_suffix('.zip')
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(OUT.rglob('*')):
        if p.is_file():z.write(p,str(Path(OUT.name)/p.relative_to(OUT)))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print('FINALIZED',PPT,'18 pages; native text edit/move roundtrip passed; original unchanged',flush=True)
