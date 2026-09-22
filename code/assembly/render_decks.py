"""Export exact assembled native decks and restore original raster resolution."""
from pathlib import Path
from io import BytesIO
import argparse,subprocess,json
from concurrent.futures import ThreadPoolExecutor
from pptx import Presentation
from PIL import Image,ImageChops,ImageStat
import fitz
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/figure_decks'
def pictures(shapes):
    for s in shapes:
        if s.shape_type==13:yield s
        elif s.shape_type==6:yield from pictures(s.shapes)
def thumb(im):
    im=im.convert('RGBA');bg=Image.new('RGBA',im.size,'white');bg.alpha_composite(im)
    return bg.convert('RGB').resize((48,48))
def restore(pptx,pdf):
    p=Presentation(pptx);d=fitz.open(pdf);records=[];sources={};before=[page.get_text() for page in d]
    for line in subprocess.check_output(['pdfimages','-list',str(pdf)],text=True).splitlines():
        f=line.split()
        if len(f)>11 and f[2]=='image':records.append((int(f[0])-1,int(f[10])))
    restored=0
    for page,xref in records:
        if pptx.name=='Main_figures_editable.pptx' and page in [0,2,3,4]:continue
        if page not in sources:
            sh=list(pictures(p.slides[page].shapes))
            sources[page]=[(s,thumb(Image.open(BytesIO(s.image.blob)))) for s in sh]
        im=Image.open(BytesIO(d.extract_image(xref)['image']));t=thumb(im)
        errors=[sum(ImageStat.Stat(ImageChops.difference(t,q)).mean)/3 for s,q in sources[page]]
        j=min(range(len(errors)),key=errors.__getitem__);assert errors[j]<10,(page,xref,errors[j])
        im=Image.open(BytesIO(sources[page][j][0].image.blob)).convert('RGBA')
        background=Image.new('RGBA',im.size,'white');background.alpha_composite(im);im=background.convert('RGB')
        d.update_object(xref,f'<< /Type /XObject /Subtype /Image /Width {im.width} /Height {im.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 >>')
        d.update_stream(xref,im.tobytes(),compress=True)
        restored+=1
    assert [page.get_text() for page in d]==before
    tmp=pdf.with_suffix('.hd.pdf');d.save(tmp,garbage=4,deflate=True);d.close();tmp.replace(pdf)
    if pptx.name=='Main_figures_editable.pptx':
        exported=fitz.open(pdf);original=fitz.open(ROOT/'source/preserved_main_artwork.pdf');merged=fitz.open()
        original_pages={0:0,2:3,3:4,4:5}
        for i in range(5):
            source=original if i in original_pages else exported
            page=original_pages.get(i,i);merged.insert_pdf(source,from_page=page,to_page=page)
        tmp=pdf.with_suffix('.original.pdf');merged.save(tmp,garbage=4,deflate=True);merged.close();exported.close();original.close();tmp.replace(pdf)
    return restored
def render(pptx,png=False):
    profile='file:///tmp/cova_figures_'+pptx.stem
    subprocess.run(['libreoffice','-env:UserInstallation='+profile,'--headless','--convert-to','pdf','--outdir',str(pptx.parent),str(pptx)],check=True)
    pdf=pptx.with_suffix('.pdf');count=restore(pptx,pdf)
    if png:
        dest=pptx.parent/pptx.stem;dest.mkdir(exist_ok=True)
        for i,p in enumerate(fitz.open(pdf)):p.get_pixmap(dpi=600,alpha=False).save(str(dest/f'page_{i+1:02d}.png'))
    return {'pptx':pptx.name,'restored_rasters':count}
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--png',action='store_true');args=parser.parse_args()
    with ThreadPoolExecutor(max_workers=3) as pool:result=list(pool.map(lambda p:render(p,args.png),sorted(OUT.glob('*.pptx'))))
    (OUT/'render_audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
