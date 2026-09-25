"""Bind response prose/captions to the newly recomputed evidence tables."""
from pathlib import Path
import csv,json,shutil,sys,re
ROOT=Path(__file__).resolve().parents[4]
OUT=ROOT/'draft/response_letter_20260920_original_metrics'
OLD=ROOT/'draft/response_letter_20260920_terminology'
sys.path.insert(0,str(OUT/'source'))
from terminology import display
M=['iLISI','cLISI','ASW_batch','ASW_celltype']
LABEL=dict(zip(['cova','cca','rpca','harmony','mnn','scvi','scanorama','pca'],['Cova','CCA','RPCA','Harmony','fastMNN','scVI','Scanorama','PCA']))
def read(name):
 with (OUT/'tables'/name).open() as f:return list(csv.DictReader(f))
pb={r['method']:r for r in read('pbmc_7_methods.csv')}
pan={d:{r['method']:r for r in read(f'pancreas_{d}_8_methods.csv')} for d in ['full','controlled']}
effects={(r['dataset'],r['metric']):r for r in read('l2_effects_11_weights_recomputed.csv')}
weights={(r['dataset'],round(float(r['weight']),1)):r for r in read('l2_both_steps_11_weight_sensitivity.csv')}
def num(row,key,places=3):return f'{float(row[key]):.{places}f}'
def joined(names):
 names=list(names)
 return ', '.join(names[:-1])+' and '+names[-1] if len(names)>1 else names[0]
claims=[]
for m,direction in [('iLISI',1),('ASW_batch',-1),('ASW_celltype',1)]:
 better=[LABEL[k] for k,r in pb.items() if k!='cova' and direction*(float(pb['cova'][m])-float(r[m]))>1e-10]
 if better:
  claims.append(f"its {display(m.replace('ASW_batch','ASW (batch)').replace('ASW_celltype','ASW (cell type)'))} is {'higher' if direction==1 else 'lower'} than those of {joined(better)}")
best={m:(max if m in ['iLISI','ASW_celltype'] else min)(pb,key=lambda k:float(pb[k][m])) for m in M}
c=pb['cova']
pbmc=('On PBMC, Cova at w = 0.5 gives LISI (batch), ASW (batch) and ASW (cell type) values of '+
      f"{num(c,'iLISI')}, {num(c,'ASW_batch')} and {num(c,'ASW_celltype')}, respectively (Table R1; Figure R1). "+
      '; '.join(claims)+'. '+
      f"{LABEL[best['iLISI']]} has the highest LISI (batch) ({num(pb[best['iLISI']],'iLISI')}), "+
      f"{LABEL[best['ASW_batch']]} the lowest ASW (batch) ({num(pb[best['ASW_batch']],'ASW_batch')}), and "+
      f"{LABEL[best['ASW_celltype']]} the highest ASW (cell type) ({num(pb[best['ASW_celltype']],'ASW_celltype')}). "+
      'These results show competitive integration quality, with relative performance depending on the metric.')
pbmc=pbmc.replace('. its ','. Its ')
better=[LABEL[k] for k,r in pan['full'].items() if k not in ['cova','pca'] and float(c.get('bad',pan['full']['cova']['ASW_celltype']))>float(r['ASW_celltype'])]
winner=max(pan['full'],key=lambda k:float(pan['full'][k]['ASW_celltype']))
pantext='On complete pancreas data, Cova has higher ASW (cell type) than '+joined(better)+', while '+LABEL[winner]+' gives the highest score (Figure R2A; Table R4A).'
co,pc=pan['controlled']['cova'],pan['controlled']['pca']
assert float(co['shared_iLISI'])>float(pc['shared_iLISI'])
shared=(f"In the controlled data, LISI (batch) among shared populations increases from {num(pc,'shared_iLISI',4)} for PCA to {num(co,'shared_iLISI',4)} for Cova, showing improved batch mixing. "+
        f"Isolated-label F1/ASW for exclusive acinar/delta are lower for Cova ({num(co,'isolated_F1',4)}/{num(co,'isolated_ASW',4)}) than for PCA ({num(pc,'isolated_F1',4)}/{num(pc,'isolated_ASW',4)}). "+
        'This experiment therefore demonstrates effective alignment of shared populations alongside reduced exclusive-population separation. It also shows why integration strength should be considered together with population composition.')
impact=[]
for dataset in ['PBMC','pancreas']:
 e=effects[dataset,'iLISI'];which='post-L2' if float(e['post_mean_absolute'])>float(e['pre_mean_absolute']) else 'pre-L2'
 impact.append((dataset,which))
if impact[0][1]==impact[1][1]:effecttext='Across all 11 weights, '+impact[0][1]+' has the larger mean absolute effect on LISI (batch) in both datasets'
else:effecttext='Across all 11 weights, '+impact[0][1]+' has the larger mean absolute effect on PBMC LISI (batch), whereas '+impact[1][1]+' has the larger effect in pancreas'
assert all(float(effects['pancreas',m]['pre_mean_absolute'])>float(effects['pancreas',m]['post_mean_absolute']) for m in ['isolated_F1','isolated_ASW'])
effecttext+='; pre-L2 has the larger effect on pancreas isolated-label F1 and ASW (Table R7).'
a,b=weights['PBMC',.1],weights['PBMC',1.]
d,e=weights['pancreas',.1],weights['pancreas',1.]
for low,high in [(a,b),(d,e)]:assert float(high['iLISI'])>float(low['iLISI']) and float(high['ASW_celltype'])<float(low['ASW_celltype'])
sensitivity=(f"With both L2 steps enabled, increasing w from 0.1 to 1.0 raises PBMC LISI (batch) from {num(a,'iLISI',4)} to {num(b,'iLISI',4)} but reduces ASW (cell type) from {num(a,'ASW_celltype',4)} to {num(b,'ASW_celltype',4)}. "+
             f"In pancreas, LISI (batch) rises from {num(d,'iLISI',4)} to {num(e,'iLISI',4)}, while ASW (cell type) falls from {num(d,'ASW_celltype',4)} to {num(e,'ASW_celltype',4)} and isolated-label F1 from {num(d,'isolated_F1',4)} to {num(e,'isolated_F1',4)} (Figure R5). These trends show the mixing/preservation trade-off.")
