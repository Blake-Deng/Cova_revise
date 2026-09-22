"""Cross-check scores, quotes, tables, figures and the assembled release."""
from pathlib import Path
import csv,json,sys,hashlib,zipfile,subprocess,math,re
ROOT=Path(__file__).resolve().parents[4]
W=ROOT/'Cova-main/reviewer_work/original_metrics_20260920'
OUT=ROOT/'draft/response_letter_20260920_original_metrics'
OLD=ROOT/'draft/response_letter_20260920_terminology'
sys.path.insert(0,str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'))
from docx import Document
from pptx import Presentation
from openpyxl import load_workbook
def read(name,old=False):
 with ((OLD if old else OUT)/'tables'/name).open() as f:return list(csv.DictReader(f))
metrics=['iLISI','cLISI','ASW_batch','ASW_celltype']
manifest=json.loads((W/'input_manifest.json').read_text())
assert len(manifest)==126
for job in manifest:
 score=json.loads((W/'results'/f"{job['id']}.json").read_text())
 assert score['provenance']==job['provenance']
 assert all(math.isfinite(score[k]) for k in metrics)
 if 'header_only_source' in job:
  assert Path(job['embedding']).read_bytes().split(b'\n',1)[1]==Path(job['header_only_source']['path']).read_bytes().split(b'\n',1)[1]
abl=read('l2_all_88_embeddings.csv');assert len(abl)==88
for d in ['PBMC','pancreas']:
 for a in ['0','1']:
  for b in ['0','1']:
   rows=[r for r in abl if r['dataset']==d and r['preL2']==a and r['postL2']==b]
   assert sorted(round(float(r['weight']),1) for r in rows)==[i/10 for i in range(11)]
# No reduced L2 setting dominates the standard workflow over all metrics,
# weights and datasets. This supports the limited response wording.
lookup={(r['dataset'],r['preL2'],r['postL2'],round(float(r['weight']),1)):r for r in abl}
reduced={}
for a,b in [('0','0'),('0','1'),('1','0')]:
 comparisons=[]
 for d in ['PBMC','pancreas']:
  for wi in range(11):
   for metric,sign in [('iLISI',1),('cLISI',-1),('ASW_batch',-1),('ASW_celltype',1)]+([('isolated_F1',1),('isolated_ASW',1)] if d=='pancreas' else []):
    old=float(lookup[d,'1','1',wi/10][metric]);new=float(lookup[d,a,b,wi/10][metric])
    comparisons.append(sign*(new-old))
 reduced[a+b]=dict(better=sum(x>1e-8 for x in comparisons),worse=sum(x< -1e-8 for x in comparisons))
 assert reduced[a+b]['worse']>0
diff=[];max_asw=0
for filename in ['pbmc_7_methods.csv','pancreas_full_8_methods.csv','pancreas_controlled_8_methods.csv','l2_all_88_embeddings.csv']:
 for new,old in zip(read(filename),read(filename,True)):
  assert new['method']==old['method']
  for metric in metrics:
   delta=float(new[metric])-float(old[metric])
   diff.append(dict(table=filename,method=new['method'],metric=metric,previous_scib_value=old[metric],original_protocol_value=new[metric],difference=delta))
   if metric=='ASW_celltype':max_asw=max(max_asw,abs(delta))
  for metric in ['isolated_F1','isolated_ASW']:
   if metric in old:assert old[metric]==new[metric]
assert max_asw<1e-7,max_asw
with (OUT/'validation/old_vs_new_metric_values.csv').open('w') as f:
 writer=csv.DictWriter(f,fieldnames=list(diff[0]));writer.writeheader();writer.writerows(diff)
doc=Document(OUT/'Cova_Response_20260920.docx');paragraphs=[p.text for p in doc.paragraphs]
quotes=json.loads((OUT/'source/review_quotes.json').read_text())
coverage=json.loads((OUT/'validation/quote_coverage.json').read_text())
assert len(coverage)==22
for q in coverage:assert paragraphs[q['paragraph_index']]==q['text']
expected=[q['text'] for q in quotes['reviewer']]
for text in expected:assert text in paragraphs
rendered=json.loads((OUT/'validation/rendered_tables.json').read_text())
for t,record in zip(doc.tables,rendered):
 assert [[c.text for c in row.cells] for row in t.rows]==[record['headers']]+[[str(v) for v in row] for row in record['rows']]
comp=Document(OUT/'accompanying/Cova_Response_Accompanying_Tables_20260920.docx');assert len(comp.tables)==13
ac=json.loads((OUT/'validation/accompanying_rendered_tables.json').read_text())
for t,r in zip(comp.tables,ac):assert [[c.text for c in row.cells] for row in t.rows]==[r['headers']]+r['rows']
qtext=set(expected);own=[p for p in paragraphs if p not in qtext]
for banned in ['Author-review draft','blanket superiority','higher scores preferred for all four','requires cell type labels. These checks','original unscaled measurements','w=0.1, 0.5 and 1.0']:
 assert not any(banned in s for s in own),banned
wb=load_workbook(OUT/'Response_Evidence_Tables.xlsx',read_only=True,data_only=True)
for t in ac:
 ws=wb['Table '+t['id']];rows=list(ws.values)
 assert list(rows[0])==t['headers']
 for got,want in zip(rows[1:1+len(t['rows'])],t['rows']):assert list(got)==want
figs=json.loads((OUT/'validation/hd_image_sources.json').read_text());assert len(figs)==5
for f in figs:assert f['render_dpi']==600 and min(f['pixels'])>=4000
captions=json.loads((OUT/'validation/figure_captions.json').read_text())
with zipfile.ZipFile(OUT/'Cova_Response_20260920.docx') as z:
 for i,figure in enumerate(captions,1):
  assert z.read(f'word/media/image{i}.png')==(OUT/'figures'/figure['file']).read_bytes()
# Match every editable numeric label to the primary CSV, not merely to the
# manifest written by the figure builder.
presentation=Presentation(OUT/'presentation/20260920_Cova_Figures_original_metrics_editable.pptx')
def walk(shapes):
 for sh in shapes:
  yield sh
  if sh.shape_type==6:yield from walk(sh.shapes)
shapes={i+1:{sh.name:sh for sh in walk(sl.shapes)} for i,sl in enumerate(presentation.slides)}
effect_lookup={(r['dataset'],r['metric']):r for r in read('l2_effects_11_weights_recomputed.csv')}
pan_lookup={scenario:{r['method']:r for r in read(f'pancreas_{scenario}_8_methods.csv')} for scenario in ['full','controlled']}
series_lookup={'Both L2':('1','1'),'Post-L2 only':('0','1'),'Pre-L2 only':('1','0'),'Neither':('0','0')}
values=json.loads((OUT/'validation/figure_value_manifest.json').read_text())
assert len(values)==678
for row in values:
 if 'effect' in row:expected=float(effect_lookup[row['dataset'],row['metric']][row['effect']])
 elif 'scenario' in row:expected=float(pan_lookup[row['scenario']][row['method']][row['metric']])
 else:
  pre,post=series_lookup[row['series']]
  expected=float(lookup[row['dataset'],pre,post,round(row['weight'],1)][row['metric']])
 assert row['value']==expected and shapes[row['slide']][row['shape']].text==f'{expected:.3f}'
with zipfile.ZipFile(ROOT/'20260426_Figures_revision.pptx') as oldzip,zipfile.ZipFile(OUT/'presentation/20260920_Cova_Figures_original_metrics_editable.pptx') as newzip:
 for i in [1,4,5,7]:
  for name in [f'ppt/slides/slide{i}.xml',f'ppt/slides/_rels/slide{i}.xml.rels']:assert oldzip.read(name)==newzip.read(name)
 for name in oldzip.namelist():
  if name.startswith('ppt/media/') and not name.endswith('/'):assert oldzip.read(name)==newzip.read(name)
replay=json.loads((OUT/'validation/packaged_replay_PBMC_cova.json').read_text())
standard=json.loads((W/'results/PBMC_pre1_post1_w05.json').read_text())
assert all(replay[m]==standard[m] for m in metrics)
assert len(json.loads((OUT/'validation/umap_original_pixels.json').read_text()))==20
resolution=json.loads((OUT/'validation/pdf_image_resolution.json').read_text())
assert all(r['decoded_pixels_match_source'] for r in resolution['images'])
info=subprocess.check_output(['pdfinfo',str(OUT/'Cova_Response_20260920.pdf')],universal_newlines=True)
pages=int(re.search(r'Pages:\s+(\d+)',info).group(1));assert 12<=pages<=15,pages
audit=dict(status='passed',scoring_jobs=126,full_grid_embeddings=88,per_type_entries=len(read('pancreas_per_celltype_all_224.csv')),
 original_smoke_max_score_difference=json.loads((W/'validation/smoke.json').read_text())['max_score_difference'],
 header_only_compatible_exports=sum('header_only_source' in j for j in manifest),
 celltype_ASW_max_absolute_change=max_asw,isolated_scores_unchanged=True,
 reduced_L2_comparisons=reduced,reviewer_blocks_verbatim=22,response_pages=pages,
 accompanying_tables=13,full_precision_csv_files=len(list((OUT/'tables').glob('*.csv'))),figure_resolution_dpi=600,
 editable_figure_values_checked_against_csv=678,umap_images_restored_to_original_pixels=20,packaged_scoring_entry_point_exact_replay=True,
 pptx=json.loads((OUT/'validation/pptx_preservation.json').read_text()))
(OUT/'validation/RELEASE_AUDIT.json').write_text(json.dumps(audit,indent=2)+'\n')
print(json.dumps(audit,indent=2))
