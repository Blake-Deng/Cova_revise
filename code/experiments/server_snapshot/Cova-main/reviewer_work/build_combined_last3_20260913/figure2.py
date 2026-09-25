"""Upgrade Figure 2 using the measured seven-method comparison and original style."""
from pathlib import Path
from copy import deepcopy
from io import BytesIO
from collections import Counter
import csv
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[3]
WORK = ROOT/'Cova-main/reviewer_work'
sys.path.insert(0, str(WORK/'build_editable_ppt/vendor'))
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR, MSO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN

SOURCE = ROOT/'draft/revision_20260912_11_weights/20260912_Cova_Figures_11_weights_editable.pptx'
OUT = ROOT/'draft/revision_20260913_figure2/20260913_Figure2_PBMC_editable.pptx'
source = Presentation(SOURCE)
prs = Presentation(SOURCE)
for sid in list(prs.slides._sldIdLst):
    prs.part.drop_rel(sid.rId)
    prs.slides._sldIdLst.remove(sid)
prs.slide_width, prs.slide_height = Inches(15), Inches(21+2/3)
s = prs.slides.add_slide(prs.slide_layouts[6])
s._element.set('showMasterSp', '0')
s.background.fill.solid()
s.background.fill.fore_color.rgb = RGBColor(255,255,255)
RED, GRAY, BLACK = 'CD5555', 'B3B3B3', '222222'
methods = ['cova','cca','rpca','harmony','mnn','scvi','scanorama']
names = ['Cova','CCA','RPCA','Harmony','fastMNN','scVI','Scanorama']

def text(shapes, x,y,w,h,value,size=14,color=BLACK,bold=False,align=PP_ALIGN.LEFT,name=None):
    sh=shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
    sh.name=name or value
    tf=sh.text_frame
    tf.word_wrap=False
    tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
    p=tf.paragraphs[0];p.text=value
    p.font.name='Arial';p.font.size=Pt(size);p.font.bold=bold
    p.font.color.rgb=RGBColor.from_string(color);p.alignment=align
    p.space_before=p.space_after=Pt(0)
    return sh

def rect(shapes,x,y,w,h,color=None,border='888888',oval=False):
    sh=shapes.add_shape(MSO_SHAPE.OVAL if oval else MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(max(h,.001)))
    if color:
        sh.fill.solid();sh.fill.fore_color.rgb=RGBColor.from_string(color)
    else:sh.fill.background()
    if border:
        sh.line.color.rgb=RGBColor.from_string(border);sh.line.width=Pt(.6)
    else:sh.line.fill.background()
    return sh

def line(shapes,x1,y1,x2,y2,color=BLACK,width=.7,dash=None):
    sh=shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Inches(x1),Inches(y1),Inches(x2),Inches(y2))
    sh.line.color.rgb=RGBColor.from_string(color);sh.line.width=Pt(width)
    if dash:sh.line.dash_style=dash
    return sh

def copy_panel(original,x,y,width,height,name,font_scale=1.7):
    group=s.shapes.add_group_shape();group.name=name
    xmin=min(z.left for z in original)/914400;ymin=min(z.top for z in original)/914400
    xmax=max(z.left+z.width for z in original)/914400;ymax=max(z.top+z.height for z in original)/914400
    sx,sy=width/(xmax-xmin),height/(ymax-ymin)
    for sh in original:
        element=deepcopy(sh._element)
        assert not element.xpath('.//@r:embed')
        prop=element.xpath('.//p:cNvPr')[0]
        prop.set('id',str(max(int(e.get('id')) for e in s._element.xpath('.//p:cNvPr'))+1))
        prop.set('name',name+'|'+sh.name)
        for e in element.iter():
            if e.tag.rsplit('}',1)[-1] in ('rPr','defRPr','endParaRPr') and e.get('sz'):
                e.set('sz',str(round(int(e.get('sz'))*font_scale)))
        group.shapes._spTree.insert_element_before(element,'p:extLst')
        new=group.shapes[-1]
        new.left=Inches(x+(sh.left/914400-xmin)*sx);new.top=Inches(y+(sh.top/914400-ymin)*sy)
        new.width=max(1,round(sh.width*sx));new.height=max(1,round(sh.height*sy))
        if sh.shape_type==MSO_SHAPE_TYPE.AUTO_SHAPE and sh.width<Inches(.1) and sh.height<Inches(.1):
            cy=new.top+new.height//2;new.height=new.width;new.top=cy-new.height//2
        if sh.has_text_frame:assert new.text==sh.text
    group.shapes._recalculate_extents()
    return group

