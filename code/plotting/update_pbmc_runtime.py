"""Add the measured scVI and Scanorama PBMC runtimes to main Figure 2C.

The original five values are retained verbatim. The two revision values are
read from the completed PBMC runs and drawn with a lighter fill because the
measurements were collected in separate sessions on the same server.
"""
from pathlib import Path
import csv,hashlib,json,platform

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'source/author_uploaded_layout.pptx'
SCVI=ROOT/'source/runtime/scvi_runtime.json'
SCANORAMA=ROOT/'source/runtime/scanorama_runtime.json'
PROTOCOL=ROOT/'source/runtime/protocol.json'

from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE,MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR

scvi=json.loads(SCVI.read_text());scan=json.loads(SCANORAMA.read_text());protocol=json.loads(PROTOCOL.read_text())
assert protocol['cells']==10434 and protocol['HVGs']==2000 and protocol['dimensions']==30
assert scvi['epochs']==200 and scvi['version']=='1.2.0'
observed={'Cova':2.0,'Scanorama':float(scan['seconds']),'Harmony':36.0,'fastMNN':75.0,'RPCA':195.0,'CCA':474.0,'scVI':float(scvi['seconds_this_run'])}
assert 15 < observed['Scanorama'] < 17 and 560 < observed['scVI'] < 565
source_kind={m:('revision' if m in ['Scanorama','scVI'] else 'original') for m in observed}

def remove(shape):
    shape._element.getparent().remove(shape._element)
def textbox(shapes,x,y,w,h,value,size=6,bold=False,color='222222',align=PP_ALIGN.CENTER,rotation=0,name=None):
    sh=shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));sh.name=name or value;sh.rotation=rotation
    tf=sh.text_frame;tf.word_wrap=False;tf.vertical_anchor=MSO_ANCHOR.MIDDLE
    tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
    p=tf.paragraphs[0];p.text=value;p.alignment=align;p.space_before=p.space_after=Pt(0)
    for r in p.runs:r.font.name='Arial';r.font.size=Pt(size);r.font.bold=bold;r.font.color.rgb=RGBColor.from_string(color)
    return sh
def line(shapes,x1,y1,x2,y2,color='333333',width=.65):
    sh=shapes.add_connector(MSO_CONNECTOR.STRAIGHT,Inches(x1),Inches(y1),Inches(x2),Inches(y2))
    sh.line.color.rgb=RGBColor.from_string(color);sh.line.width=Pt(width);return sh
def bar(shapes,x,y,w,h,fill,name):
    sh=shapes.add_shape(MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(max(h,.004)));sh.name=name
    sh.fill.solid();sh.fill.fore_color.rgb=RGBColor.from_string(fill)
    sh.line.color.rgb=RGBColor.from_string('333333');sh.line.width=Pt(.35);return sh

def update(path):
    prs=Presentation(path);slide=prs.slides[1]
    old=[]
    for sh in list(slide.shapes):
        if sh.left>=Inches(4.35) and sh.top>=Inches(9.15):old.append(sh)
    texts=[sh.text for sh in old if sh.has_text_frame]
    original=['Running Time (seconds)','Original PBMC runtime','2s','36s','75s','195s','474s']
    current=['PBMC Running Time (seconds)','Dark: original | Light: revision runs','2s','15.8s','36s','75s','195s','474s','563.3s']
    assert all(x in texts for x in original) or all(x in texts for x in current),(path,texts)
    for sh in old:remove(sh)
    textbox(slide.shapes,4.52,9.22,2.45,.19,'PBMC Running Time (seconds)',7.2,True,align=PP_ALIGN.LEFT,name='runtime_title')
    textbox(slide.shapes,4.52,9.42,2.08,.13,'Dark: original | Light: revision runs',4.6,color='555555',align=PP_ALIGN.LEFT,name='runtime_scope')
    bottom=10.59;top=9.67;height=bottom-top;maximum=600.0
    line(slide.shapes,4.67,bottom,7.36,bottom,width=.55)
    positions=[4.75+i*.37 for i in range(7)];colors={'original':'236E84','revision':'82AEC0'}
    for x,(method,value) in zip(positions,observed.items()):
        bh=value/maximum*height;fill='CD5555' if method=='Cova' else colors[source_kind[method]]
        bar(slide.shapes,x,bottom-bh,.19,bh,fill,'runtime_bar|'+method)
        shown=(f'{value:.1f}s' if method in ['Scanorama','scVI'] else f'{int(value)}s')
        textbox(slide.shapes,x-.14,bottom-bh-.15,.47,.12,shown,4.7,method=='Cova','CD5555' if method=='Cova' else '222222',name='runtime_value|'+method)
        textbox(slide.shapes,x-.22,bottom+.045,.63,.13,method,4.45,method=='Cova','CD5555' if method=='Cova' else '222222',rotation=315,name='runtime_method|'+method)
    # Store the measurement scope inside the editable slide.
    notes=(
      'Figure 2C PBMC runtime extension. Original measurements retained verbatim: '
      'Cova 2 s, Harmony 36 s, fastMNN 75 s, RPCA 195 s, CCA 474 s. '
      f'Revision runs on the same Intel Xeon E5-2697 v2 server: Scanorama {observed["Scanorama"]:.6f} s; '
      f'scVI {observed["scVI"]:.6f} s (200 CPU epochs, four threads). '
      'All runs use 10,434 PBMC cells; the revision methods use the matched 2,000 genes and 30-dimensional output. '
      'Original and revision measurements were collected in separate sessions, so cross-session comparisons are descriptive.'
    )
    slide.notes_slide.notes_text_frame.text=notes
    prs.save(path)

update(SOURCE)

numeric=ROOT/'tables/numeric';numeric.mkdir(parents=True,exist_ok=True)
with (numeric/'pbmc_runtime_7methods.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['method','seconds','measurement_session','cells','genes','dimensions','notes'])
    for method,value in observed.items():
        note=('Original manuscript measurement' if source_kind[method]=='original' else
              ('Revision run; Scanorama 1.7.4; log-normalized input' if method=='Scanorama' else
               'Revision run; scVI 1.2.0; raw counts; 200 CPU epochs; four threads'))
        w.writerow([method,f'{value:.12g}',source_kind[method],10434,2000,30,note])
audit={
 'status':'complete','hardware':'Intel(R) Xeon(R) CPU E5-2697 v2 @ 2.70GHz','cells':10434,'genes':2000,'dimensions':30,
 'runtime_seconds':observed,'measurement_session':source_kind,
 'qualification':'Original and revision measurements were collected in separate sessions on the same server; combined comparisons are descriptive.',
 'source_files':{str(p.relative_to(ROOT)):{'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [SCVI,SCANORAMA,PROTOCOL]},
 'python_runtime':platform.python_version(),
}
(ROOT/'validation/pbmc_runtime_extension.json').write_text(json.dumps(audit,indent=2)+'\n')
print(json.dumps(audit,indent=2))
