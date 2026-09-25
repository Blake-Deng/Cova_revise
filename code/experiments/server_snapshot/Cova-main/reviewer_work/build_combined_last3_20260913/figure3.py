"""Build a portrait Figure 3 from the matched pancreas experiments.

All metric plots are copied as native editable shapes; selected UMAP point
clouds retain the exact image blobs generated with the author's R code.
"""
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
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE_TYPE, MSO_SHAPE

SOURCE = ROOT/'draft/revision_20260912_11_weights/20260912_Cova_Figures_11_weights_editable.pptx'
DEST = ROOT/'draft/revision_20260913_figure3'
DEST.mkdir(exist_ok=True)
OUT = DEST/'20260913_Figure3_Pancreas_editable.pptx'
SUPP = DEST/'20260913_Figure3_Supplementary_editable.pptx'
ASSETS = WORK/'editable_figures_20260911_v2/assets'
MATCHED = WORK/'reviewer_1b_matched_overlap/full'
RED, GRAY, BLACK = 'CD5555','B3B3B3','222222'
METHODS = ['cova','cca','rpca','harmony','mnn','scvi','scanorama','pca']
NAMES = ['Cova','CCA','RPCA','Harmony','fastMNN','scVI','Scanorama','PCA']
METRICS = ['iLISI','cLISI','ASW_batch','ASW_celltype','isolated_F1','isolated_ASW']

def read(path):
    with path.open() as handle:return list(csv.DictReader(handle))

aggregate = read(MATCHED/'aggregate_metrics.csv')
per_type = read(MATCHED/'per_celltype_metrics.csv')
assert len(aggregate)==16 and all(int(r['dimensions'])==50 for r in aggregate)
source = Presentation(SOURCE)
prs = Presentation(SOURCE)
for sid in list(prs.slides._sldIdLst):
    prs.part.drop_rel(sid.rId);prs.slides._sldIdLst.remove(sid)
prs.slide_width,prs.slide_height = Inches(15), Inches(21+2/3)
s = prs.slides.add_slide(prs.slide_layouts[6])
s._element.set('showMasterSp','0')
s.background.fill.solid();s.background.fill.fore_color.rgb=RGBColor(255,255,255)

def text(shapes,x,y,w,h,value,size=12,color=BLACK,bold=False,align=PP_ALIGN.LEFT):
    sh=shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));sh.name=value
    tf=sh.text_frame;tf.word_wrap=True
    tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
    p=tf.paragraphs[0];p.text=value
    p.font.name='Arial';p.font.size=Pt(size);p.font.bold=bold
    p.font.color.rgb=RGBColor.from_string(color);p.alignment=align
    p.space_before=p.space_after=Pt(0)
    return sh

def rect(shapes,x,y,w,h,color=None,border='CCCCCC',oval=False):
    sh=shapes.add_shape(MSO_SHAPE.OVAL if oval else MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h))
    if color:sh.fill.solid();sh.fill.fore_color.rgb=RGBColor.from_string(color)
    else:sh.fill.background()
    if border:sh.line.color.rgb=RGBColor.from_string(border);sh.line.width=Pt(.6)
    else:sh.line.fill.background()
    return sh

panel_manifest=[]
def copy_metric_panel(sn,index,x,y,w,h,group_name,title=None):
    original=list(source.slides[sn-1].shapes)[2+32*index:2+32*(index+1)]
    assert len(original)==32 and original[0].has_text_frame
    xmin=min(z.left for z in original)/914400;ymin=min(z.top for z in original)/914400
    xmax=max(z.left+z.width for z in original)/914400;ymax=max(z.top+z.height for z in original)/914400
    sx,sy=w/(xmax-xmin),h/(ymax-ymin)
    group=s.shapes.add_group_shape();group.name=group_name
    expected=[]
    for i,sh in enumerate(original):
        assert sh.shape_type!=MSO_SHAPE_TYPE.PICTURE
        element=deepcopy(sh._element)
        prop=element.xpath('.//p:cNvPr')[0]
        prop.set('id',str(max(int(e.get('id')) for e in s._element.xpath('.//p:cNvPr'))+1))
        prop.set('name',group_name+'|'+sh.name)
        for e in element.iter():
            if e.tag.rsplit('}',1)[-1] in ('rPr','defRPr','endParaRPr') and e.get('sz'):
                e.set('sz',str(round(int(e.get('sz'))*1.25)))
        group.shapes._spTree.insert_element_before(element,'p:extLst')
        clone=group.shapes[-1]
        clone.left=Inches(x+(sh.left/914400-xmin)*sx);clone.top=Inches(y+(sh.top/914400-ymin)*sy)
        clone.width=max(1,round(sh.width*sx));clone.height=max(1,round(sh.height*sy))
        if sh.has_text_frame:
            value=title if i==0 and title else sh.text
            if i==0 and title:
                for p in clone.text_frame.paragraphs:
                    for run in p.runs:run.text=value
            assert clone.text==value
            expected.append(value)
        # Bars retain their scaled source height and width, including scores near zero.
    group.shapes._recalculate_extents()
    panel_manifest.append({'name':group_name,'source_slide':sn,'source_panel_index':index,
                           'expected_text':expected,'source_title':original[0].text})
    return original

