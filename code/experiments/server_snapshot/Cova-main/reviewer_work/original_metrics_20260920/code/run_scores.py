#!/usr/bin/env python3
"""Exact author evaluation of existing embeddings, with hashed restart records."""
import csv, hashlib, json, os, subprocess, sys, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
WORK=Path(__file__).resolve().parents[1]
ROOT=WORK.parents[2]
REVIEW=WORK.parent
OLD=ROOT/'draft/response_letter_20260920_terminology'
def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
    return h.hexdigest()
def read(path):
    with open(path) as f:return list(csv.DictReader(f))
def dump(path,data):path.write_text(json.dumps(data,indent=2)+'\n')
def manifest():
    jobs=[]
    evaluator=sha(WORK/'code/score_original.R')+sha(ROOT/'Cova-main/src/step03_pbmcsca_coval.R')
    def add(id,emb,meta,cells,dims,subset='all',batch='Method',ctype='CellType'):
        assert emb.is_file() and meta.is_file(),(emb,meta)
        # Python exports number dimensions from 0; Seurat requires DR_1 etc.
        # Change only the header bytes in a local copy; never change coordinates.
        header_source=None
        with emb.open('rb') as f:header=f.readline();remaining=f.read()
        if next(csv.reader([header.decode().strip()]))[1]=='0':
            header_source=dict(path=str(emb),sha256=sha(emb))
            target=WORK/'normalized_headers'/f'{id}.csv'
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(('cell,'+','.join('DR_'+str(i+1) for i in range(dims))+'\n').encode()+remaining)
            assert target.read_bytes().split(b'\n',1)[1]==remaining
            emb=target
        j=dict(id=id,embedding=str(emb),metadata=str(meta),cells=cells,dimensions=dims,
               subset=subset,batch_column=batch,type_column=ctype,embedding_sha256=sha(emb),
               metadata_sha256=sha(meta),evaluator_sha256=evaluator)
        if header_source:j['header_only_source']=header_source
        j['provenance']=hashlib.sha256(json.dumps(j,sort_keys=True).encode()).hexdigest()
        j['output']=str(WORK/'results'/f'{id}.json')
        jobs.append(j)
    for r in read(OLD/'tables/l2_all_88_embeddings.csv'):
        w=round(float(r['weight']),1)
        origin='reviewer_2_l2_ablation' if w in (.1,.5,1.) else 'reviewer_2_l2_ablation_extra' if w in (.3,.7) else 'reviewer_2_l2_sweep_11'
        add(r['method'],REVIEW/origin/'results'/f"{r['method']}.emb.csv",REVIEW/'reviewer_2_l2_sweep_11/results/metadata'/f"{r['dataset']}_metadata.csv",int(r['cells']),int(r['dimensions']))
    pb=REVIEW/'reviewer_1a_state_of_art/pbmc'
    for m in ['cca','rpca','harmony','mnn','scvi','scanorama']:
        add('PBMC_'+m,pb/('input' if m in ['cca','rpca','harmony','mnn'] else 'results')/f'{m}_embedding.csv',pb/'input/metadata.csv',10434,30)
    for scenario in ['full','controlled']:
        for r in read(OLD/'tables'/f'pancreas_{scenario}_8_methods.csv'):
            inp=Path(r['input_directory']);m=r['method']
            for subset in ['all','shared']:
                add(f'pancreas_{scenario}_{m}_{subset}',inp.parent/'methods'/m/'embedding.csv',inp/'metadata.csv',int(r['cells']),int(r['dimensions']),subset,'tech','celltype')
    assert len(jobs)==126
    (WORK/'jobs').mkdir(exist_ok=True)
    for j in jobs:dump(WORK/'jobs'/f"{j['id']}.json",j)
    dump(WORK/'input_manifest.json',jobs)
    return jobs
def run(j):
    out=Path(j['output'])
    if out.exists():
        assert json.loads(out.read_text())['provenance']==j['provenance'],j['id']
        return j['id']+' cached'
    env=os.environ.copy()
    env.update(LC_ALL='C',LANG='C',LD_LIBRARY_PATH='/home/toolkit/alt/lib:/home/toolkit/alt/lib64',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
    with (WORK/'logs'/f"{j['id']}.log").open('w') as log:
        subprocess.run(['/home/toolkit/local/bin/Rscript',str(WORK/'code/score_original.R'),str(WORK/'jobs'/f"{j['id']}.json")],env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    return j['id']+' complete'
if __name__=='__main__':
    jobs=manifest()
    if '--manifest-only' in sys.argv:print('Prepared',len(jobs),'jobs');sys.exit(0)
    assert json.loads((WORK/'validation/smoke.json').read_text())['status']=='passed'
    errors=[]
    with ThreadPoolExecutor(max_workers=12) as pool:
        pending={pool.submit(run,j):j for j in jobs}
        for i,f in enumerate(as_completed(pending),1):
            try:print(time.strftime('%F %T'),i,'/',len(jobs),f.result(),flush=True)
            except Exception as e:
                errors.append(dict(id=pending[f]['id'],error=str(e)))
                print('FAILED',errors[-1],flush=True)
    dump(WORK/'validation/batch_status.json',dict(status='failed' if errors else 'complete',jobs=len(jobs),errors=errors))
    if errors:sys.exit(1)
