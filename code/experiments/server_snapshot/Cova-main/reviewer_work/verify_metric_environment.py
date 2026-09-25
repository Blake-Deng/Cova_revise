"""Exercise all six scIB metrics and checkpoint resume on a small fixture."""
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from evaluation_common import METRICS, evaluate_embedding, log

rng = np.random.default_rng(123)
labels = np.repeat(['shared_a', 'shared_b', 'isolated'], [120, 120, 60])
batches = np.tile(['batch_a', 'batch_b'], 150)
batches[240:] = 'batch_a'
meta = pd.DataFrame({'batch': batches, 'label': labels}, index=[f'cell{i}' for i in range(300)])
emb = rng.normal(size=(300, 8))
emb[120:240, 0] += 2
emb[240:, 1] += 2
with tempfile.TemporaryDirectory() as directory:
    checkpoint = Path(directory) / 'metrics.json'
    row = evaluate_embedding(emb, meta, 'batch', 'label', checkpoint, {'method': 'smoke'}, True)
    assert all(np.isfinite(row[key]) for key in METRICS)
    resumed = evaluate_embedding(emb, meta, 'batch', 'label', checkpoint, {'method': 'smoke'}, True)
    assert row == resumed
log('PASS: all six scIB metrics and checkpoint resume')
