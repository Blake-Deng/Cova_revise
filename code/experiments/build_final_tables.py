#!/usr/bin/env python3
"""Rebuild response numeric tables from saved evaluations; never replace release tables.

Default: reconstruct using the archived 126 final-metric checkpoints and population
records. --workspace uses newly generated results. All comparisons use matching
row keys; rebuilding from records is not an integration-method rerun.
"""
import argparse
import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
METRICS = ['iLISI', 'cLISI', 'ASW_batch', 'ASW_celltype', 'isolated_F1', 'isolated_ASW']
PROTOCOL = 'Original manuscript: lisi 1.0 mean; SeuratIntegrate ScoreASW/Rfast Euclidean'
LABELS = dict(zip(['cova', 'cca', 'rpca', 'harmony', 'mnn', 'scvi', 'scanorama', 'pca'],
                  ['Cova', 'CCA', 'RPCA', 'Harmony', 'fastMNN', 'scVI', 'Scanorama', 'PCA']))


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def write(path, rows):
    assert rows
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--workspace', type=Path)
    args = p.parse_args()
    out = args.output.resolve()
    if out == REPO or REPO in out.parents:
        p.error('Use an output directory outside the release.')
    out.mkdir(parents=True, exist_ok=True)
    records = REPO / 'validation/experiment_records'
    review = args.workspace.resolve() / 'Cova-main/reviewer_work' if args.workspace else records
    score_dir = args.workspace.resolve() / 'final_original_metrics/results' if args.workspace else records / 'original_metric_scores'
    numeric = REPO / 'tables/numeric'
    panroot = review / 'reviewer_1b_matched_overlap/full'
    previous_l2 = read(review / 'reviewer_2_l2_sweep_11/results/ablation_metrics_11_weights.csv')
    old_pan = read(panroot / 'aggregate_metrics.csv')
    pertype = read(panroot / 'per_celltype_metrics.csv')

    def score(id):
        value = json.loads((score_dir / (id + '.json')).read_text())
        assert all(math.isfinite(float(value[m])) for m in METRICS[:4])
        return value

    def scored(row, id):
        result = dict(row)
        values = score(id)
        for m in METRICS[:4]:
            result[m] = values[m]
        result['evaluation_protocol'] = PROTOCOL
        if 'evaluation_id' in result:
            result['evaluation_id'] = values.get('provenance', '')
        return result

    assert len(previous_l2) == 88 and len(old_pan) == 16 and len(pertype) == 224
    l2 = [scored(row, row['method']) for row in previous_l2]
    lookup = {(r['dataset'], int(r['preL2']), int(r['postL2']), round(float(r['weight']), 1)): r for r in l2}
    assert len(lookup) == 88
    assert all((dataset, pre, post, i/10) in lookup for dataset in ['PBMC', 'pancreas']
               for pre in [0, 1] for post in [0, 1] for i in range(11))
    generated = {'l2_all_88_embeddings.csv': l2, 'pancreas_per_celltype_all_224.csv': pertype}
    pb = []
    for old in read(numeric / 'pbmc_7_methods.csv'):
        method = old['method']
        row = dict(method=method, cells=10434, dimensions=30)
        pb.append(scored(row, 'PBMC_pre1_post1_w05' if method == 'cova' else 'PBMC_' + method))
    generated['pbmc_7_methods.csv'] = pb
    for scenario in ['full', 'controlled']:
        rows = []
        for old in old_pan:
            if old['scenario'] != scenario:
                continue
            row = scored(old, 'pancreas_' + scenario + '_' + old['method'] + '_all')
            shared = score('pancreas_' + scenario + '_' + old['method'] + '_shared')
            row.update(shared_iLISI=shared['iLISI'], shared_ASW_batch=shared['ASW_batch'])
            assert int(row['shared_cells']) == shared['cells']
            rows.append(row)
        generated['pancreas_' + scenario + '_8_methods.csv'] = rows
    effects, contrasts = [], []
    for dataset in ['PBMC', 'pancreas']:
        for metric in METRICS[:4] if dataset == 'PBMC' else METRICS:
            vals = []
            for i in range(11):
                w = i/10
                y = {(a, b): float(lookup[dataset, a, b, w][metric]) for a in [0, 1] for b in [0, 1]}
                pre = ((y[1,1]-y[0,1]) + (y[1,0]-y[0,0]))/2
                post = ((y[1,1]-y[1,0]) + (y[0,1]-y[0,0]))/2
                interaction = y[1,1]-y[1,0]-y[0,1]+y[0,0]
                vals.append((pre, post, interaction))
                contrasts.append(dict(dataset=dataset, weight=w, metric=metric, pre_effect=pre,
                    post_effect=post, interaction=interaction, pre_when_post_on=y[1,1]-y[0,1],
                    post_when_pre_on=y[1,1]-y[1,0], larger_main_effect='pre' if abs(pre)>=abs(post) else 'post',
                    protocol_group='Original 30-dimensional L2 ablation; complete 11-weight grid; original manuscript scoring'))
            effect = dict(dataset=dataset, metric=metric, weights=11)
            for j, name in enumerate(['pre', 'post', 'interaction']):
                effect[name + '_signed_mean'] = sum(v[j] for v in vals)/11
                effect[name + '_mean_absolute'] = sum(abs(v[j]) for v in vals)/11
            effects.append(effect)
    generated['l2_signed_contrasts_110.csv'] = contrasts
    generated['l2_effects_11_weights_recomputed.csv'] = effects
    generated['l2_both_steps_11_weight_sensitivity.csv'] = [lookup[d, 1, 1, i/10] for d in ['PBMC', 'pancreas'] for i in range(11)]
    generated['exclusive_acinar_delta_diagnostics.csv'] = [r for r in pertype if r['scenario']=='controlled' and r['celltype'] in ['acinar','delta']]
    rare = []
    for celltype in [r['celltype'] for r in read(numeric/'rare_celltype_f1_all_methods_full.csv')]:
        source = [r for r in pertype if r['scenario']=='full' and r['celltype']==celltype]
        item = dict(celltype=celltype, cells=source[0]['cells'], batches=source[0]['batches_present'])
        item.update({LABELS[r['method']]:r['F1'] for r in source})
        rare.append(item)
    generated['rare_celltype_f1_all_methods_full.csv'] = rare
    composition = []
    full = {r['celltype']:r for r in pertype if r['method']=='cova' and r['scenario']=='full'}
    controlled = {r['celltype']:r for r in pertype if r['method']=='cova' and r['scenario']=='controlled'}
    for label in full:
        a,b = full[label],controlled[label]
        composition.append(dict(celltype=label, full_cells=a['cells'], full_batches=a['batches_present'],
            full_fraction=a['fraction'], controlled_cells=b['cells'], controlled_batches=b['batches_present'],
            controlled_fraction=b['fraction'], rare_below_1pct=a['rare_below_1pct'],
            full_scib_isolated=a['scib_isolated'], controlled_scib_isolated=b['scib_isolated']))
    generated['population_composition.csv'] = composition
    rules = []
    design = {'acinar':'celseq', 'delta':'celseq2', 'gamma':'celseq2;inDrop1;inDrop2;inDrop3;inDrop4'}
    for label,batches in design.items():
        a,b = full[label],controlled[label]
        rules.append(dict(scenario='controlled', celltype=label, retained_tech_batches=batches,
            full_cells=a['cells'], retained_cells=b['cells'], removed_cells=int(a['cells'])-int(b['cells']),
            full_batches=a['batches_present'], retained_batches=b['batches_present'],
            resulting_overlap='batch-exclusive' if label!='gamma' else 'partially overlapping',
            rule_note='Cell selection precedes method fitting; all other cell types unchanged; no duplicated cells'))
    generated['pancreas_retention_rules.csv'] = rules
    keys = {
        'pbmc_7_methods.csv':['method'], 'l2_all_88_embeddings.csv':['method'],
        'l2_both_steps_11_weight_sensitivity.csv':['method'],
        'pancreas_full_8_methods.csv':['method'], 'pancreas_controlled_8_methods.csv':['method'],
        'l2_signed_contrasts_110.csv':['dataset','metric','weight'],
        'l2_effects_11_weights_recomputed.csv':['dataset','metric'],
        'pancreas_per_celltype_all_224.csv':['scenario','method','celltype'],
        'exclusive_acinar_delta_diagnostics.csv':['scenario','method','celltype'],
        'rare_celltype_f1_all_methods_full.csv':['celltype'], 'population_composition.csv':['celltype'],
        'pancreas_retention_rules.csv':['celltype'],
    }
    # Provenance paths/identities and explanatory prose are not scientific numeric cells.
    ignore = {'evaluation_id','input_directory','evaluation_protocol','protocol_group','rule_note',
              'retained_tech_batches','resulting_overlap'}
    audit=[]
    for name, data in generated.items():
        write(out/name, data)
        ref=read(numeric/name)
        def key(row):
            return tuple(str(float(row[k])) if k=='weight' else str(row[k]) for k in keys[name])
        actual={key(r):r for r in data}; expected={key(r):r for r in ref}
        assert set(actual)==set(expected) and len(actual)==len(data),name
        checked=0; maximum=0.
        for k in expected:
            for field,value in expected[k].items():
                if field in ignore or field not in actual[k]:
                    continue
                got=actual[k][field]
                try:
                    x,y=float(value),float(got)
                    if math.isnan(x) and math.isnan(y):continue
                    delta=abs(x-y);maximum=max(maximum,delta);checked+=1
                    assert delta <= 1e-12,(name,k,field,x,y)
                except (ValueError,TypeError):
                    assert str(value)==str(got),(name,k,field,value,got)
        audit.append(dict(file=name, rows=len(data), numeric_cells_checked=checked,
                          maximum_absolute_difference=maximum, matches_delivered_tables=True))
    (out/'table_rebuild_audit.json').write_text(json.dumps(dict(
        source='new workspace evaluations' if args.workspace else 'archived recorded evaluations',
        fitting_performed_by_this_command=False, status='passed', tables=audit),indent=2)+'\n')
    print(json.dumps(dict(status='passed',tables=len(audit),numeric_cells_checked=sum(x['numeric_cells_checked'] for x in audit))))


if __name__ == '__main__':
    main()