src=(OLD/'source/build_response_clean.py').read_text()
def para(prefix,replacement):
 global src
 lines=src.splitlines();found=[i for i,line in enumerate(lines) if line.startswith("p('"+prefix)]
 assert len(found)==1,(prefix,found)
 lines[found[0]]='p('+repr(replacement)+')';src='\n'.join(lines)+'\n'
para('On PBMC, Cova at',pbmc)
para('On complete pancreas data, Cova has higher',pantext)
para('In the controlled data,',shared)
para('Across all 11 weights,',effecttext)
para('With both L2 steps enabled,',sensitivity)
src=src.replace('Metric names follow the original manuscript. The new experiments use the graph-based LISI and scaled ASW implementations in scIB, with higher scores preferred for all four metrics. Their scales and directions differ from the original unscaled measurements; the two sets should be interpreted separately. Cova uses w = 0.5.',
 'The four metrics use the original manuscript code: mean LISI from lisi::compute_lisi, and (mean silhouette + 1)/2 from SeuratIntegrate::ScoreASW with Euclidean distances. Higher LISI (batch) and ASW (cell type), and lower LISI (cell type) and ASW (batch), are preferred. Cova uses w = 0.5. Added isolated-label metrics retain their scIB definitions.')
src=src.replace('The ASW (batch) implementation used here requires cell type labels.','Both LISI (batch) and ASW (batch) can be computed from batch labels; cell type scores require cell type labels.')
src=src.replace('Ten sensitivity curves showing mixing and biological-conservation scores across eleven correction strengths for PBMC and pancreas.',
 'Ten sensitivity curves across eleven correction strengths and two panels comparing the L2 effects across all eleven weights.')
src=src.replace('Each curve contains all 11 measured weights in the within-Cova protocol. Full values are in accompanying Tables R8A–R8B.',
 '(K–L) Mean absolute pre-L2 and post-L2 effects across all 11 weights for PBMC and pancreas; compare effects within each metric, because their scales differ. Each curve contains all 11 measured weights in the within-Cova protocol. Full values are in accompanying Tables R7–R8B.')
src=src.replace('Red denotes both L2 steps; straight segments connect measurements.',
 'Red denotes both L2 steps; straight segments connect measurements. At each weight, the four label rows follow the legend order: both steps, post-L2 only, pre-L2 only, neither.')
src=src.replace('Shared-population mixing is shown for context. ','Shared-population mixing is reported in accompanying Table R4C. ')
src=src.replace('and the summary reports w = 0.5','Table R1 reports w = 0.5')
src=src.replace('correction strength, Table R1 reports','correction strength; Table R1 reports')
src=src.replace('Mean absolute effects across 11 weights; magnitude indicates impact, not improvement.',
 'Mean absolute effects across 11 weights; magnitude indicates impact, not improvement. Compare the two steps within each metric, because LISI and isolated-label scores have different scales.')
src=src.replace('"""Build the condensed response without changing data or reviewer quotations."""','"""Build the condensed response from rescored tables; reviewer quotations remain verbatim."""')
(OUT/'source/build_response_clean.py').write_text(src)
comp=(OLD/'accompanying/source/build_accompanying_tables.py').read_text()
comp=comp.replace('Render unchanged response tables','Render original-protocol response tables')
comp=comp.replace('These new experiments use scIB scores, with higher values preferred. Their numerical scales and directions differ from the original unscaled measurements.',
 'The four aggregate metrics also use the original evaluation code. LISI (batch) and ASW (cell type) are higher-is-better; LISI (cell type) and ASW (batch) are lower-is-better. ASW retains the original (mean silhouette + 1)/2 scaling. Added isolated-label and per-type metrics retain their separate scIB definitions.')
comp=comp.replace('all_table_numbers_unchanged_display_terms_aligned','all_table_numbers_match_rescored_sources')
(OUT/'accompanying/source/build_accompanying_tables.py').write_text(comp)
for name in ['README_tables.md']:
 text=(OLD/'accompanying'/name).read_text().replace('numerical entries and scientific definitions are unchanged. The new scIB score convention is explained in the table introduction.',
 'the four aggregate scores have been recomputed using the original manuscript evaluation code. The score directions and ASW scaling are stated in the table introduction. Population-specific results are retained.')
 (OUT/'accompanying'/name).write_text(text)
if not (OUT/'accompanying/reproducibility').exists():shutil.copytree(OLD/'accompanying/reproducibility',OUT/'accompanying/reproducibility')
(OUT/'validation/updated_prose_claims.json').write_text(json.dumps(dict(pbmc=pbmc,complete_pancreas=pantext,shared_population=shared,normalization=effecttext,weight_sensitivity=sensitivity),indent=2)+'\n')
print(json.dumps(dict(pbmc=pbmc,normalization=effecttext,weight_sensitivity=sensitivity),indent=2))
