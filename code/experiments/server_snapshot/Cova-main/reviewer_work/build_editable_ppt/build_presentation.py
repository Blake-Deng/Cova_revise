"""Edit the author's PPTX and add native PowerPoint objects from saved CSVs.

This assembles PowerPoint shapes; it does not replace the R plotting pipeline.
UMAP point-cloud layers are generated separately by export_umap_layers.R.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent / 'vendor'))
import csv
import hashlib
import json
import math
import shutil
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.dml import MSO_LINE_DASH_STYLE

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'draft/FIgures/20260426_Figures.pptx').is_file())
WORK = ROOT / 'Cova-main/reviewer_work'
PACK = WORK / 'Cova_revision_review_pack_20260907'
OUT = WORK / 'editable_figures_20260911'
OUT.mkdir(exist_ok=True)
SOURCE = ROOT / 'draft/FIgures/20260426_Figures.pptx'
OUTPUT = OUT / '20260911_Cova_Figures_editable.pptx'
prs = Presentation(SOURCE)
RED = 'CD5555'
GRAY = 'B3B3B3'
BLACK = '222222'
METHODS = ['cova','cca','rpca','harmony','mnn','scvi','scanorama']
NAMES = ['Cova','CCA','RPCA','Harmony','fastMNN','scVI','Scanorama']
METRICS = ['iLISI','cLISI','ASW_batch','ASW_celltype','isolated_F1','isolated_ASW']
LABELS = dict(zip(METRICS,['Graph iLISI','Graph cLISI','Batch ASW','Cell-type ASW','Isolated-label F1','Isolated-label ASW']))
PALETTE = ['4C78B8','E15759','72B27F','F59A63','8A72AC','EDC948','5DA9CA','FF9DA9','6AC1B8','D67192','93C2DB','A16F69','82A04D','EAB57E']
changes = []
source_tables = set()

def read(folder, filename):
    path = PACK / folder / 'tables' / filename
    source_tables.add(path)
    with path.open() as f:
        return list(csv.DictReader(f))

def textbox(s, x,y,w,h, value, size=10, color=BLACK, bold=False, align='left', name=None):
    obj = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    obj.name = name or str(value)[:80]
    tf = obj.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    for i, line in enumerate(str(value).split('\n')):
        p = tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.text = line
        p.font.name = 'Arial'; p.font.size = Pt(size)
        p.font.bold = bold; p.font.color.rgb = RGBColor.from_string(color)
        p.alignment = {'left':PP_ALIGN.LEFT,'center':PP_ALIGN.CENTER,'right':PP_ALIGN.RIGHT}[align]
        p.space_before = p.space_after = Pt(0)
    return obj

def line(s,x1,y1,x2,y2,color=BLACK,width=.6,dash=None):
    obj=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Inches(x1),Inches(y1),Inches(x2),Inches(y2))
    obj.line.color.rgb=RGBColor.from_string(color);obj.line.width=Pt(width)
    if dash:obj.line.dash_style=dash
    return obj

def rect(s,x,y,w,h,fill=None,border='888888',width=.5,oval=False):
    obj=s.shapes.add_shape(MSO_SHAPE.OVAL if oval else MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(max(w,.001)),Inches(max(h,.001)))
    if fill:
        obj.fill.solid();obj.fill.fore_color.rgb=RGBColor.from_string(fill)
    else:obj.fill.background()
    if border:
        obj.line.color.rgb=RGBColor.from_string(border);obj.line.width=Pt(width)
    else:obj.line.fill.background()
    return obj

def delete(s,obj):s.shapes._spTree.remove(obj._element)

def by_id(s,id):return next(sh for sh in s.shapes if sh.shape_id==id)

def replace(s,id,value,size=None):
    obj=by_id(s,id)
    if size is None:
        for p in obj.text_frame.paragraphs:
            for r in p.runs:
                if r.font.size:size=r.font.size.pt;break
            if size:break
    x,y,w,h=[getattr(obj,k)/914400 for k in ['left','top','width','height']]
    delete(s,obj)
    return textbox(s,x,y,w,h,value,size or 10)

def notes(s,title,detail,sources):
    s.notes_slide.notes_text_frame.text = title+'\n\n'+detail+'\n\nSources:\n'+'\n'.join(sources)
    changes.append({'slide':list(prs.slides).index(s)+1,'title':title,'change':detail,'sources':'; '.join(sources)})

def new_slide(title,subtitle=''):
    layout=min(prs.slide_layouts,key=lambda x:len(x.placeholders))
    s=prs.slides.add_slide(layout)
    for sh in list(s.shapes):delete(s,sh)
    textbox(s,.32,.22,6.85,.30,title,14)
    if subtitle:textbox(s,.32,.62,6.85,.48,subtitle,9)
    return s

def footer(s,value):textbox(s,.33,10.23,6.84,.43,value,8,color='555555')

DASHES=[None,MSO_LINE_DASH_STYLE.DASH,MSO_LINE_DASH_STYLE.ROUND_DOT,
        MSO_LINE_DASH_STYLE.DASH_DOT,MSO_LINE_DASH_STYLE.LONG_DASH,MSO_LINE_DASH_STYLE.LONG_DASH_DOT]

def format_value(v,span):
    digits=4 if span<.015 else (3 if span<.12 else 2)
    return f'{v:.{digits}f}'

def curve_panel(s,x,y,w,h,title,series,baselines=(),labels=True,ylim=None):
    """Every axis, tick, label, point and line is an independent PPT object."""
    textbox(s,x,y,w,.22,title,10,align='center')
    px,py,pw,ph=x+.43,y+.32,w-.52,h-.78
    values=[v for _,vals,_,_,_ in series for v in vals]+[float(v) for v in baselines]
    lo,hi=min(values),max(values)
    pad=max((hi-lo)*.18,.00025)
    lo,hi=ylim if ylim else (lo-pad,hi+pad)
    rect(s,px,py,pw,ph)
    X=lambda a:px+(a-.05)/1.0*pw
    Y=lambda a:py+ph-(a-lo)/(hi-lo)*ph
    for tick in [lo+(hi-lo)*i/3 for i in range(4)]:
        yy=Y(tick);line(s,px-.04,yy,px,yy)
        textbox(s,x,yy-.055,.37,.15,format_value(tick,hi-lo),7,align='right')
    for tick in [.1,.5,1.0]:
        xx=X(tick);line(s,xx,py+ph,xx,py+ph+.04)
        textbox(s,xx-.15,py+ph+.065,.3,.16,f'{tick:g}',8,align='center')
    textbox(s,px,py+ph+.26,pw,.18,'Weight (w)',8,align='center')
    for i,v in enumerate(baselines):line(s,px,Y(float(v)),px+pw,Y(float(v)),color='666666',dash=DASHES[i])
    for weights,vals,color,dash,marker in series:
        for i in range(len(vals)-1):line(s,X(weights[i]),Y(vals[i]),X(weights[i+1]),Y(vals[i+1]),color,1.1,dash)
        for weight,v in zip(weights,vals):
            xx,yy=X(weight),Y(v)
            if marker=='cross':line(s,xx-.025,yy-.025,xx+.025,yy+.025,color,1);line(s,xx-.025,yy+.025,xx+.025,yy-.025,color,1)
            else:rect(s,xx-.027,yy-.027,.054,.054,color,None,oval=marker=='circle')
            if labels:textbox(s,xx-.25,yy-.19,.5,.16,f'{v:.4f}',7,color,align='center')

def table(s,x,y,width,headers,rows,row_height=.27,first_width=1.4,highlight_rows=()):
    widths=[first_width]+[(width-first_width)/(len(headers)-1)]*(len(headers)-1)
    allrows=[headers]+rows
    for i,row in enumerate(allrows):
        xx=x
        for j,(v,cw) in enumerate(zip(row,widths)):
            rect(s,xx,y+i*row_height,cw,row_height,fill='F0F0F0' if i==0 else None,border='999999')
            textbox(s,xx+.025,y+i*row_height+.045,cw-.05,row_height-.06,v,8 if len(headers)<7 else 7,
                    RED if i-1 in highlight_rows else BLACK,align='left' if j==0 else 'center')
            xx+=cw

combined=read('01_method_comparison','combined_metrics.csv')
ablation=read('02_L2_ablation','ablation_metrics.csv')
effect=read('02_L2_ablation','l2_effect_summary.csv')
per=read('01_method_comparison','per_celltype_metrics.csv')
profile=sorted(read('01_method_comparison','celltype_profile.csv'),key=lambda r:int(r['cells']))

# Retain the author's inputs illustration and replace the inaccurate lower algorithm block.
s=prs.slides[0]
for sh in list(s.shapes):
    if sh.top/914400>=3.1:delete(s,sh)
# Office math fallback objects are not exposed in python-pptx's shape iterator.
for element in list(s.shapes._spTree):
    if element.tag.endswith('}AlternateContent'):
        s.shapes._spTree.remove(element)
replace(s,132,'Not used by Cova',10)
textbox(s,.37,3.13,6.6,.33,'Align loading rows by gene; fill missing loading rows with zero.',10)
steps=[('1. Shared coordinate system','L = cbind(loadings from all batches); truncated SVD: L = U D V^T\nShared rotation: R = U_d D_d'),
       ('2. Project and normalize','Z_i = L2( t(X_i) R )\nPre-L2: normalize each cell vector before estimating covariance.'),
       ('3. Covariance target','C_i = cov(Z_i);  C_target = (1 / B) sum_i C_i\nEach batch contributes equally to the target covariance.'),
       ('4. Weighted covariance alignment','A_i = C_i^(-1/2) [ (1 - w_i) C_i^(1/2) + w_i C_target^(1/2) ]\nThe inverse square root uses the implementation eigenvalue floor.'),
       ('5. Normalize the corrected representation','Y_i = L2( Z_i A_i )\nPost-L2: normalize each corrected cell vector.'),
       ('6. Output','Output = rbind(Y_i from all batches)\nCorrected low-dimensional representations for downstream analysis.')]
for i,(head,body) in enumerate(steps):
    yy=3.70+i*1.03
    textbox(s,.42,yy,6.4,.24,head,11,RED if i in [1,3,4] else BLACK)
    textbox(s,.58,yy+.32,6.27,.50,body,10)
    if i<5:line(s,3.75,yy+.83,3.75,yy+.98,'777777',.7)
footer(s,'L2 acts on cell vectors. The final post-L2 output is not guaranteed to have identical batch covariances.')
notes(s,'Figure 1: implementation-aligned method','Preserved the author input illustration; replaced the lower equations with the actual shared rotation, pre/post L2, equal-batch covariance target and corrected PC output. Fixed Coval typo.', ['code/author_original/cova.R'])

# Original raw-score benchmarks remain separate from the new scaled-score experiments.
textbox(prs.slides[1],.45,.015,6.7,.16,'Original reported protocol and timings. New seven-method scIB results: slides 6-7.',6.5,color='555555')
notes(prs.slides[1],'Figure 2: original PBMC benchmark','Original editable labels, plot layers and table retained. Original raw LISI/ASW definitions and historical timings are not merged with new scaled scIB scores.', ['draft/FIgures/20260426_Figures.pptx','Cova-main/reproduction/comparison/figure2_3_metric_comparison.csv'])
s=prs.slides[2]
for sh in list(s.shapes):
    if sh.has_text_frame and sh.text.strip()=='Cell Types':
        if sh.width/914400<.8:
            rotation=sh.rotation
            obj=replace(s,sh.shape_id,'Tissue labels',6)
            obj.rotation=rotation
        else:replace(s,sh.shape_id,'Tissue labels',10)
textbox(s,.45,.015,6.7,.16,'Original protocol, 50 PCs. #Cova cLISI: reported 1.106, reproduced 1.067681. Timings are original.',6.5,color='555555')
notes(s,'Figure 3: original HCL benchmark','Original figure retained with tissue-label clarification. Historical timings are not new matched measurements. The unresolved #Cova cLISI discrepancy is explicitly recorded.', ['Cova-main/reproduction/hcl_50pc_rerun/comparison_to_figure3.csv'])

s=prs.slides[3]
for sid in [165,166,167,168,169,170]:delete(s,by_id(s,sid))
textbox(s,6.23,3.36,1.13,.19,'Reference batches',8)
for i in range(6):
    rect(s,6.24,3.66+i*.19,.065,.065,PALETTE[i],None,oval=True)
    textbox(s,6.36,3.625+i*.19,1.0,.16,f'Adult Liver {i+1}' if i<5 else 'Fetal Brain 1',7)
textbox(s,6.23,4.94,1.12,.19,'Tissue labels',8)
for i,name in enumerate(['Adult Liver','Fetal Brain']):
    rect(s,6.24,5.23+i*.22,.065,.065,PALETTE[i],None,oval=True)
    textbox(s,6.36,5.195+i*.22,1.0,.16,name,7)
replace(s,172,'Tissue labels',10)
replace(s,139,'10s\n(original)',9)
replace(s,199,'1s\n(original)',9)
replace(s,238,'New UMAP\nfrom combined PCs',9)
notes(s,'Figure 4: dynamic reference mapping','Preserved original workflow and UMAP image layers. Replaced erroneous PBMC legend with the six reference batches and two tissue labels, using the step06 palette. Marked timings as original; clarified that the lower branch recomputes UMAP from combined PCs.', ['code/author_original/step06_hcl_liverAndBrain_cova_add.R'])

s=prs.slides[4]
for sh in list(s.shapes):
    if sh.top/914400>=4.39:delete(s,sh)
replace(s,15,'15m\n(original)',9)
replace(s,160,'5s\n(original)',9)
replace(s,24,'Optional LLM API',10)
counts=sorted(read('05_reference_RAG','figure5_cluster_count_comparison.csv'),key=lambda r:-int(r['reproduced']))
textbox(s,.20,4.42,.2,.25,'B',14)
textbox(s,.57,4.47,6.55,.41,'Reproduced query assignments: 25 clusters with >200 assigned cells\n8 fetal-brain clusters among these 25; 41 among all 1,541 reference clusters.',9)
px,py,pw,ph=.66,5.15,6.39,1.36
line(s,px,py,px,py+ph);line(s,px,py+ph,px+pw,py+ph)
for v in [0,500,1000,1500,2000]:
    yy=py+ph-v/2100*ph
    textbox(s,.19,yy-.06,.39,.14,str(v),7,align='right')
for i,r in enumerate(counts):
    bw=pw/25;xx=px+i*bw+.025;hh=int(r['reproduced'])/2100*ph
    rect(s,xx,py+ph-hh,bw-.05,hh,RED if 'fetal_brain' in r['cluster'] else GRAY,BLACK,.4)
    t=textbox(s,xx-.04,py+ph-hh-.18,bw+.08,.17,r['reproduced'],6,align='center')
    # Rotation is applied to a narrow box centered under its bar.
    name=r['cluster'].removeprefix('human_')
    t=textbox(s,xx+(bw-.05)/2-.75,7.27,1.5,.13,name,5.5,align='right')
    t.rotation=270
textbox(s,.20,8.23,.2,.25,'C',14)
textbox(s,.54,8.26,6.55,.28,'Reference-projection proof of concept',11)
textbox(s,.54,8.69,6.49,1.15,
        'Query: 24,185 mouse dentate-gyrus cells mapped to the human reference.\n'
        'Fetal-brain assignments in the displayed clusters: 4,392 cells.\n'
        'Including displayed adult-brain clusters: 6,032 cells.\n'
        'This positive-control example does not measure classification accuracy or LLM performance.',10)
footer(s,'No new LLM call was made. The historical LLM quotation was removed because its cell-count claim was inaccurate.')
notes(s,'Figure 5: reproduced query mapping','Retained the original reference-workflow objects. Rebuilt 25 bars, counts and labels as native editable shapes from reproduced values. Removed the old LLM quotation and added bounded factual interpretation. Historical timings are marked.', ['05_reference_RAG/tables/figure5_cluster_count_comparison.csv'])

def comparison(dataset):
    ms=METRICS[:4] if dataset=='PBMC' else METRICS
    s=new_slide(dataset+': seven-method comparison',
                'New scIB scores; higher is better. Cova: red weight curve. Baselines: horizontal lines.')
    d={r['method']:r for r in combined if r['dataset']==dataset}
    weights=sorted([r for r in ablation if r['dataset']==dataset and r['preL2']=='1' and r['postL2']=='1'],key=lambda r:float(r['weight']))
    order=ms if len(ms)==6 else [ms[i] for i in [0,2,1,3]]
    height=2.15 if len(ms)==4 else 1.88
    for i,m in enumerate(order):
        curve_panel(s,.25+(i%2)*3.52,1.24+(i//2)*height,3.46,height-.12,LABELS[m],
                    [([float(r['weight']) for r in weights],[float(r[m]) for r in weights],RED,None,'circle')],
                    [float(d[method][m]) for method in METHODS[1:]])
    ty=5.83 if len(ms)==4 else 7.03
    textbox(s,.36,ty-.3,6.7,.22,'Evaluated scores at the selected Cova weight',10)
    chosen=.5 if dataset=='PBMC' else .1
    rows=[[name+(f' (w={chosen:g})' if j==0 else '')]+[f'{float(d[method][m]):.4f}' for m in ms] for j,(method,name) in enumerate(zip(METHODS,NAMES))]
    table(s,.35,ty,6.79,['Method']+[LABELS[m].replace('Isolated-label','Isol.') for m in ms],rows,.27,1.45,(0,))
    if dataset=='PBMC':
        textbox(s,.37,8.55,6.7,.6,'10,434 cells; nine batches; 30 evaluated dimensions for all methods.\nNo method leads every metric. New timings were not compared.',10)
    footer(s,'PBMC: all methods evaluated at 30 dimensions. Line types 1-6 follow the baseline order in the table.' if dataset=='PBMC' else
           'As-run pancreas protocol: Cova/scVI 30 PCs, others 50; R methods ~2,000 HVGs, scVI/Scanorama 19,093 genes. Isolated scores cover seven T cells.')
    notes(s,dataset+' new method comparison','Native editable curve segments, markers, axes, text and numeric table. Baseline order is CCA, RPCA, Harmony, fastMNN, scVI, Scanorama. Experimental values unchanged. Pancreas protocols are not fully matched.', ['01_method_comparison/tables/combined_metrics.csv','02_L2_ablation/tables/ablation_metrics.csv','01_method_comparison/tables/protocol_by_method.csv'])
    return s

def umap_slide(dataset):
    s=new_slide(dataset+': batch and cell-type UMAP', 'Seven methods; shared visualization settings; all UMAPs use the first 30 embedding dimensions.')
    asset=OUT/'assets'
    legend=list(csv.DictReader((asset/'UMAP_legends.csv').open()))
    for i,(method,name) in enumerate(zip(METHODS,NAMES)):
        row,col=divmod(i,2)
        for j,kind in enumerate(['batch','celltype']):
            x=.31+col*3.56+j*1.70;y=1.30+row*1.88
            textbox(s,x,y,1.62,.23,name+' | '+('Batches' if j==0 else 'Cell types'),8,RED if i==0 else BLACK,align='center')
            path=asset/f'{dataset}_{method}_{kind}.png'
            s.shapes.add_picture(str(path),Inches(x+.015),Inches(y+.27),width=Inches(1.58),height=Inches(1.58))
            rect(s,x+.015,y+.27,1.58,1.58,border=RED if i==0 else 'CCCCCC')
    for j,kind in enumerate(['batch','celltype']):
        x=3.87+j*1.7;y=6.94
        textbox(s,x,y,1.65,.21,'Batches' if j==0 else 'Cell types',9)
        rows=[r for r in legend if r['dataset']==dataset and r['key']==kind]
        for k,r in enumerate(rows):
            rect(s,x,y+.32+k*.16,.052,.052,r['color'].lstrip('#'),None,oval=True)
            textbox(s,x+.095,y+.295+k*.16,1.51,.16,r['label'],6.5)
    footer(s,'Saved UMAP coordinates: uwot cosine, 30 neighbors, min_dist=0.3, spread=1, seed=42. Labels and legends are editable; point clouds are image layers.')
    notes(s,dataset+' UMAP','The author step03 R plot expression produces point-cloud layers only. Text, frames and color legends are native PPT objects. UMAP coordinates are unchanged from the completed comparison.', [f'01_method_comparison/tables/UMAP_{dataset}_*.csv',f'01_method_comparison/tables/{dataset}_metadata.csv'])

comparison('PBMC');umap_slide('PBMC')
comparison('pancreas');umap_slide('pancreas')

for metric in ['F1','ASW_scaled']:
    s=new_slide('Pancreas: per-cell-type '+('F1' if metric=='F1' else 'ASW'),
                'All seven methods and 14 populations; cell types ordered by population size. Higher is better.')
    lookup={(r['celltype'],r['method'].lower()):float(r[metric]) for r in per}
    rows=[[r['celltype']+'\n(n='+r['cells']+')']+[f'{lookup[r["celltype"],m]:.3f}' for m in METHODS] for r in profile]
    table(s,.33,1.55,6.84,['Cell type']+NAMES,rows,.51,1.70)
    rect(s,2.03,2.06,(6.84-1.7)/7,.51*14,border=RED,width=1.1)
    footer(s,'F1: best one-vs-rest cluster match over tested Leiden resolutions. ASW: scaled per-type silhouette. These are not held-out classification accuracies.')
    notes(s,'Pancreas per-type '+metric,'Native cell text and grid. All populations retained, including the epsilon counterexample. This is the as-run pancreas protocol.', ['01_method_comparison/tables/per_celltype_metrics.csv','01_method_comparison/tables/celltype_profile.csv'])

s=new_slide('Pancreas: five rare populations','Rare: <1% of cells. All methods retained, including the epsilon counterexample.')
rare=[r for r in profile if r['rare_below_1pct']=='True']
for i,r in enumerate(rare):
    for j,metric in enumerate(['F1','ASW_scaled']):
        x=.28+j*3.52;y=1.25+i*1.65
        textbox(s,x,y,3.4,.23,r['celltype']+' (n='+r['cells']+') | '+('F1' if j==0 else 'ASW'),9)
        px,py,pw,ph=x+.28,y+.32,3.03,.86
        line(s,px,py,px,py+ph);line(s,px,py+ph,px+pw,py+ph)
        for v in [0,.5,1]:textbox(s,x,py+ph-v*ph-.055,.22,.13,f'{v:g}',6,align='right')
        vals={v['method'].lower():float(v[metric]) for v in per if v['celltype']==r['celltype']}
        for k,m in enumerate(METHODS):
            xx=px+(k+.5)*pw/7;yy=py+ph-vals[m]*ph
            rect(s,xx-.024,yy-.024,.048,.048,RED if k==0 else '555555',None,oval=True)
            textbox(s,xx-.21,py+ph+.09,.43,.24,NAMES[k],5.5,align='center')
footer(s,'No pancreas cell type is batch-exclusive. The default isolated subset contains only seven T cells across four batches.')
notes(s,'Rare-population comparisons','Native editable scatter points and labels; five rare populations, seven methods, two metrics. No adverse result removed.', ['01_method_comparison/tables/per_celltype_metrics.csv','01_method_comparison/tables/celltype_profile.csv'])

coverage=read('01_method_comparison','celltype_batch_counts.csv')
s=new_slide('Pancreas: cell-type coverage across batches','Cell counts; no cell type is exclusive to a single batch.')
headers=list(coverage[0]);rows=[[r[k] for k in headers] for r in coverage]
table(s,.3,1.65,6.9,['Cell type']+headers[1:],rows,.51,1.57)
footer(s,'The default isolated-label metric evaluates seven T cells spread over four batches. Rare and dataset-specific are different definitions.')
notes(s,'Pancreas cell-type coverage','Native editable count table, preserving all batches and cell types.', ['01_method_comparison/tables/celltype_batch_counts.csv'])

styles=[(1,1,RED,None,'circle','Both L2'),(0,1,'888888',DASHES[1],'square','Post-L2 only'),
        (1,0,BLACK,DASHES[2],'square','Pre-L2 only'),(0,0,'555555',DASHES[3],'cross','Neither')]
for dataset in ['PBMC','pancreas']:
    s=new_slide(dataset+': L2 normalization ablation','2 x 2 pre/post-L2 design at w=0.1, 0.5 and 1.0. Single-seed descriptive contrasts.')
    ms=METRICS[:4] if dataset=='PBMC' else METRICS
    for i,m in enumerate(ms):
        series=[]
        for pre,post,color,dash,marker,name in styles:
            d=sorted([r for r in ablation if r['dataset']==dataset and int(r['preL2'])==pre and int(r['postL2'])==post],key=lambda r:float(r['weight']))
            series.append(([float(r['weight']) for r in d],[float(r[m]) for r in d],color,dash,marker))
        curve_panel(s,.26+(i%2)*3.52,1.34+(i//2)*2.62,3.45,2.40,LABELS[m],series,labels=False)
    for j,(_,_,color,dash,marker,name) in enumerate(styles):
        x=.52+(j%2)*3.45;y=9.44+(j//2)*.28
        line(s,x,y+.07,x+.29,y+.07,color,1.1,dash)
        textbox(s,x+.4,y,2.5,.19,name,9)
    footer(s,'All conditions use 30 dimensions. Locally expanded axes differ across metrics. Weights are parameter settings, not independent biological replicates.')
    notes(s,dataset+' L2 ablation','All curves, markers, axes, labels and legends are native editable shapes. Uses existing 24-embedding evaluation; no new integrations or metrics.', ['02_L2_ablation/tables/ablation_metrics.csv'])

s=new_slide('Pre-L2 and post-L2: effect sizes','Mean absolute main effect across three weights. Effect magnitude does not necessarily mean improvement.')
for j,dataset in enumerate(['PBMC','pancreas']):
    y=1.35+j*4.08
    textbox(s,.34,y,6.8,.25,dataset,11)
    d=[r for r in effect if r['dataset']==dataset]
    px,py,pw,ph=.85,y+.80,6.1,2.35
    for k,(color,name) in enumerate([(RED,'pre-L2'),(GRAY,'post-L2')]):
        rect(s,1.15+k*1.5,y+.40,.13,.13,color,BLACK)
        textbox(s,1.35+k*1.5,y+.385,1.15,.20,name,9)
    maxval=max(float(r[k]) for r in d for k in ['pre_effect_mean_absolute','post_effect_mean_absolute'])*1.08
    line(s,px,py,px,py+ph);line(s,px,py+ph,px+pw,py+ph)
    for i in range(5):
        v=maxval*i/4;yy=py+ph-v/maxval*ph
        textbox(s,.32,yy-.06,.45,.18,f'{v:.3f}',8,align='right')
    for i,r in enumerate(d):
        gw=pw/len(d)
        for k,col in enumerate([RED,GRAY]):
            v=float(r['pre_effect_mean_absolute' if k==0 else 'post_effect_mean_absolute'])
            rect(s,px+(i+.15+k*.34)*gw,py+ph-v/maxval*ph,gw*.32,v/maxval*ph,col,BLACK)
        textbox(s,px+i*gw,py+ph+.12,gw,.43,LABELS[r['metric']].replace('Isolated-label','Isolated'),7,align='center')
footer(s,'Signed effects and interactions are retained in the source tables. Pancreas cell-type ASW effects are effectively tied.')
notes(s,'L2 main-effect magnitudes','Native editable bars with separate legends above each plot, avoiding the previous PBMC legend overlap.', ['02_L2_ablation/tables/l2_effect_summary.csv','02_L2_ablation/tables/l2_factorial_effects.csv'])

for dataset in ['PBMC','pancreas']:
    s=new_slide(dataset+': observed weight sensitivity','Full Cova with both L2 steps. Only the three evaluated weights are shown.')
    ms=METRICS[:4] if dataset=='PBMC' else METRICS
    d=sorted([r for r in ablation if r['dataset']==dataset and r['preL2']=='1' and r['postL2']=='1'],key=lambda r:float(r['weight']))
    for i,m in enumerate(ms):
        curve_panel(s,.26+(i%2)*3.52,1.35+(i//2)*2.72,3.45,2.45,LABELS[m],
                    [([float(r['weight']) for r in d],[float(r[m]) for r in d],RED,None,'circle')])
    footer(s,'Connecting lines guide the eye. No full 11-weight pancreas sweep or validated automatic weight selector is available.')
    notes(s,dataset+' three-weight sensitivity','Native editable curves from the full-L2 subset. New scIB metrics remain separate from the original-protocol weight curves on slides 2-3.', ['02_L2_ablation/tables/ablation_metrics.csv','04_weight_guidance/tables/full_L2_three_weights.csv'])

prs.save(OUTPUT)
with (OUT/'slide_change_log.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=list(changes[0]));w.writeheader();w.writerows(changes)
tables_dir=OUT/'source_tables';tables_dir.mkdir(exist_ok=True)
for folder,filename in [('01_method_comparison','protocol_by_method.csv'),
                        ('02_L2_ablation','l2_factorial_effects.csv'),
                        ('04_weight_guidance','full_L2_three_weights.csv')]:
    source_tables.add(PACK/folder/'tables'/filename)
for path in sorted(source_tables):
    dest=tables_dir/path.parent.parent.name/path.name;dest.parent.mkdir(exist_ok=True)
    shutil.copy2(path,dest)
(OUT/'README.md').write_text('''# Editable Cova Figures

Based on the author\'s 20260426_Figures.pptx. The first five pages retain the original portrait format, source objects and figure order. Valid original-protocol results are kept separate from the new scIB comparisons. New material is in English.

New titles, labels, legends, numeric tables, line segments, markers and bars are native PowerPoint objects. Each can be selected, edited and moved. They are not screenshots of the finished R figures and are not native Excel-linked charts: changing a value label does not automatically rescale a shape. Regenerate from source CSVs for numerical changes. UMAP point clouds are separate image layers generated with the author\'s R plotting expression; their labels and legends are editable.

Existing author plot images on original pages remain raster layers. The source PPTX is unchanged. slide_change_log.csv and slide speaker notes identify edits, source data and scientific qualifications. The HCL #Cova cLISI discrepancy remains explicitly disclosed, rather than treated as a proven error in the paper.

Main changes: explicit pre/post L2 in the method; corrected reference-mapping legend; original timings identified; reproduced query counts with an evidence-bounded interpretation replacing the inaccurate historical LLM quotation. Added PBMC/pancreas comparisons, UMAPs, per-type results, rare populations, batch coverage, L2 ablation, effect sizes and weight sensitivity.

Pancreas comparisons are not fully matched in genes or evaluated dimensions. The isolated subset contains seven T cells. No new LLM evaluation or validated automatic weight selection is claimed.

The PDF is a preview rendered with LibreOffice on the server; PowerPoint may substitute fonts differently. Arial is retained to match the source. Build scripts and source tables accompany this deck. The scripts use the existing server project paths and the adjacent build_editable_ppt/vendor environment. Run the scripts in Cova-main/reviewer_work/build_editable_ppt to rebuild; the copies in this package are source snapshots.
''')
validation={'slides':len(prs.slides),'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'slide_objects':[]}
for i,s in enumerate(prs.slides,1):
    validation['slide_objects'].append({'slide':i,'native_text_shapes':sum(sh.has_text_frame and bool(sh.text.strip()) for sh in s.shapes),'pictures':sum(sh.shape_type==13 for sh in s.shapes),'total_objects':len(s.shapes)})
    if i>=6:
        for sh in s.shapes:
            assert sh.left>=0 and sh.top>=0 and sh.left+sh.width<=prs.slide_width+10 and sh.top+sh.height<=prs.slide_height+10,(i,sh.name)
check=Presentation(OUTPUT)
assert len(check.slides)==18
assert len([sh for sh in check.slides[15].shapes if sh.has_text_frame and sh.text in ['pre-L2','post-L2']])==4
validation['pptx_reopens']=True
(OUT/'validation.json').write_text(json.dumps(validation,indent=2))
print('PPTX_COMPLETE',OUTPUT,'slides',len(prs.slides),flush=True)
