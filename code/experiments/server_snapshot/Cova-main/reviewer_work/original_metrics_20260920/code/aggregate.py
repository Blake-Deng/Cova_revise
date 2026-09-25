"""Update response evidence from exact original-protocol score checkpoints."""
from pathlib import Path
import csv, json, hashlib, shutil, sys, math
W=Path(__file__).resolve().parents[1];ROOT=W.parents[2]
OUT=ROOT/'draft/response_letter_20260920_original_metrics'
OLD=ROOT/'draft/response_letter_20260920_terminology'
sys.path.insert(0,str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'))
sys.path.insert(0,str(OUT/'source'))
from terminology import display
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
M=['iLISI','cLISI','ASW_batch','ASW_celltype','isolated_F1','isolated_ASW']
LABEL=dict(zip(['cova','cca','rpca','harmony','mnn','scvi','scanorama','pca'],['Cova','CCA','RPCA','Harmony','fastMNN','scVI','Scanorama','PCA']))
PROTOCOL='Original manuscript: lisi 1.0 mean; SeuratIntegrate ScoreASW/Rfast Euclidean'
NOTE='LISI (batch): higher; LISI (cell type): lower; ASW (batch): lower; ASW (cell type): higher. LISI is the arithmetic mean from lisi::compute_lisi (perplexity 30, nn_eps 0). ASW is (mean silhouette + 1)/2 using global labels and Euclidean distances, as in the original manuscript.'
def read(name,old=False):
    with ((OLD if old else OUT)/'tables'/name).open() as f:return list(csv.DictReader(f))
def write(name,rows):
    with (OUT/'tables'/name).open('w') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
def result(id):return json.loads((W/'results'/f'{id}.json').read_text())
def newrow(row,id):
    r=dict(row);score=result(id)
    for m in M[:4]:r[m]=score[m]
    if 'evaluation_id' in r:r['evaluation_id']=score['provenance']
    r['evaluation_protocol']=PROTOCOL
    return r
assert json.loads((W/'validation/batch_status.json').read_text())['status']=='complete'
manifest=json.loads((W/'input_manifest.json').read_text())
assert len(manifest)==126
for j in manifest:assert result(j['id'])['provenance']==j['provenance']
abl=[newrow(r,r['method']) for r in read('l2_all_88_embeddings.csv',True)]
write('l2_all_88_embeddings.csv',abl)
pb=[newrow(r,'PBMC_pre1_post1_w05' if r['method']=='cova' else 'PBMC_'+r['method']) for r in read('pbmc_7_methods.csv',True)]
write('pbmc_7_methods.csv',pb)
pan={}
for scenario in ['full','controlled']:
    rows=[]
    for r in read(f'pancreas_{scenario}_8_methods.csv',True):
        z=newrow(r,f"pancreas_{scenario}_{r['method']}_all")
        shared=result(f"pancreas_{scenario}_{r['method']}_shared")
        z.update(shared_iLISI=shared['iLISI'],shared_ASW_batch=shared['ASW_batch'])
        assert int(r['shared_cells'])==shared['cells']
        rows.append(z)
    write(f'pancreas_{scenario}_8_methods.csv',rows);pan[scenario]=rows
lookup={(r['dataset'],int(r['preL2']),int(r['postL2']),round(float(r['weight']),1)):r for r in abl}
contrasts=[];effects=[]
for dataset in ['PBMC','pancreas']:
    for m in (M[:4] if dataset=='PBMC' else M):
        vals=[]
        for i in range(11):
            w=i/10
            y={(a,b):float(lookup[dataset,a,b,w][m]) for a in (0,1) for b in (0,1)}
            pre=((y[1,1]-y[0,1])+(y[1,0]-y[0,0]))/2
            post=((y[1,1]-y[1,0])+(y[0,1]-y[0,0]))/2
            inter=y[1,1]-y[1,0]-y[0,1]+y[0,0]
            vals.append((pre,post,inter))
            contrasts.append(dict(dataset=dataset,weight=w,metric=m,pre_effect=pre,post_effect=post,interaction=inter,
                pre_when_post_on=y[1,1]-y[0,1],post_when_pre_on=y[1,1]-y[1,0],
                larger_main_effect='pre' if abs(pre)>=abs(post) else 'post',protocol_group='Original 30-dimensional L2 ablation; complete 11-weight grid; original manuscript scoring'))
        e=dict(dataset=dataset,metric=m,weights=11)
        for j,key in enumerate(['pre','post','interaction']):
            e[key+'_signed_mean']=sum(v[j] for v in vals)/11
            e[key+'_mean_absolute']=sum(abs(v[j]) for v in vals)/11
        effects.append(e)
write('l2_signed_contrasts_110.csv',contrasts);write('l2_effects_11_weights_recomputed.csv',effects)
sensold=read('l2_both_steps_11_weight_sensitivity.csv',True)
sens=[]
for r in sensold:
    z=dict(r);a=lookup[r['dataset'],1,1,round(float(r['weight']),1)]
    for m in M[:4]:z[m]=a[m]
    z['evaluation_protocol']=PROTOCOL;sens.append(z)
write('l2_both_steps_11_weight_sensitivity.csv',sens)
protocol=read('benchmark_protocols.csv',True)
for r in protocol:
    r['caveat']=r['caveat'].replace('PBMC results are unchanged;','Existing PBMC embeddings rescored using the original manuscript implementation;')
    r['evaluation_protocol']=PROTOCOL
write('benchmark_protocols.csv',protocol)
legend=[]
for m,label,direction,definition in [
 ('iLISI','LISI (batch)','higher','Arithmetic mean of batch LISI; perplexity=30; nn_eps=0; no scIB normalization'),
 ('cLISI','LISI (cell type)','lower','Arithmetic mean of cell-type LISI; perplexity=30; nn_eps=0; no scIB normalization'),
 ('ASW_batch','ASW (batch)','lower','Global batch silhouette; Euclidean Rfast distances; (mean silhouette + 1)/2'),
 ('ASW_celltype','ASW (cell type)','higher','Global cell-type silhouette; Euclidean Rfast distances; (mean silhouette + 1)/2'),
 ('isolated_F1','Isolated-label F1','higher','Existing scIB isolated-label F1; independent population-specific evaluation retained'),
 ('isolated_ASW','Isolated-label ASW','higher','Existing scIB isolated-label ASW; independent population-specific evaluation retained')]:
    legend.append(dict(field=m,display_name=label,preferred=direction,definition=definition))
write('metric_legend.csv',legend)
# Build every visible table from the new primary data, retaining unaffected tables.
tables=json.loads((OLD/'accompanying/source/original_rendered_tables.json').read_text())
T={r['id']:r for r in tables}
def nums(rows,metrics):return [[LABEL[r['method']]]+[f'{float(r[m]):.3f}' for m in metrics] for r in rows]
T['R1']['rows']=nums(pb,M[:4]);T['R1']['note']=NOTE+' Cova uses w = 0.5. Full precision is retained in CSV/XLSX.'
for scenario,id in [('full','R4A'),('controlled','R4B')]:
    T[id]['rows']=nums(pan[scenario],M);T[id]['note']=NOTE+' Isolated-label F1/ASW retain the scIB definitions; higher values are preferred for those two metrics.'
T['R4C']['rows']=[]
for a,b in zip(pan['full'],pan['controlled']):
    assert a['method']==b['method']
    T['R4C']['rows'].append([LABEL[a['method']]]+[f'{float(r[k]):.3f}' for r in [a,b] for k in ['shared_iLISI','shared_ASW_batch']])
T['R4C']['note']+=' LISI (batch) is higher-is-better; ASW (batch) is lower-is-better, using the original scoring functions on each shared subset.'
metric_display=dict(zip(M,['LISI (batch)','LISI (cell type)','ASW (batch)','ASW (cell type)','Isolated-label F1','Isolated-label ASW']))
T['R7']['rows']=[[r['dataset'],metric_display[r['metric']]]+[f'{r[k]:.4f}' for k in ['pre_mean_absolute','post_mean_absolute','pre_signed_mean','post_signed_mean']] for r in effects]
T['R7']['note']=T['R7']['note'].replace('small cLISI effects','small metric effects')
for dataset,id,metrics in [('PBMC','R8A',M[:4]),('pancreas','R8B',M)]:
    T[id]['rows']=[[f'{i/10:.1f}']+[f'{float(lookup[dataset,1,1,i/10][m]):.3f}' for m in metrics] for i in range(11)]
    T[id]['note']+=' The four aggregate scores use the original manuscript definitions.'
for t in tables:
    for k in ['caption','note']:t[k]=display(t[k])
    t['headers']=[display(s) for s in t['headers']]
    t['rows']=[[display(v) for v in row] for row in t['rows']]
(OUT/'accompanying/source/original_rendered_tables.json').write_text(json.dumps(tables,indent=2)+'\n')
tex=['% Updated evidence tables; original manuscript metric definitions.','% Requires booktabs, longtable and an appropriate Unicode LaTeX engine.']
def esc(s):
    for a,b in [('\\','\\textbackslash{}'),('&','\\&'),('%','\\%'),('_','\\_'),('#','\\#')]:s=str(s).replace(a,b)
    return s.replace('\n',' ')
for t in tables:
    tex+=['\\begin{longtable}{'+'l'+'r'*(len(t['headers'])-1)+'}', '\\caption{Table '+t['id']+'. '+esc(t['caption'])+'}\\\\', '\\toprule', ' & '.join(map(esc,t['headers']))+' \\\\ \\midrule']
    tex+=[' & '.join(map(esc,row))+' \\\\' for row in t['rows']]
    tex+=['\\bottomrule','\\end{longtable}',esc(t['note']),'']
(OUT/'tables/Response_tables_booktabs.tex').write_text('\n'.join(tex))
wb=Workbook();wb.remove(wb.active)
for t in tables:
    ws=wb.create_sheet('Table '+t['id']);ws.append(t['headers'])
    for row in t['rows']:ws.append(row)
    ws.append([t['note']]);ws.freeze_panes='B2'
for f in sorted((OUT/'tables').glob('*.csv')):
    ws=wb.create_sheet(f.stem[:31])
    with f.open() as h:
        for row in csv.reader(h):
            conv=[]
            for v in row:
                try:conv.append(float(v) if '.' in v or 'e' in v.lower() else int(v))
                except ValueError:conv.append(v)
            ws.append(conv)
    ws.freeze_panes='B2'
for ws in wb:
    for c in ws[1]:c.font=Font(name='Times New Roman',bold=True)
    for col in ws.columns:ws.column_dimensions[col[0].column_letter].width=24
wb.save(OUT/'Response_Evidence_Tables.xlsx')
preserved=[]
for name in ['exclusive_acinar_delta_diagnostics.csv','pancreas_per_celltype_all_224.csv','rare_celltype_f1_all_methods_full.csv','population_composition.csv','pancreas_retention_rules.csv','pancreas_count_layer_audit.csv']:
    assert (OUT/'tables'/name).read_bytes()==(OLD/'tables'/name).read_bytes();preserved.append(name)
for r,old in zip(abl,read('l2_all_88_embeddings.csv',True)):
    for m in M[4:]:assert r.get(m)==old.get(m)
records=[]
for f in sorted((OUT/'tables').glob('*.csv')):
    records.append(dict(file=str(f.relative_to(OUT)),sha256=hashlib.sha256(f.read_bytes()).hexdigest(),rows=len(read(f.name))))
(OUT/'accompanying/source/scientific_source_manifest.json').write_text(json.dumps(records,indent=2)+'\n')
(OUT/'validation/rescoring_table_audit.json').write_text(json.dumps(dict(jobs=126,l2_embeddings=88,contrasts=110,unchanged_population_tables=preserved),indent=2)+'\n')
print('Updated all tables, 13 rendered tables, workbook and booktabs source.')
print('PBMC',json.dumps(pb,indent=2))
print('EFFECTS',json.dumps(effects,indent=2))
