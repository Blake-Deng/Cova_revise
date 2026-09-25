from pathlib import Path
import json
import time
import anndata as ad
import numpy as np
import pandas as pd
import scvi
from scipy.io import mmread
from lightning.pytorch.callbacks import Callback
from scvi.train import TrainRunner, Trainer

root = Path(__file__).resolve().parent / 'pbmc'
src, out = root / 'input', root / 'results'
scvi.settings.seed = 123
scvi.settings.num_threads = 4
meta = pd.read_csv(src / 'metadata.csv', index_col='cell')
genes = pd.read_csv(src / 'genes.csv')['gene'].astype(str)
counts = mmread(src / 'counts.mtx').T.tocsr()
assert (counts.data>=0).all() and np.allclose(counts.data, np.round(counts.data))
train = ad.AnnData(counts, obs=meta, var=pd.DataFrame(index=genes))
scvi.model.SCVI.setup_anndata(train, batch_key='Method')
model = scvi.model.SCVI(train, n_latent=30, gene_likelihood='nb')
start = time.monotonic()
print('START PBMC scVI: 200 epochs, CPU, raw counts', flush=True)
ckpt_dir = out / 'training_checkpoints'
resume = ckpt_dir / 'last.ckpt'


class EpochCheckpoint(Callback):
    def on_train_epoch_end(self, trainer, pl_module):
        ckpt_dir.mkdir(exist_ok=True)
        temporary = ckpt_dir / 'last.tmp'
        trainer.save_checkpoint(temporary)
        temporary.replace(resume)
        print(f'SCVI_EPOCH_SAVED {trainer.current_epoch + 1}/200', flush=True)


class ResumeTrainer(Trainer):
    def fit(self, *args, **kwargs):
        if resume.exists():
            kwargs['ckpt_path'] = str(resume)
        return super().fit(*args, **kwargs)


class ResumeRunner(TrainRunner):
    _trainer_cls = ResumeTrainer


# scVI 1.2 passes trainer options to __init__, but Lightning resumes via fit().
model._train_runner_cls = ResumeRunner
model.train(max_epochs=200, train_size=1.0, check_val_every_n_epoch=None,
            early_stopping=False, batch_size=256, accelerator='cpu', devices=1,
            callbacks=[EpochCheckpoint()], enable_checkpointing=False, enable_progress_bar=False)
frame = pd.DataFrame(model.get_latent_representation(), index=meta.index)
assert frame.shape == (len(meta), 30) and np.isfinite(frame.to_numpy()).all()
model.save(out / 'scvi_model', overwrite=True)
temporary = out / 'scvi_embedding.tmp'
frame.rename_axis('cell').reset_index().to_csv(temporary, index=False)
temporary.replace(out / 'scvi_embedding.csv')
(out / 'scvi_runtime.json').write_text(json.dumps({'seconds_this_run': time.monotonic()-start,
    'version': scvi.__version__, 'seed': 123, 'epochs': 200}, indent=2))
print('DONE PBMC scVI', flush=True)
