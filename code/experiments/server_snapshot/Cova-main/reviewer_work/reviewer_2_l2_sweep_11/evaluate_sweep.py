#!/usr/bin/env python3
"""Resume the six missing weights, then validate and combine all 11 weights.

Use the same evaluation_common.py protocol as the original 30-PC ablation.
Workers only write their own checkpoints/results/logs. The parent writes the
88-row summary after all workers succeed. Values are never interpolated.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import fcntl
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import subprocess
import sys

# Bound threads before importing numpy, scanpy or their compiled libraries.
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
             "VECLIB_MAXIMUM_THREADS", "BLIS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_var] = os.environ.get("COVA_EVAL_THREADS", "1")
os.environ["NUMBA_NUM_THREADS"] = os.environ.get("COVA_EVAL_THREADS", "1")

WORK = Path(__file__).resolve().parent
REVIEW = WORK.parent
RES = WORK / "results"
LOGS = WORK / "logs"
sys.path.insert(0, str(REVIEW))
METRICS = ["iLISI", "cLISI", "ASW_batch", "ASW_celltype", "isolated_F1", "isolated_ASW"]
TOKENS = {"00": 0.0, "01": 0.1, "02": 0.2, "03": 0.3, "04": 0.4,
          "05": 0.5, "06": 0.6, "07": 0.7, "08": 0.8, "09": 0.9, "1": 1.0}
NEW_TOKENS = ("00", "02", "04", "06", "08", "09")
DATASETS = ("PBMC", "pancreas")
EXPECTED_CELLS = {"PBMC": 10434, "pancreas": 16382}
METHOD_RE = re.compile(r"^(PBMC|pancreas)_pre([01])_post([01])_w(00|01|02|03|04|05|06|07|08|09|1)$")


def log(message):
    print(f"{datetime.now().isoformat(timespec='seconds')} {message}", flush=True)


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def json_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp.{os.getpid()}")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")
    tmp.replace(path)


def atomic_csv(frame, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp.{os.getpid()}")
    frame.to_csv(tmp, index=False, float_format="%.17g")
    tmp.replace(path)


def parse_method(method):
    match = METHOD_RE.fullmatch(method)
    if match is None:
        raise ValueError(f"Unrecognized method: {method}")
    dataset, pre, post, token = match.groups()
    return {"dataset": dataset, "method": method, "preL2": int(pre),
            "postL2": int(post), "weight": TOKENS[token]}


def new_methods():
    return [f"{dataset}_pre{pre}_post{post}_w{token}"
            for dataset in DATASETS for pre in (0, 1) for post in (0, 1)
            for token in NEW_TOKENS]


def metadata_path(dataset):
    return RES / "metadata" / f"{dataset}_metadata.csv"


def prepare_metadata():
    """Extract once in the parent; save both source and ordered-label hashes."""
    import anndata as ad
    import pandas as pd
    sources = {
        "PBMC": REVIEW / "reviewer_2_l2_ablation/pbmc_metadata.csv",
        "pancreas": REVIEW / "reviewer_1a_state_of_art/downloads/human_pancreas_norm_complexBatch.h5ad",
    }
    manifest_path = RES / "metadata/provenance.json"
    stamp = {name: {"path": str(p), "bytes": p.stat().st_size,
                    "mtime_ns": p.stat().st_mtime_ns} for name, p in sources.items()}
    if manifest_path.exists():
        saved = json.loads(manifest_path.read_text())
        if saved["source_files"] != stamp:
            raise RuntimeError("Metadata sources changed; refusing to reuse cached metadata/checkpoints")
        for dataset in DATASETS:
            if sha256(metadata_path(dataset)) != saved["metadata"][dataset]["sha256"]:
                raise RuntimeError(f"Cached {dataset} metadata changed")
        return saved
    for dataset, source in sources.items():
        if dataset == "PBMC":
            meta = pd.read_csv(source, index_col="cell")[["Method", "CellType"]]
        else:
            pan = ad.read_h5ad(source, backed="r")
            try:
                meta = pan.obs[["tech", "celltype"]].rename(
                    columns={"tech": "Method", "celltype": "CellType"}).copy()
            finally:
                pan.file.close()
        meta.index = meta.index.astype(str)
        meta.index.name = "cell"
        if (len(meta) != EXPECTED_CELLS[dataset] or not meta.index.is_unique
                or meta.isna().any().any()):
            raise ValueError(f"Invalid source metadata: {dataset}")
        atomic_csv(meta.reset_index(), metadata_path(dataset))
    saved = {"source_files": stamp, "metadata": {}}
    for dataset in DATASETS:
        saved["metadata"][dataset] = {"path": str(metadata_path(dataset)),
                                       "sha256": sha256(metadata_path(dataset)),
                                       "cells": EXPECTED_CELLS[dataset]}
    atomic_json(manifest_path, saved)
    log("Prepared and validated metadata for both datasets")
    return saved


def read_metadata(dataset):
    import pandas as pd
    meta = pd.read_csv(metadata_path(dataset), index_col="cell", keep_default_na=False)
    meta.index = meta.index.astype(str)
    if (len(meta) != EXPECTED_CELLS[dataset] or not meta.index.is_unique
            or meta.isna().any().any() or (meta == "").any().any()):
        raise ValueError(f"Invalid cached metadata: {dataset}")
    return meta


def read_embedding(path, dataset, meta):
    import numpy as np
    import pandas as pd
    frame = pd.read_csv(path, index_col="cell", float_precision="round_trip")
    frame.index = frame.index.astype(str)
    if (frame.shape != (EXPECTED_CELLS[dataset], 30) or not frame.index.is_unique
            or set(frame.index) != set(meta.index)):
        raise ValueError(f"Embedding cell IDs or 30-PC shape mismatch: {path}, {frame.shape}")
    emb = frame.loc[meta.index].to_numpy()
    if not np.isfinite(emb).all():
        raise ValueError(f"Non-finite embedding: {path}")
    return emb


def metric_check(row, identity):
    import numpy as np
    for field, expected in identity.items():
        if field == "weight":
            same = np.isclose(float(row[field]), expected, rtol=0, atol=1e-12)
        else:
            same = row[field] == expected
        if not same:
            raise ValueError(f"Result identity mismatch {identity['method']}: {field}")
    if int(row["cells"]) != EXPECTED_CELLS[identity["dataset"]] or int(row["dimensions"]) != 30:
        raise ValueError(f"Wrong cells/dimensions: {identity['method']}")
    required = METRICS if identity["dataset"] == "pancreas" else METRICS[:4]
    for key in required:
        value = float(row[key])
        if not np.isfinite(value) or not -1e-9 <= value <= 1 + 1e-9:
            raise ValueError(f"Invalid scaled metric: {identity['method']} {key}={value}")
    if identity["dataset"] == "PBMC":
        for key in METRICS[4:]:
            if key in row and row[key] is not None and not np.isnan(float(row[key])):
                raise ValueError(f"Unexpected PBMC isolated metric: {identity['method']} {key}")


def evaluator_provenance(method, metadata):
    identity = parse_method(method)
    path = RES / f"{method}.emb.csv"
    packages = {}
    for name in ("numpy", "pandas", "anndata", "scanpy", "scib", "leidenalg", "igraph", "numba"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = "not-distributed"
    return {"identity": identity, "embedding_path": str(path),
            "embedding_sha256": sha256(path),
            "metadata_sha256": metadata["metadata"][identity["dataset"]]["sha256"],
            "evaluation_common_sha256": sha256(REVIEW / "evaluation_common.py"),
            "protocol": "original 30-PC L2 sweep; scaled scIB graph LISI/ASW; pancreas isolated metrics",
            "packages": packages}


def evaluate_one(method):
    from evaluation_common import evaluate_embedding
    if method not in new_methods():
        raise ValueError(f"Method is outside the missing six-weight grid: {method}")
    lock_path = RES / "locks" / f"{method}.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        metadata = prepare_metadata()
        provenance = evaluator_provenance(method, metadata)
        provenance_path = RES / "provenance" / f"{method}.json"
        checkpoint = RES / "metric_checkpoints" / f"{method}.json"
        if provenance_path.exists():
            if json.loads(provenance_path.read_text()) != provenance:
                raise RuntimeError(f"Input/protocol changed for {method}; refusing stale checkpoint reuse")
        elif checkpoint.exists():
            raise RuntimeError(f"Unbound checkpoint without provenance: {method}")
        else:
            atomic_json(provenance_path, provenance)
        identity = parse_method(method)
        meta = read_metadata(identity["dataset"])
        emb = read_embedding(RES / f"{method}.emb.csv", identity["dataset"], meta)
        if checkpoint.exists():
            cached = json.loads(checkpoint.read_text())
            if cached.get("provenance_sha256") != json_hash(provenance):
                raise RuntimeError(f"Checkpoint provenance mismatch: {method}")
        row = evaluate_embedding(emb, meta, "Method", "CellType", checkpoint,
                                 {**identity, "provenance_sha256": json_hash(provenance)},
                                 identity["dataset"] == "pancreas")
        metric_check(row, identity)
        atomic_json(RES / "method_results" / f"{method}.json", row)
        log(f"COMPLETE {method}")


def aggregate():
    import numpy as np
    import pandas as pd
    from evaluation_common import write_legend
    metadata = prepare_metadata()
    metas = {dataset: read_metadata(dataset) for dataset in DATASETS}
    old_sources = [
        (REVIEW / "reviewer_2_l2_ablation/results/ablation_metrics.csv", 24),
        (REVIEW / "reviewer_2_l2_ablation_extra/results/extra_metrics_pbmc.csv", 8),
        (REVIEW / "reviewer_2_l2_ablation_extra/results/extra_metrics_pancreas.csv", 8),
    ]
    rows, inventory, source_manifest = [], [], []
    for source, expected_rows in old_sources:
        old = pd.read_csv(source, float_precision="round_trip")
        if len(old) != expected_rows:
            raise ValueError(f"Expected {expected_rows} source rows: {source}, found {len(old)}")
        source_manifest.append({"path": str(source), "rows": len(old), "sha256": sha256(source)})
        for row in old.to_dict("records"):
            identity = parse_method(row["method"])
            metric_check(row, identity)
            emb_path = source.parent / f"{row['method']}.emb.csv"
            # Confirm the existing exported embeddings use the same cell set;
            # their original evaluators explicitly reorder to these labels.
            read_embedding(emb_path, identity["dataset"], metas[identity["dataset"]])
            checkpoint = source.parent / "metric_checkpoints" / f"{row['method']}.json"
            cached = json.loads(checkpoint.read_text())
            for key in METRICS if identity["dataset"] == "pancreas" else METRICS[:4]:
                if not np.isclose(float(cached[key]), float(row[key]), rtol=0, atol=1e-14):
                    raise ValueError(f"Existing CSV/checkpoint disagreement: {row['method']} {key}")
            rows.append(row)
            inventory.append({**identity, "status": "reused measured result",
                              "embedding_path": str(emb_path), "embedding_sha256": sha256(emb_path),
                              "metadata_sha256": metadata["metadata"][identity["dataset"]]["sha256"],
                              "metrics_source": str(source), "checkpoint_path": str(checkpoint)})
    for method in new_methods():
        identity = parse_method(method)
        row_path = RES / "method_results" / f"{method}.json"
        if not row_path.exists():
            raise RuntimeError(f"Incomplete evaluation: missing {row_path}")
        row = json.loads(row_path.read_text())
        metric_check(row, identity)
        provenance = evaluator_provenance(method, metadata)
        saved = json.loads((RES / "provenance" / f"{method}.json").read_text())
        if provenance != saved or row.get("provenance_sha256") != json_hash(provenance):
            raise RuntimeError(f"Stale result provenance: {method}")
        rows.append(row)
        inventory.append({**identity, "status": "new measured result",
                          "embedding_path": provenance["embedding_path"],
                          "embedding_sha256": provenance["embedding_sha256"],
                          "metadata_sha256": provenance["metadata_sha256"],
                          "metrics_source": str(row_path),
                          "checkpoint_path": str(RES / "metric_checkpoints" / f"{method}.json")})
    columns = ["dataset", "method", "cells", "dimensions", "preL2", "postL2", "weight"] + METRICS
    frame = pd.DataFrame(rows).reindex(columns=columns)
    keys = ["dataset", "preL2", "postL2", "weight"]
    if len(frame) != 88 or frame.duplicated(keys).any():
        raise ValueError(f"Expected exactly 88 unique results; found {len(frame)}")
    for group, sub in frame.groupby(keys[:3]):
        if len(sub) != 11 or not np.allclose(sorted(sub.weight), np.arange(11) / 10, rtol=0, atol=1e-12):
            raise ValueError(f"Incomplete 11-weight grid: {group}")
    if frame.groupby(keys[:3]).ngroups != 8:
        raise ValueError("Missing dataset/pre-L2/post-L2 group")
    frame = frame.sort_values(keys).reset_index(drop=True)
    inventory_frame = pd.DataFrame(inventory).sort_values(keys).reset_index(drop=True)
    atomic_csv(frame, RES / "ablation_metrics_11_weights.csv")
    atomic_csv(inventory_frame, RES / "weight_inventory.csv")
    write_legend(RES / "metric_legend.csv")
    notes = [
        "Every curve point is a measured result; no interpolation was used.",
        "This table uses the original 30-PC L2 ablation, separate from the 50-PC matched pancreas benchmark.",
        "Weights are sensitivity settings, not independent biological replicates.",
        "At weight 0 the covariance correction reduces approximately to identity; enabled pre/post L2 still applies.",
        "All six metrics are scaled scIB scores with higher values preferred; these are not raw historical LISI values.",
        "PBMC isolated-label metrics were not evaluated and remain blank.",
        "Original 0.1/0.5/1.0 and added 0.3/0.7 scores are reused; 0.0/0.2/0.4/0.6/0.8/0.9 are newly evaluated.",
        "Existing result provenance is audited retrospectively against CSV/checkpoint values and exported cell IDs; new checkpoints are hash-bound before evaluation.",
    ]
    (RES / "README.txt").write_text("Full 11-weight Cova L2 sensitivity experiment\n\n" + "\n".join(notes) + "\n")
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        vendor = REVIEW / "build_editable_ppt/vendor"
        sys.path.insert(0, str(vendor))
    xlsx_path = RES / "ablation_metrics_11_weights.xlsx"
    try:
        tmp = RES / "ablation_metrics_11_weights.tmp.xlsx"
        with pd.ExcelWriter(tmp, engine="openpyxl") as writer:
            frame.to_excel(writer, sheet_name="All 88 results", index=False)
            for dataset in DATASETS:
                frame[frame.dataset == dataset].to_excel(writer, sheet_name=dataset, index=False)
            inventory_frame.to_excel(writer, sheet_name="Provenance", index=False)
            pd.read_csv(RES / "metric_legend.csv").to_excel(writer, sheet_name="Metric legend", index=False)
            pd.DataFrame({"Notes": notes}).to_excel(writer, sheet_name="Read me", index=False)
            for sheet in writer.book.worksheets:
                sheet.freeze_panes = "A2"
                sheet.auto_filter.ref = sheet.dimensions
            for name in ("All 88 results", *DATASETS):
                sheet = writer.book[name]
                for line in sheet.iter_rows(min_row=2, min_col=8):
                    for cell in line:
                        cell.number_format = "0.000"
        tmp.replace(xlsx_path)
    except ImportError:
        log("openpyxl unavailable: complete full-precision CSV tables are provided")
    manifest = {"status": "complete", "completed_utc": datetime.now(timezone.utc).isoformat(),
                "rows": len(frame), "new_embeddings": 48, "reused_embeddings": 40,
                "weights": [i / 10 for i in range(11)], "dimensions": 30,
                "metadata": metadata, "reused_sources": source_manifest,
                "evaluator_sha256": sha256(REVIEW / "evaluation_common.py"),
                "wrapper_sha256": sha256(__file__), "notes": notes,
                "table_sha256": sha256(RES / "ablation_metrics_11_weights.csv")}
    atomic_json(RES / "evaluation_complete.json", manifest)
    log("COMPLETE: 88 unique measured results, 11 weights for all 8 dataset/L2 groups")


def run_worker(method):
    path = LOGS / f"evaluate_{method}.log"
    with path.open("a") as out:
        process = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--method", method],
                                 stdout=out, stderr=subprocess.STDOUT, check=False)
    if process.returncode:
        raise RuntimeError(f"{method} exited {process.returncode}; see {path}")
    return method


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=12, help="Concurrent independent embedding evaluations")
    parser.add_argument("--method", choices=new_methods(), help="Evaluate one method only; no aggregate writes")
    parser.add_argument("--aggregate", action="store_true", help="Validate and combine completed results only")
    parser.add_argument("--prepare-metadata", action="store_true", help="Extract and validate metadata only")
    args = parser.parse_args()
    if args.workers < 1 or args.workers > 24:
        parser.error("--workers must be between 1 and 24")
    RES.mkdir(parents=True, exist_ok=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    if args.method:
        evaluate_one(args.method)
    elif args.aggregate:
        aggregate()
    elif args.prepare_metadata:
        prepare_metadata()
    else:
        prepare_metadata()
        missing = [m for m in new_methods() if not (RES / f"{m}.emb.csv").exists()]
        if missing:
            raise RuntimeError(f"Missing {len(missing)} embeddings; first missing: {missing[0]}")
        log(f"START 48 method evaluations with {args.workers} workers and {os.environ['NUMBA_NUM_THREADS']} thread(s) each")
        failures = []
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {pool.submit(run_worker, method): method for method in new_methods()}
            for i, future in enumerate(as_completed(futures), 1):
                try:
                    log(f"FINISHED {i}/48 {future.result()}")
                except Exception as exc:
                    failures.append(str(exc))
                    log(f"FAILED {i}/48 {exc}")
        if failures:
            raise RuntimeError(f"{len(failures)} evaluations failed; rerun safely after fixing: " + "; ".join(failures))
        aggregate()


if __name__ == "__main__":
    main()