def section(letter,title,y,sub):
    text(s.shapes,.16,y,.4,.35,letter,23,bold=True)
    text(s.shapes,.72,y+.025,13.8,.30,title,17,bold=True)
    text(s.shapes,.72,y+.40,13.8,.27,sub,12)

text(s.shapes,.45,.16,14.1,.37,'Pancreas: matched integration and controlled population overlap',20,bold=True)
text(s.shapes,.45,.61,14.1,.23,'Fixed 2,000 genes and 50 dimensions | Cova w = 0.1 | Aggregate metrics: higher is better',12,color='555555')

score_records=[]
for letter,scenario,sn,header_y,plot_y,title,sub in [
    ('A','full',8,1.0,1.78,'Overall matched benchmark',
     '16,382 cells | 9 tech batches | 14 cell types | 7 integration methods + unintegrated PCA'),
    ('B','controlled',9,6.15,6.95,'Controlled population overlap',
     '13,755 cells | 2 batch-exclusive types | 2 shared across all batches | 10 partially overlapping types')]:
    section(letter,title,header_y,sub)
    lookup={r['method']:r for r in aggregate if r['scenario']==scenario}
    for i,metric in enumerate(METRICS):
        original=copy_metric_panel(sn,i,.32+(i%3)*4.90,plot_y+(i//3)*2.07,4.63,1.90,f'{letter}_{scenario}_{metric}')
        original_text=[sh.text for sh in original if sh.has_text_frame and sh.text]
        # Exact source label sequence includes one score for each method.
        actual_scores=[original_text[5+2*j] for j in range(8)]
        expected_scores=[f'{float(lookup[m][metric]):.3f}' for m in METHODS]
        assert actual_scores==expected_scores,(letter,metric,actual_scores,expected_scores)
        for method,value in zip(METHODS,expected_scores):
            score_records.append({'panel':letter,'scenario':scenario,'metric':metric,'method':method,
                                  'value':lookup[method][metric],'display':value})
text(s.shapes,.73,5.85,13.8,.22,'Isolated-label scores in A concern seven T cells; the isolated populations differ between A and B.',10.6,color='555555')
text(s.shapes,.73,11.01,13.8,.22,'Constructed retention test: acinar only in celseq; delta only in celseq2; gamma retained in celseq2 and inDrop1-4.',10.6,color='555555')

text(s.shapes,.16,11.38,.40,.35,'C',23,bold=True)
text(s.shapes,.72,11.40,13.8,.30,'Selected UMAPs',17,bold=True)
images={}
for col,(scenario,method,title,sn,picture_indices) in enumerate([
    ('full','cova','Cova | full input',10,[3,6]),
    ('full','scvi','scVI | full input',10,[33,36]),
    ('controlled','cova','Cova | controlled overlap',11,[3,6])]):
    x=.54+col*4.89
    text(s.shapes,x,11.89,4.1,.24,title,13.2,bold=True,align=PP_ALIGN.CENTER)
    group=s.shapes.add_group_shape();group.name=f'C_{scenario}_{method}_paired_UMAP'
    for j,(kind,label) in enumerate([('batch','Batch'),('celltype','Cell type')]):
        xx=x+.36+j*2.12
        text(group.shapes,xx,12.23,1.56,.21,label,11,align=PP_ALIGN.CENTER)
        asset=ASSETS/f'{scenario}_{method}_{kind}.png'
        blob=source.slides[sn-1].shapes[picture_indices[j]].image.blob
        assert hashlib.sha256(asset.read_bytes()).digest()==hashlib.sha256(blob).digest()
        pic=group.shapes.add_picture(BytesIO(blob),Inches(xx),Inches(12.51),width=Inches(1.56),height=Inches(1.56))
        pic.name=f'C_{scenario}_{method}_{kind}'
        images[pic.name]=hashlib.sha256(blob).hexdigest()
        rect(group.shapes,xx,12.51,1.56,1.56,border=RED if method=='cova' else 'CCCCCC')
    group.shapes._recalculate_extents()

legend=read(ASSETS/'UMAP_legends.csv')
assert [(r['key'],r['label'],r['color']) for r in legend if r['dataset']=='full']==[(r['key'],r['label'],r['color']) for r in legend if r['dataset']=='controlled']
for key,x0,width,cols,title in [('batch',.80,5.45,3,'Batches'),('celltype',6.55,8.05,4,'Cell types')]:
    text(s.shapes,x0,14.20,width,.23,title,11,bold=True)
    entries=[r for r in legend if r['dataset']=='full' and r['key']==key]
    for i,r in enumerate(entries):
        col,row=i%cols,i//cols;x=x0+col*width/cols;y=14.53+row*.205
        rect(s.shapes,x,y+.05,.067,.067,r['color'].lstrip('#'),None,oval=True)
        text(s.shapes,x+.105,y,width/cols-.13,.18,r['label'].replace('_',' '),9.1)

section('D','Exclusive-population diagnostics',15.64,
        'Acinar: 228 cells in celseq | Delta: 203 cells in celseq2 | Exclusivity is defined at the technology-batch level')
diagnostics=[('F1','Cluster-match F1 (higher)'),('ASW_scaled','Scaled ASW (higher)'),
             ('cross_type_neighbor_fraction','Cross-type neighbors (lower)')]
lookup={(r['celltype'],r['method']):r for r in per_type if r['scenario']=='controlled'}
for row,celltype in enumerate(['acinar','delta']):
    for col,(metric,title) in enumerate(diagnostics):
        index=col*2+row
        original=copy_metric_panel(18,index,.32+col*4.90,16.42+row*2.30,4.63,2.07,
                                  f'D_{celltype}_{metric}',celltype.capitalize()+' | '+title)
        actual=[sh.text for sh in original if sh.has_text_frame and sh.text]
        assert [actual[5+2*j] for j in range(8)]==[f'{float(lookup[celltype,m][metric]):.3f}' for m in METHODS]
        for method in METHODS:
            value=lookup[celltype,method][metric]
            score_records.append({'panel':'D','scenario':'controlled','metric':celltype+'_'+metric,
                                  'method':method,'value':value,'display':f'{float(value):.3f}'})
text(s.shapes,.70,20.96,13.8,.23,'Shared-cell iLISI: Cova 0.181, PCA 0.005. Exclusive-cell preservation is lower for Cova than PCA in this stress test.',10.6,color='555555')
text(s.shapes,.70,21.26,13.8,.23,'Full UMAP matrices and rare-population comparisons: Supplementary. scVI used the supplied counts layer, which contains fractional values.',10.2,color='555555')

caption=(
    'Figure 3. Matched pancreas integration and controlled population overlap. '
    '(A) Eight outputs, comprising seven integration methods and unintegrated PCA, evaluated on 16,382 '
    'cells, nine technology batches and 14 cell types. (B) Constructed incomplete-overlap stress test with '
    '13,755 retained cells. Acinar cells are retained only in celseq (n=228), delta only in celseq2 (n=203), '
    'and gamma in celseq2 and inDrop1-4. Alpha and beta remain shared across all nine batches; ten types '
    'are partially overlapping. Every method was refitted after retention. Both scenarios use the same '
    'fixed 2,000 genes and 50 output dimensions, with method-specific preprocessing and Cova w=0.1. '
    'All six aggregate scIB scores are scaled to 0-1, with higher values preferred. Full-input isolated '
    'scores concern seven T cells; controlled-input isolated scores concern acinar and delta. They are '
    'different populations and must not be interpreted as paired improvements between A and B. '
    '(C) Selected author-R UMAPs for full-input Cova, full-input scVI (the added modern reference), '
    'and controlled-overlap Cova. Views are paired by batch and cell type. The exact existing point '
    'images are retained, using all 50 dimensions, cosine, 30 neighbors, min_dist=0.3 and seed 42; '
    'distances across separately fitted UMAPs are not a quantitative comparison. Full matrices are in '
    'the companion supplementary deck. (D) Acinar and delta diagnostics for every method: cluster-match '
    'F1 and scaled ASW (higher is better), and the mean fraction of other cell types among 30 Euclidean '
    'neighbors excluding self (lower is better). Cova improves shared-population mixing relative to PCA '
    'but does not preserve exclusive populations as well as PCA in this constructed stress test. '
    'The supplied counts layer contains fractional values, which qualifies interpretation of scVI. '
    'Metric bars, values, titles, legends and borders remain editable. UMAP point clouds are image layers. '
    'All 144 displayed metric scores are three-decimal renderings of the saved full-precision results.'
)
s.notes_slide.notes_text_frame.text=caption+'\n\nSources:\n'+str(MATCHED/'aggregate_metrics.csv')+'\n'+str(MATCHED/'per_celltype_metrics.csv')+'\n'+str(ASSETS)+'\n'+str(SOURCE)
prs.save(OUT)

# Separate supplementary deck: full matrices and rare-cell results without selection.
supp=Presentation(SOURCE)
for i,sid in reversed(list(enumerate(list(supp.slides._sldIdLst),1))):
    if i not in [10,11,16]:
        supp.part.drop_rel(sid.rId);supp.slides._sldIdLst.remove(sid)
supp.save(SUPP)

def walk(shapes):
    for sh in shapes:
        yield sh
        if sh.shape_type==MSO_SHAPE_TYPE.GROUP:yield from walk(sh.shapes)
check=Presentation(OUT)
assert len(check.slides)==1 and check.slide_height>check.slide_width
assert abs(check.slide_width/check.slide_height-source.slide_width/source.slide_height)<1e-10
all_shapes=list(walk(check.slides[0].shapes))
groups={sh.name:sh for sh in all_shapes if sh.shape_type==MSO_SHAPE_TYPE.GROUP}
for record in panel_manifest:
    actual=[sh.text for sh in groups[record['name']].shapes if sh.has_text_frame]
    assert actual==record['expected_text']
assert len(panel_manifest)==18 and len(score_records)==144
actual_images={sh.name:hashlib.sha256(sh.image.blob).hexdigest() for sh in all_shapes if sh.shape_type==MSO_SHAPE_TYPE.PICTURE}
assert actual_images==images and len(images)==6
for sh in all_shapes:
    assert sh.left>=0 and sh.top>=0 and sh.left+sh.width<=check.slide_width and sh.top+sh.height<=check.slide_height,sh.name
ids=[e.get('id') for e in check.slides[0]._element.xpath('.//p:cNvPr')]
assert len(ids)==len(set(ids))
supp_check=Presentation(SUPP)
assert len(supp_check.slides)==3
for dst,sn in zip(supp_check.slides,[10,11,16]):
    src=source.slides[sn-1]
    assert [sh.text for sh in dst.shapes if sh.has_text_frame]==[sh.text for sh in src.shapes if sh.has_text_frame]
    assert [hashlib.sha256(sh.image.blob).hexdigest() for sh in dst.shapes if sh.shape_type==MSO_SHAPE_TYPE.PICTURE]==[hashlib.sha256(sh.image.blob).hexdigest() for sh in src.shapes if sh.shape_type==MSO_SHAPE_TYPE.PICTURE]

with (DEST/'Figure3_plotted_values.csv').open('w') as handle:
    writer=csv.DictWriter(handle,fieldnames=list(score_records[0]));writer.writeheader();writer.writerows(score_records)
(DEST/'Figure3_caption.txt').write_text(caption+'\n')
report={'status':'complete','main_slides':1,'orientation':'portrait','metric_panels':18,'scores':144,
        'all_score_labels_match_source':True,'unchanged_selected_UMAPs':6,'supplementary_slides':3,
        'supplementary_source_slides':[10,11,16],'baseline_UMAP':'scVI, full input',
        'native_metric_panels':True,'UMAPs_are_image_layers':True,'images':images,
        'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        'main_sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),
        'supplementary_sha256':hashlib.sha256(SUPP.read_bytes()).hexdigest()}
(Path(__file__).parent/'figure3_validation.json').write_text(json.dumps(report,indent=2))
print('COMPLETE',OUT)
print('SUPPLEMENTARY',SUPP)
print('18 metric panels, 144 exact score labels, 6 unchanged selected UMAPs; 3 supplementary slides.')
