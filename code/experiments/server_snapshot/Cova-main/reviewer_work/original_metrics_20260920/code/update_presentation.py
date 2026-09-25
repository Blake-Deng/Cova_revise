"""Update native Office metric panels in the user's nine-slide figure deck.

Keep the author's red/grey boxed-axis style and the uploaded panel positions.
The four protected original slides and all UMAP/runtimes are preserved.
"""
from pathlib import Path
import csv, json, math, hashlib, sys, zipfile
ROOT=Path(__file__).resolve().parents[4]
OUT=ROOT/'draft/response_letter_20260920_original_metrics'
sys.path.insert(0,str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'))
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE,MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN
from pptx.enum.dml import MSO_LINE_DASH_STYLE
SRC=ROOT/'20260426_Figures_revision.pptx'
DEST=OUT/'presentation/20260920_Cova_Figures_original_metrics_editable.pptx'
P=Presentation(SRC)
RED,GRAY,BLACK='CD5555','999999','222222'
MET=['iLISI','cLISI','ASW_batch','ASW_celltype','isolated_F1','isolated_ASW']
NAMES=['LISI (batch)','LISI (cell type)','ASW (batch)','ASW (cell type)','Isolated-label F1','Isolated-label ASW']
LABEL=dict(zip(MET,NAMES));DIR=dict(zip(MET,['Higher','Lower','Lower','Higher','Higher','Higher']))
METHODS=['cova','cca','rpca','harmony','mnn','scvi','scanorama','pca']
METHOD_NAMES=['Cova','CCA','RPCA','Harmony','fastMNN','scVI','Scanorama','PCA']
DASHES=[None,MSO_LINE_DASH_STYLE.DASH,MSO_LINE_DASH_STYLE.ROUND_DOT,MSO_LINE_DASH_STYLE.DASH_DOT,MSO_LINE_DASH_STYLE.LONG_DASH,MSO_LINE_DASH_STYLE.LONG_DASH_DOT]
STYLES=[(1,1,RED,None,'Both L2'),(0,1,'888888',DASHES[1],'Post-L2 only'),(1,0,BLACK,DASHES[2],'Pre-L2 only'),(0,0,'555555',DASHES[3],'Neither')]
VALUES=[]
def read(name):
 with (OUT/'tables'/name).open() as f:return list(csv.DictReader(f))
A=read('l2_all_88_embeddings.csv');B={r['method']:r for r in read('pbmc_7_methods.csv')}
E={(r['dataset'],r['metric']):r for r in read('l2_effects_11_weights_recomputed.csv')}
def series(dataset,metric,ablation):
 z=[]
 for pre,post,color,dash,name in (STYLES if ablation else STYLES[:1]):
  rows=sorted([r for r in A if r['dataset']==dataset and int(r['preL2'])==pre and int(r['postL2'])==post],key=lambda r:float(r['weight']))
  assert [round(float(r['weight']),1) for r in rows]==[i/10 for i in range(11)]
  z.append((rows,color,dash,name))
 return z
def txt(shapes,x,y,w,h,text,size=9,color=BLACK,bold=False,name=None,align=PP_ALIGN.LEFT):
 s=shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));s.name=name or text
 tf=s.text_frame;tf.word_wrap=False
 tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
 p=tf.paragraphs[0];p.text=text;p.font.name='Arial';p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=RGBColor.from_string(color);p.alignment=align;p.space_after=p.space_before=Pt(0)
 return s
def settext(s,text):
 runs=[r for p in s.text_frame.paragraphs for r in p.runs]
 if runs:
  runs[0].text=text
  for r in runs[1:]:r.text=''
 else:s.text_frame.paragraphs[0].text=text
def ln(shapes,x1,y1,x2,y2,color=BLACK,width=.6,dash=None):
 s=shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Inches(x1),Inches(y1),Inches(x2),Inches(y2));s.line.color.rgb=RGBColor.from_string(color);s.line.width=Pt(width)
 if dash:s.line.dash_style=dash
 return s
def rect(shapes,x,y,w,h,color=None,oval=False,border=BLACK):
 s=shapes.add_shape(MSO_SHAPE.OVAL if oval else MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(max(w,.00001)),Inches(max(h,.00001)))
 if color:s.fill.solid();s.fill.fore_color.rgb=RGBColor.from_string(color)
 else:s.fill.background()
 if border:s.line.color.rgb=RGBColor.from_string(border);s.line.width=Pt(.5)
 else:s.line.fill.background()
 return s