text(s.shapes,.18,.15,.40,.43,'A',26,bold=True)
text(s.shapes,.76,.19,10.8,.30,'PBMC: seven-method comparison',20,bold=True)
text(s.shapes,.76,.59,13.5,.23,'10,434 cells | Nine platforms | 30 dimensions | Scaled scIB scores: higher is better',13)
metric_groups=[]
for i in range(4):
    originals=list(source.slides[5].shapes)[2+59*i:2+59*(i+1)]
    assert originals[0].text in ['Graph iLISI','Graph cLISI','Batch ASW','Cell-type ASW']
    metric_groups.append(copy_panel(originals,.55+(i%2)*7.22,1.04+(i//2)*3.14,6.68,2.96,'A_'+originals[0].text))

# Preserve the source line styles for all six method baselines.
baseline_shapes=[sh for sh in source.slides[5].shapes if sh.shape_type==MSO_SHAPE_TYPE.LINE and 6.55<=sh.top/914400<7.05]
assert len(baseline_shapes)==6
for i,(label,old) in enumerate(zip(names[1:],baseline_shapes)):
    x=.93+(i%3)*4.70;y=7.31+(i//3)*.34
    line(s.shapes,x,y+.10,x+.64,y+.10,'666666',1.0,old.line.dash_style)
    text(s.shapes,x+.82,y,3.4,.24,label,13)

pack=WORK/'Cova_revision_review_pack_20260907'
with (pack/'01_method_comparison/tables/combined_metrics.csv').open() as f:
    data={r['method']:r for r in csv.DictReader(f) if r['dataset']=='PBMC'}
fields=['iLISI','cLISI','ASW_batch','ASW_celltype']
headers=['Method','iLISI','cLISI','Batch ASW','Cell-type ASW']
table=s.shapes.add_table(8,5,Inches(.74),Inches(8.15),Inches(13.68),Inches(2.16))
table.name='A_summary_table_from_slide_6'
table.table.columns[0].width=Inches(3.12)
for j in range(1,5):table.table.columns[j].width=Inches(2.64)
table_values=[headers]
for i,(method,label) in enumerate(zip(methods,names)):
    table_values.append([label+(' (w = 0.5)' if method=='cova' else '')]+[f'{float(data[method][m]):.4f}' for m in fields])
for i,row in enumerate(table_values):
    for j,value in enumerate(row):
        cell=table.table.cell(i,j);cell.text=value
        cell.margin_left=Inches(.08);cell.margin_right=Inches(.04)
        cell.margin_top=Inches(.025);cell.margin_bottom=Inches(.015)
        cell.fill.solid();cell.fill.fore_color.rgb=RGBColor.from_string('EAEAEA' if i==0 else 'FFFFFF')
        for p in cell.text_frame.paragraphs:
            p.font.name='Arial';p.font.size=Pt(12.8);p.font.bold=i==0
            p.font.color.rgb=RGBColor.from_string(RED if i==1 else BLACK)
            p.alignment=PP_ALIGN.LEFT if j==0 else PP_ALIGN.CENTER
        # Explicit borders preserve the author's understated gray grid.
        from pptx.oxml.xmlchemy import OxmlElement
        tcpr=cell._tc.get_or_add_tcPr()
        for edge in ('lnL','lnR','lnT','lnB'):
            ln=OxmlElement('a:'+edge);ln.set('w','6350')
            fill=OxmlElement('a:solidFill');rgb=OxmlElement('a:srgbClr');rgb.set('val','999999')
            fill.append(rgb);ln.append(fill);tcpr.append(ln)
text(s.shapes,.77,10.43,13.6,.22,'Red curve: Cova, w = 0.0-1.0 in steps of 0.1. The summary table reports Cova at w = 0.5.',12,color='555555')

text(s.shapes,.18,10.99,.40,.43,'B',26,bold=True)
text(s.shapes,1.82,11.13,1.36,.26,'Batch',15,bold=True,align=PP_ALIGN.CENTER)
text(s.shapes,3.93,11.13,1.36,.26,'Cell type',15,bold=True,align=PP_ALIGN.CENTER)
images={}
old_shapes=list(source.slides[6].shapes)
for i,(method,label) in enumerate(zip(methods,names)):
    y=11.62+i*1.33
    group=s.shapes.add_group_shape();group.name='B_'+label+'_paired_UMAP'
    text(group.shapes,.43,y+.48,1.32,.25,label,14,RED if i==0 else BLACK,bold=i==0)
    for j,key in enumerate(['batch','celltype']):
        blob=old_shapes[3+6*i+3*j].image.blob
        x=1.83+j*2.11
        pic=group.shapes.add_picture(BytesIO(blob),Inches(x),Inches(y),width=Inches(1.24),height=Inches(1.24))
        pic.name=f'B_{method}_{key}'
        rect(group.shapes,x,y,1.24,1.24,border=RED if method=='cova' else 'CCCCCC')
        images[pic.name]=hashlib.sha256(blob).hexdigest()
    group.shapes._recalculate_extents()

with (WORK/'editable_figures_20260911/assets/UMAP_legends.csv').open() as f:
    legends=[r for r in csv.DictReader(f) if r['dataset']=='PBMC']
for key,x,title in [('batch',6.4,'Batches'),('celltype',10.6,'Cell types')]:
    text(s.shapes,x,11.18,4.0,.27,title,15,bold=True)
    rows=[r for r in legends if r['key']==key]
    for i,r in enumerate(rows):
        yy=11.70+i*.35
        rect(s.shapes,x,yy+.065,.105,.105,r['color'].lstrip('#'),None,oval=True)
        text(s.shapes,x+.19,yy,3.95,.23,r['label'],12.3)

text(s.shapes,6.13,15.83,.40,.43,'C',26,bold=True)
text(s.shapes,6.78,15.90,7.8,.30,'Running Time (seconds)',19,bold=True)
text(s.shapes,6.78,16.28,7.8,.25,'Original runtime benchmark',15,bold=True)
text(s.shapes,6.78,16.62,7.8,.23,'PBMC: nine platforms, 10,434 cells',12.5,color='555555')
runtime=[('Cova',2),('Harmony',36),('fastMNN',75),('RPCA',195),('CCA',474)]
original_times=[source.slides[1].shapes[[sh.shape_id for sh in source.slides[1].shapes].index(sid)].text for sid in [61,63,64,65,66]]
assert original_times==[str(v)+'s' for _,v in runtime]
runtime_group=s.shapes.add_group_shape();runtime_group.name='C_original_runtime_native_bars'
px,py,pw,ph=7.02,17.15,7.20,3.18
line(runtime_group.shapes,px,py,px,py+ph)
line(runtime_group.shapes,px,py+ph,px+pw,py+ph)
for tick in range(0,501,100):
    yy=py+ph-tick/500*ph
    line(runtime_group.shapes,px-.05,yy,px,yy)
    text(runtime_group.shapes,6.30,yy-.11,.57,.23,str(tick),12,align=PP_ALIGN.RIGHT)
for i,(method,value) in enumerate(runtime):
    bw=.82;xx=px+.24+i*1.41;bh=value/500*ph
    bar=rect(runtime_group.shapes,xx,py+ph-bh,bw,bh,RED if i==0 else GRAY,BLACK)
    bar.name='runtime_bar_'+method
    text(runtime_group.shapes,xx-.12,py+ph-bh-.29,bw+.24,.25,str(value)+' s',13,bold=i==0,align=PP_ALIGN.CENTER,name='runtime_value_'+method)
    text(runtime_group.shapes,xx-.30,py+ph+.18,bw+.60,.23,method,12.3,align=PP_ALIGN.CENTER)
runtime_group.shapes._recalculate_extents()
text(s.shapes,6.55,20.98,8.0,.23,'Historical timings; not matched to the new scIB benchmark.',12,color='555555')
s.notes_slide.notes_text_frame.text=(
    'Figure 2. Expanded PBMC evaluation. A: measured seven-method comparison from source slide 6, '
    'using scaled scIB iLISI, cLISI, batch ASW and cell-type ASW (higher is better). '
    'All four Cova curves retain eleven measured weights and their original three-decimal labels; '
    'the native summary table retains four-decimal values at Cova weight 0.5. '
    'B: fourteen unchanged author-R UMAP image layers from source slide 7; seven methods in rows, '
    'batch at left and cell type at right. Legends, row labels and frames are editable. '
    'Point clouds remain image layers. C: original runtime benchmark, transcribed and verified against '
    'original Figure 2: Cova 2 s; Harmony 36 s; fastMNN 75 s; RPCA 195 s; CCA 474 s. '
    'Historical timings were not remeasured under the new scIB benchmark, and no timing for scVI '
    'or Scanorama is inferred. All metric curves, table cells, runtime bars and text are editable. '
    'The historical raw metrics from slide 2 are not used in panel A. Source: '+str(SOURCE)
)
OUT.parent.mkdir(exist_ok=True)
prs.save(OUT)
check=Presentation(OUT);assert len(check.slides)==1
def walk(shapes):
    for sh in shapes:
        yield sh
        if sh.shape_type==MSO_SHAPE_TYPE.GROUP:yield from walk(sh.shapes)
all_shapes=list(walk(check.slides[0].shapes))
actual_images={sh.name:hashlib.sha256(sh.image.blob).hexdigest() for sh in all_shapes if sh.shape_type==MSO_SHAPE_TYPE.PICTURE}
assert actual_images==images and len(images)==14
actual_values={sh.name.split('|',1)[1]:sh.text for sh in all_shapes if '|line_value|' in sh.name}
expected_values={sh.name:sh.text for sh in source.slides[5].shapes if sh.name.startswith('line_value|')}
assert actual_values==expected_values and len(actual_values)==44
for sh in all_shapes:
    assert sh.left>=0 and sh.top>=0 and sh.left+sh.width<=check.slide_width and sh.top+sh.height<=check.slide_height,(sh.name,sh.left/914400,sh.top/914400)
actual_table=next(sh for sh in all_shapes if sh.has_table).table
assert [[c.text for c in row.cells] for row in actual_table.rows]==table_values
ids=[e.get('id') for e in check.slides[0]._element.xpath('.//p:cNvPr')]
assert len(ids)==len(set(ids))
report={'status':'complete','slides':1,'metric_panels':4,'curve_labels_preserved':44,
        'summary_table_rows':7,'unchanged_UMAP_images':14,'runtime_seconds':dict(runtime),
        'runtime_labeled_historical':True,'metric_and_runtime_shapes_editable':True,
        'umap_image_sha256':images,'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        'pptx_sha256':hashlib.sha256(OUT.read_bytes()).hexdigest()}
(Path(__file__).parent/'figure2_validation.json').write_text(json.dumps(report,indent=2))
print('COMPLETE',OUT)
print('4 metric panels; 7-method native table; 14 unchanged UMAP layers; 5 verified historical runtime bars.')
