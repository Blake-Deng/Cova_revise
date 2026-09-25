from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from evaluation_common import METRICS, atomic_csv, write_json, log

root = Path(__file__).resolve().parent
out = root / 'analysis'
out.mkdir(exist_ok=True)
df = pd.read_csv(root / 'results/ablation_metrics.csv')
assert len(df)==24 and not df.duplicated(['dataset','weight','preL2','postL2']).any()
rows = []
for (dataset, weight), group in df.groupby(['dataset','weight']):
    block = group.set_index(['preL2','postL2'])
    assert set(block.index)=={(0,0),(0,1),(1,0),(1,1)}
    for metric in METRICS:
        y = block[metric]
        if y.isna().all():
            continue
        assert np.isfinite(y).all()
        y00,y01,y10,y11 = [y.loc[p] for p in [(0,0),(0,1),(1,0),(1,1)]]
        pre = ((y10-y00)+(y11-y01))/2
        post = ((y01-y00)+(y11-y10))/2
        rows.append(dict(dataset=dataset, weight=weight, metric=metric,
                         pre_effect=pre, post_effect=post, interaction=y11-y10-y01+y00,
                         pre_when_post_on=y11-y01, post_when_pre_on=y11-y10,
                         larger_main_effect='pre' if abs(pre)>abs(post) else 'post'))
effects = pd.DataFrame(rows)
atomic_csv(effects, out / 'l2_factorial_effects.csv')
summary = effects.groupby(['dataset','metric'])[['pre_effect','post_effect','interaction']].agg(['mean', lambda x: x.abs().mean()])
summary.columns = [f'{a}_{"signed_mean" if b=="mean" else "mean_absolute"}' for a,b in summary.columns]
summary = summary.reset_index()
summary['larger_effect_across_weights'] = np.where(summary.pre_effect_mean_absolute > summary.post_effect_mean_absolute, 'pre','post')
atomic_csv(summary, out / 'l2_effect_summary.csv')
for dataset, group in summary.groupby('dataset'):
    fig, ax = plt.subplots(figsize=(9,4))
    x = np.arange(len(group))
    ax.bar(x-.18, group.pre_effect_mean_absolute, .36, label='pre-L2')
    ax.bar(x+.18, group.post_effect_mean_absolute, .36, label='post-L2')
    ax.set_xticks(x, group.metric, rotation=30, ha='right')
    ax.set_ylabel('Mean absolute main effect across tested weights')
    ax.set_title(dataset)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / f'{dataset}_l2_effects.pdf')
    plt.close(fig)
lines = ['# L2 ablation: descriptive effects', '',
         'Main effects average the on-minus-off difference over the other L2 setting.',
         'Interaction is y11 - y10 - y01 + y00. All metrics are scaled higher-is-better.',
         'These are descriptive differences from one seed, not significance tests.',
         'Weights are distinct settings, not independent biological replicates.',
         'No single cross-metric winner is declared; larger magnitude can reflect benefit or harm.', '']
for _, row in summary.iterrows():
    lines.append(f'- {row.dataset} / {row.metric}: larger absolute main effect = {row.larger_effect_across_weights}; '
                 f'pre={row.pre_effect_mean_absolute:.6f}, post={row.post_effect_mean_absolute:.6f}.')
(out / 'interpretation.md').write_text('\n'.join(lines)+'\n')
write_json(out / 'complete.json', {'embeddings': len(df), 'contrasts': len(effects)})
log('COMPLETE L2 effect analysis')