def remove(s):s._element.getparent().remove(s._element)
def record(sh,slide,dataset,metric,value,**kw):
 VALUES.append(dict(shape=sh.name,slide=slide,dataset=dataset,metric=metric,value=value,display=f'{value:.3f}',**kw))
def curve(slide,sn,x,y,w,h,dataset,metric,ablation=False,letter='',baselines=False,font=8):
 group=slide.shapes.add_group_shape();group.name=f'updated|{sn}|{dataset}|{metric}'
 shapes=group.shapes
 title=(letter+'  ' if letter else '')+(dataset+' | ' if sn==6 else '')+LABEL[metric]
 txt(shapes,x,y,w,.2,title,9 if w<2.5 else 10,bold=True)
 px,py,pw,ph=x+.44,y+.36,w-.52,h-.79
 ss=series(dataset,metric,ablation)
 vals=[float(r[metric]) for rows,_,_,_ in ss for r in rows]
 base=[float(B[m][metric]) for m in METHODS[1:7]] if baselines else []
 lo,hi=min(vals+base),max(vals+base);span=max(hi-lo,.0005)
 lo-=span*.13;hi+=span*(.72 if ablation else .60)
 X=lambda weight:px+(weight+.055)/1.11*pw
 Y=lambda val:py+ph-(val-lo)/(hi-lo)*ph
 rect(shapes,px,py,pw,ph)
 txt(shapes,px,py-.17,pw,.15,DIR[metric]+' is better',6.7,color='555555',name=f'direction|{sn}|{dataset}|{metric}',align=PP_ALIGN.CENTER)
 for i in range(4):
  v=lo+(hi-lo)*i/3;yy=Y(v);ln(shapes,px-.035,yy,px,yy)
  label=f'{v:.3f}' if span<.15 else f'{v:.2f}'
  txt(shapes,x,yy-.055,.38,.15,label,6.7,align=PP_ALIGN.RIGHT)
 for weight in [.1,.3,.5,.7,.9]:
  xx=X(weight);ln(shapes,xx,py+ph,xx,py+ph+.04)
  txt(shapes,xx-.12,py+ph+.065,.24,.14,f'{weight:.1f}',7.5,align=PP_ALIGN.CENTER)
 txt(shapes,px,py+ph+.25,pw,.15,'Weight (w)',7,align=PP_ALIGN.CENTER)
 for j,v in enumerate(base):ln(shapes,px,Y(v),px+pw,Y(v),'666666',.6,DASHES[j])
 points=[]
 for j,(rows,color,dash,name) in enumerate(ss):
  for a,b in zip(rows[:-1],rows[1:]):ln(shapes,X(float(a['weight'])),Y(float(a[metric])),X(float(b['weight'])),Y(float(b[metric])),color,1,dash)
  for r in rows:
   weight,value=float(r['weight']),float(r[metric]);xx,yy=X(weight),Y(value)
   if j==3:
    ln(shapes,xx-.018,yy-.018,xx+.018,yy+.018,color,.8);ln(shapes,xx-.018,yy+.018,xx+.018,yy-.018,color,.8)
   else:rect(shapes,xx-.022,yy-.022,.044,.044,color,oval=(j==0),border=None)
   points.append(dict(weight=weight,value=value,x=xx,y=yy,color=color,series=name,index=j))
 if ablation:
  # Four staggered, editable label lanes above the plot; thin leaders bind
  # each real measurement to its curve without inventing/interpolating points.
  for q in points:
   lane=q['index'];ly=py+.20+lane*.105
   sh=txt(shapes,q['x']-.10,ly,.24,.10,f"{q['value']:.3f}",5.4,q['color'],name=f"score|{sn}|{dataset}|{metric}|{lane}|{q['weight']:g}",align=PP_ALIGN.CENTER)
   record(sh,sn,dataset,metric,q['value'],weight=q['weight'],series=q['series'])
 else:
  for q in points:
   # Rotate the whole string; its reading order is bottom to top.
   label_height=.44 if font==11 else .36;cy=max(py+label_height/2+.05,q['y']-label_height/2-.06)
   sh=txt(shapes,q['x']-label_height/2,cy-.075,label_height,.15,f"{q['value']:.3f}",font,q['color'],name=f"score|{sn}|{dataset}|{metric}|0|{q['weight']:g}",align=PP_ALIGN.CENTER);sh.rotation=270
   record(sh,sn,dataset,metric,q['value'],weight=q['weight'],series=q['series'])
 group.shapes._recalculate_extents()
 return group

