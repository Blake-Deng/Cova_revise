from pathlib import Path
import re
import sys
import anndata as ad
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluation_common import METRICS, evaluate_embedding, atomic_csv, write_json, write_legend, log

root=Path(__file__).resolve().parents[3]
work=Path(__file__).resolve().parent
res=work/'results'; res.mkdir(exist_ok=True)
target=sys.argv[1].lower() if len(sys.argv)>1 else 'both'
method_filter=sys.argv[2].lower() if len(sys.argv)>2 else None
pbmc=pd.read_csv(root/'Cova-main/reviewer_work/reviewer_2_l2_ablation/pbmc_metadata.csv',index_col='cell')
pan=ad.read_h5ad(root/'Cova-main/reviewer_work/reviewer_1a_state_of_art/downloads/human_pancreas_norm_complexBatch.h5ad',backed='r')
pan_meta=pan.obs[['tech','celltype']].rename(columns={'tech':'Method','celltype':'CellType'}).copy(); pan.file.close()
rows=[]
for dataset,meta in [('PBMC',pbmc),('pancreas',pan_meta)]:
    if target not in ('both',dataset.lower()): continue
    for path in sorted(res.glob(dataset+'_*.emb.csv')):
        method=path.name.removesuffix('.emb.csv'); frame=pd.read_csv(path,index_col='cell')
        if method_filter and method.lower()!=method_filter: continue
        if set(frame.index)!=set(meta.index):raise ValueError(f'cell mismatch {method}')
        row=evaluate_embedding(frame.loc[meta.index].to_numpy(),meta,'Method','CellType',res/'metric_checkpoints'/f'{method}.json',{'dataset':dataset,'method':method},dataset=='pancreas')
        pre,post,w=re.search(r'_pre([01])_post([01])_w(03|07)$',method).groups()
        row.update(preL2=int(pre),postL2=int(post),weight={'03':.3,'07':.7}[w])
        rows.append(row)
df=pd.DataFrame(rows)
atomic_csv(df,res/f'extra_metrics_{target}.csv')
if target=='both':
    atomic_csv(df,res/'extra_metrics.csv'); write_json(res/'evaluation_complete.json',{'embeddings':len(df),'status':'complete','weights':[.3,.7]}); write_legend(res/'metric_legend.csv')
log(f'COMPLETE extra evaluation {target}: {len(df)} embeddings')
