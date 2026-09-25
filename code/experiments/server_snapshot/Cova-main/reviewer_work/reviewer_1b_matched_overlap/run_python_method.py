"""Matched Scanorama/scVI workers with atomic results and epoch checkpoints."""
from pathlib import Path
import argparse
import hashlib
import json
import time
import anndata as ad
import numpy as np
import pandas as pd


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--method', choices=['scvi', 'scanorama'], required=True)
    parser.add_argument('--epochs', type=int, default=200)
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    identity = {'method': args.method, 'epochs': args.epochs if args.method == 'scvi' else None,
                'dimensions': 50, 'seed': 123, 'input_sha256': sha(args.input / 'input.h5ad'),
                'worker_sha256': sha(__file__)}
    marker = out / 'complete.json'
    if marker.exists():
        saved = json.loads(marker.read_text())
        assert all(saved[k] == v for k, v in identity.items())
        assert sha(out / 'embedding.csv') == saved['embedding_sha256']
        print('VERIFIED', args.method, flush=True)
        return
    a = ad.read_h5ad(args.input / 'input.h5ad')
    cells = a.obs_names.copy()
    # Biological labels must not enter either method's fitting object.
    a.obs = a.obs[['tech']].copy()
    started = time.monotonic()
    if args.method == 'scanorama':
        import scanorama
        parts = [a[a.obs.tech == b].copy() for b in sorted(a.obs.tech.unique())]
        scanorama.integrate_scanpy(parts, dimred=50, seed=123, verbose=1)
        embedding = np.empty((a.n_obs, 50), dtype=np.float32)
        for part in parts:
            embedding[cells.get_indexer(part.obs_names)] = part.obsm['X_scanorama']
        identity['version'] = scanorama.__version__
    else:
        import scvi
        from lightning.pytorch.callbacks import Callback
        from scvi.train import TrainRunner, Trainer
        scvi.settings.seed = 123
        scvi.settings.num_threads = 4
        scvi.model.SCVI.setup_anndata(a, layer='counts', batch_key='tech')
        model = scvi.model.SCVI(a, n_latent=50, gene_likelihood='nb')
        resume = out / 'last.ckpt'
        spec = out / 'training_identity.json'
        if spec.exists():
            assert json.loads(spec.read_text()) == identity
        else:
            spec.write_text(json.dumps(identity, indent=2))

        class EpochCheckpoint(Callback):
            def on_train_epoch_end(self, trainer, pl_module):
                temporary = out / 'last.tmp'
                trainer.save_checkpoint(temporary)
                temporary.replace(resume)
                print(f'SCVI_EPOCH {trainer.current_epoch+1}/{args.epochs}', flush=True)

        class ResumeTrainer(Trainer):
            def fit(self, *arguments, **kwargs):
                if resume.exists():
                    kwargs['ckpt_path'] = str(resume)
                return super().fit(*arguments, **kwargs)

        class ResumeRunner(TrainRunner):
            _trainer_cls = ResumeTrainer

        model._train_runner_cls = ResumeRunner
        model.train(max_epochs=args.epochs, train_size=1.0, check_val_every_n_epoch=None,
                    early_stopping=False, batch_size=256, accelerator='cpu', devices=1,
                    callbacks=[EpochCheckpoint()], enable_checkpointing=False,
                    enable_progress_bar=False, default_root_dir=str(out))
        embedding = model.get_latent_representation()
        model.save(out / 'model', overwrite=True)
        identity['version'] = scvi.__version__
        identity['count_input_caveat'] = 'Fractional supplied counts retained. This is not a verified raw-integer-count scVI benchmark.'
    assert embedding.shape == (a.n_obs, 50) and np.isfinite(embedding).all()
    frame = pd.DataFrame(embedding, index=cells).rename_axis('cell')
    temporary = out / 'embedding.tmp'
    frame.to_csv(temporary)
    temporary.replace(out / 'embedding.csv')
    identity.update(cells=a.n_obs, genes=a.n_vars, seconds_this_run=time.monotonic()-started,
                    embedding_sha256=sha(out / 'embedding.csv'))
    tmp = out / 'complete.tmp'
    tmp.write_text(json.dumps(identity, indent=2))
    tmp.replace(marker)
    print('METHOD_COMPLETE', args.method, a.n_obs, 50, flush=True)


if __name__ == '__main__':
    main()