# Slide 2: replace only four score panels, retaining the uploaded UMAPs,
# runtime artwork and manually positioned method legends.
s=P.slides[1];original=list(s.shapes)
for sh in original[38:270]:remove(sh)
for sh in list(s.shapes):
 if sh.has_text_frame and sh.text.startswith('The Higher'):remove(sh)
for i,m in enumerate(MET[:4]):curve(s,2,.23+(i%2)*3.52,.32+(i//2)*2.29,3.45,2.20,'PBMC',m,baselines=True,font=8)
# Slide 3: update bar widths, axes and scores within the existing groups.
s=P.slides[2]
for scenario,letter in [('full','A'),('controlled','B')]:
 rows={r['method']:r for r in read(f'pancreas_{scenario}_8_methods.csv')}
 for metric in MET[:4]:
  group=next(sh for sh in s.shapes if sh.name==f'{letter}_{scenario}_{metric}');a=list(group.shapes)
  vals=[float(rows[m][metric]) for m in METHODS]
  cap=math.ceil(max(vals)*2)/2 if metric in MET[:2] else 1.
  origin,end=a[1].left,a[5].left
  settext(a[0],LABEL[metric]+' ('+DIR[metric].lower()+')')
  for sh,v in zip([a[2],a[4],a[6]],[0,cap/2,cap]):settext(sh,f'{v:g}')
  for i,(m,value) in enumerate(zip(METHODS,vals)):
   a[8+3*i].width=max(1,round((end-origin)*value/cap))
   settext(a[9+3*i],f'{value:.3f}')
   a[9+3*i].name=f'score|3|{scenario}|{metric}|{m}'
   record(a[9+3*i],3,'pancreas',metric,value,scenario=scenario,method=m)
controlled={r['method']:r for r in read('pancreas_controlled_8_methods.csv')}
for sh in s.shapes:
 if sh.has_text_frame and sh.text.startswith('Shared-cell iLISI:'):
  settext(sh,f"Shared-cell LISI (batch): Cova {float(controlled['cova']['shared_iLISI']):.3f}, PCA {float(controlled['pca']['shared_iLISI']):.3f}. Exclusive-cell preservation is lower for Cova in this stress test.")
# Slide 6: preserve twelve-panel portrait arrangement, update effects to 11 weights.
s=P.slides[5]
for sh in list(s.shapes)[2:]:remove(sh)
settext(s.shapes[0],'L2 normalization and weight sensitivity')
s.shapes[0].width=Inches(7.05)
settext(s.shapes[1],'30 dimensions | All 11 measured weights (0.0–1.0, step 0.1) | Curves: both L2 steps')
s.shapes[1].width=Inches(7.05)
for i,(d,m) in enumerate([('PBMC',m) for m in MET[:4]]+[('pancreas',m) for m in MET]):
 curve(s,6,.175+(i%3)*2.44,.588+(i//3)*2.45,2.256,2.27,d,m,letter=chr(65+i),font=11)
for col,d in [(1,'PBMC'),(2,'pancreas')]:
 x,y,w,h=.175+col*2.44,7.938,2.256,2.27
 group=s.shapes.add_group_shape();group.name=f'updated|6|{d}|effects';a=group.shapes
 txt(a,x,y,w,.18,('K' if col==1 else 'L')+'  '+d+' | L2 effects',9,bold=True)
 metrics=MET[:4] if d=='PBMC' else MET
 cap=max(float(E[d,m][k]) for m in metrics for k in ['pre_mean_absolute','post_mean_absolute'])*1.25
 px,pw=x+.94,w-1.02
 for i,m in enumerate(metrics):
  yy=y+.34+i*(1.54/len(metrics))
  txt(a,x,yy,.9,.24,LABEL[m].replace(' (','\n('),5.9)
  for j,(key,color) in enumerate([('pre_mean_absolute',GRAY),('post_mean_absolute',RED)]):
   value=float(E[d,m][key]);rect(a,px,yy+j*.085,pw*value/cap,.067,color,border=None)
   sh=txt(a,px+pw*value/cap+.025,yy+j*.085-.015,.38,.12,f'{value:.3f}',6.0,name=f'score|6|{d}|{m}|{key}')
   record(sh,6,d,m,value,effect=key)
 for j,(name,color) in enumerate([('Pre-L2',GRAY),('Post-L2',RED)]):
  rect(a,x+j*1.05,y+1.94,.12,.065,color,border=None);txt(a,x+.17+j*1.05,y+1.90,.75,.15,name,7)
 group.shapes._recalculate_extents()
txt(s.shapes,.21,10.43,7.05,.15,'K–L: mean absolute effects across all 11 weights. Compare pre/post within each metric; magnitude is not improvement.',7)
# Slides 8/9: actual full 44-embedding curves; preserve the portrait panel grid.
for sn,d in [(8,'PBMC'),(9,'pancreas')]:
 s=P.slides[sn-1]
 for sh in list(s.shapes):remove(sh)
 txt(s.shapes,.32,.18,6.85,.3,d+': L2 normalization ablation',17)
 txt(s.shapes,.32,.58,6.85,.19,'Original 30-dimensional protocol; w = 0.0–1.0 in steps of 0.1; 2 × 2 pre/post-L2 design; one seed.',8)
 metrics=MET[:4] if d=='PBMC' else MET
 h=3.8 if d=='PBMC' else 2.64
 for i,m in enumerate(metrics):curve(s,sn,.20+(i%2)*3.60,1.0+(i//2)*h,3.50,h-.10,d,m,True,chr(65+i))
 for j,(_,_,color,dash,name) in enumerate(STYLES):
  x,y=.50+(j%2)*3.50,9.40+(j//2)*.30
  ln(s.shapes,x,y+.07,x+.29,y+.07,color,1,dash);txt(s.shapes,x+.40,y,2.5,.19,name,9)
 txt(s.shapes,.32,10.13,6.85,.4,'Each curve has 11 measured points. Label rows follow the legend order.\nThe 30-dimensional ablation is separate from the 50-dimensional matched pancreas comparison.',8)
for sn in [2,3,6,8,9]:
 P.slides[sn-1].notes_slide.notes_text_frame.text='Scores updated from original manuscript evaluateMethod: lisi::compute_lisi arithmetic mean; SeuratIntegrate::ScoreASW with Rfast Euclidean distances. Directions: LISI batch higher, LISI cell type lower, ASW batch lower, ASW cell type higher. Independent isolated/population-specific scores, UMAPs and original runtimes retained. All sensitivity/ablation curves contain eleven measured weights. See accompanying tables and figure_value_manifest.json.'
P.save(DEST)
# Preserve original slide XML byte-for-byte, including their original rIds.
protected=[f'ppt/slides/slide{i}.xml' for i in [1,4,5,7]]
protected += [f'ppt/slides/_rels/slide{i}.xml.rels' for i in [1,4,5,7]]
with zipfile.ZipFile(SRC) as z:raw={n:z.read(n) for n in protected if n in z.namelist()};media={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if n.startswith('ppt/media/') and not n.endswith('/')}
temp=DEST.with_suffix('.temp.pptx')
with zipfile.ZipFile(DEST) as src,zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as dst:
 for n in src.namelist():dst.writestr(n,raw.get(n,src.read(n)))
temp.replace(DEST)
with zipfile.ZipFile(DEST) as z:
 for n,data in raw.items():assert z.read(n)==data
 for n,sha in media.items():assert hashlib.sha256(z.read(n)).hexdigest()==sha,n
reopened=Presentation(DEST)
def walk(shapes):
 for sh in shapes:
  yield sh
  if sh.shape_type==6:yield from walk(sh.shapes)
shape_lookup={i+1:{sh.name:sh for sh in walk(slide.shapes)} for i,slide in enumerate(reopened.slides)}
for value in VALUES:
 sh=shape_lookup[value['slide']][value['shape']]
 assert sh.text==value['display'],value
assert len(VALUES)==678,len(VALUES) # 594 curve labels + 64 pancreas bars + 20 effect labels
(OUT/'validation/figure_value_manifest.json').write_text(json.dumps(VALUES,indent=2)+'\n')
(OUT/'validation/pptx_preservation.json').write_text(json.dumps(dict(protected_slides=[1,4,5,7],slide_xml_byte_identical=True,original_media_unchanged=len(media),updated_metric_labels=len(VALUES),native_editable_shapes=True,source_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest()),indent=2)+'\n')
print(DEST);print('All 678 displayed metric values validated; protected slides and media unchanged.')
