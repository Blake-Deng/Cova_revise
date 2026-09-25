#!/usr/bin/env Rscript
args <- commandArgs(trailingOnly=TRUE)
usage <- paste("Usage: Rscript run_r_method.R --input INPUT_DIR --output OUTPUT_DIR",
               "--method {cca,rpca,harmony,mnn,cova,pca} [--dims 50 --seed 123 --weight 0.1]")
if (length(args) == 2L && !startsWith(args[[1]], "--")) {
  options_cli <- list(input=file.path(args[[1]], "input"),
                      output=file.path(args[[1]], "methods", tolower(args[[2]])),
                      method=args[[2]], dims="50", seed="123", weight="0.1")
} else {
  if (length(args) %% 2L || length(args) < 6L) stop(usage)
  keys <- sub("^--", "", args[seq.int(1L, length(args), by=2L)])
  if (anyDuplicated(keys) || !all(keys %in% c("input", "output", "method", "dims", "seed", "weight"))) {
    stop(usage)
  }
  options_cli <- as.list(args[seq.int(2L, length(args), by=2L)])
  names(options_cli) <- keys
  if (!all(c("input", "output", "method") %in% keys)) stop(usage)
  if (is.null(options_cli$dims)) options_cli$dims <- "50"
  if (is.null(options_cli$seed)) options_cli$seed <- "123"
  if (is.null(options_cli$weight)) options_cli$weight <- "0.1"
}
input <- normalizePath(options_cli$input, mustWork=TRUE)
scenario <- basename(dirname(input))
method <- match.arg(tolower(options_cli$method), c("cca", "rpca", "harmony", "mnn", "cova", "pca"))
script_arg <- grep("^--file=", commandArgs(), value=TRUE)
script_file <- normalizePath(sub("^--file=", "", script_arg[[1]]), mustWork=TRUE)
cova_file <- normalizePath(file.path(dirname(script_file), "..", "..", "cova.R"), mustWork=TRUE)
out <- options_cli$output
dir.create(out, recursive=TRUE, showWarnings=FALSE)
out <- normalizePath(out, mustWork=TRUE)
.libPaths(c("/home/dt2024/dt2024020307/R/x86_64-pc-linux-gnu-library/4.2",
            "/home/toolkit/local/lib64/R/library", .libPaths()))
options(Seurat.object.assay.version="v5", future.globals.maxSize=150e9)
seed <- as.integer(options_cli$seed)
dimensions <- as.integer(options_cli$dims)
weight <- as.numeric(options_cli$weight)
stopifnot(length(seed) == 1L, !is.na(seed), seed >= 0L,
          identical(dimensions, 50L), is.finite(weight), weight >= 0, weight <= 1)
configuration <- list(seed=seed, dimensions=dimensions, cova_weight=weight)
started_at <- Sys.time()

atomic_json <- function(value, filename) {
  path <- file.path(out, filename)
  tmp <- tempfile(pattern=paste0(".", filename, "."), tmpdir=out)
  jsonlite::write_json(value, tmp, auto_unbox=TRUE, pretty=TRUE, null="null", digits=NA)
  if (!file.rename(tmp, path)) stop("Could not atomically publish ", path)
}
sha256 <- function(path) digest::digest(file=path, algo="sha256")
validate_embedding <- function(embedding, cells) {
  stopifnot(is.matrix(embedding), is.numeric(embedding),
            nrow(embedding) == length(cells), ncol(embedding) == dimensions,
            !anyDuplicated(rownames(embedding)), setequal(rownames(embedding), cells),
            all(is.finite(embedding)))
  embedding <- embedding[cells,,drop=FALSE]
  stopifnot(identical(rownames(embedding), cells))
  colnames(embedding) <- paste0("PC", seq_len(dimensions))
  embedding
}

main <- function() {
  suppressPackageStartupMessages({library(Seurat); library(SeuratWrappers)})
  stopifnot(requireNamespace("digest", quietly=TRUE), requireNamespace("jsonlite", quietly=TRUE))
  future::plan("sequential")
  input_names <- c("counts.mtx", "genes.txt", "cells.txt", "metadata.csv")
  input_paths <- setNames(file.path(input, input_names), input_names)
  stopifnot(all(file.exists(input_paths)))
  input_hashes <- lapply(input_paths, sha256)
  source_hashes <- list(worker=sha256(script_file))
  if (method == "cova") source_hashes$cova <- sha256(cova_file)
  cells <- readLines(input_paths[["cells.txt"]], warn=FALSE)
  genes <- readLines(input_paths[["genes.txt"]], warn=FALSE)
  metadata <- read.csv(input_paths[["metadata.csv"]], stringsAsFactors=FALSE, check.names=FALSE)
  stopifnot(length(genes) == 2000L, !anyDuplicated(genes), !anyDuplicated(cells),
            all(nzchar(genes)), all(nzchar(cells)),
            all(c("cell", "tech", "celltype") %in% colnames(metadata)),
            identical(metadata$cell, cells), !anyNA(metadata$tech), all(nzchar(metadata$tech)))

  complete_file <- file.path(out, "complete.json")
  if (file.exists(complete_file)) {
    previous <- jsonlite::read_json(complete_file, simplifyVector=FALSE)
    stopifnot(identical(previous$input_sha256, input_hashes),
              identical(previous$source_sha256, source_hashes),
              identical(previous$method, method),
              isTRUE(all.equal(previous$configuration, configuration, check.attributes=FALSE)))
    saved_file <- file.path(out, "embedding.csv")
    stopifnot(file.exists(saved_file), identical(previous$embedding_sha256, sha256(saved_file)))
    saved <- read.csv(saved_file, row.names=1, check.names=FALSE)
    validate_embedding(as.matrix(saved), cells)
    message("COMPLETE already verified: ", method)
    return(invisible(NULL))
  }

  lock <- file.path(out, ".run.lock")
  if (dir.exists(lock)) {
    pid_file <- file.path(lock, "pid")
    old_pid <- if (file.exists(pid_file)) readLines(pid_file, warn=FALSE) else character()
    if (length(old_pid) == 1L && grepl("^[0-9]+$", old_pid) &&
        !dir.exists(file.path("/proc", old_pid))) {
      unlink(lock, recursive=TRUE)
    }
  }
  if (!dir.create(lock, showWarnings=FALSE)) stop("Method is locked by another worker: ", lock)
  writeLines(as.character(Sys.getpid()), file.path(lock, "pid"))
  on.exit(unlink(lock, recursive=TRUE), add=TRUE)
  stage <- tempfile(pattern=".staging-", tmpdir=out)
  dir.create(stage)
  on.exit(unlink(stage, recursive=TRUE), add=TRUE)

  counts <- Matrix::t(Matrix::readMM(input_paths[["counts.mtx"]]))
  counts <- methods::as(counts, "CsparseMatrix")
  stopifnot(identical(dim(counts), c(length(genes), length(cells))),
            all(is.finite(counts@x)), all(counts@x >= 0),
            all(Matrix::colSums(counts) > 0))
  rownames(counts) <- genes
  colnames(counts) <- cells
  batch_levels <- unique(metadata$tech)
  tech <- factor(metadata$tech, levels=batch_levels)
  batch_sizes <- table(tech)
  stopifnot(length(batch_levels) >= 2L, min(batch_sizes) > dimensions)
  # Only batch identity enters a model object; evaluation labels stay outside.
  fit_metadata <- data.frame(tech=tech, row.names=cells)
  params <- list(seed=seed, input_genes=length(genes), supplied_features="all genes.txt entries",
    feature_selection="none", celltype_used_for_fitting=FALSE, batch_key="tech",
    normalization="LogNormalize", normalization_scale_factor=10000,
    scale_center=TRUE, scale_scale=TRUE, scale_max=10,
    pca_dimensions=dimensions, output_dimensions=dimensions,
    input_fractional_nonzero_entries=sum(abs(counts@x-round(counts@x)) > 1e-8),
    input_values_rounded=FALSE,
    batch_order=batch_levels, batch_sizes=as.list(batch_sizes),
    preprocessing_note=paste("Library-size normalization uses the supplied 2000-gene matrix.",
      "Method-specific scaling and correction follow the installed method APIs."))
  effective_pca_features <- list()
  preprocessing_start <- proc.time()
  set.seed(seed)
  if (method == "cova") {
    if (!nzchar(Sys.getenv("RETICULATE_PYTHON"))) {
      Sys.setenv(RETICULATE_PYTHON="/home/toolkit/alt/bin/python3.11")
    }
    source(cova_file)
    input_list <- vector("list", length(batch_levels))
    fit_cells <- character()
    for (i in seq_along(batch_levels)) {
      selected_cells <- cells[tech == batch_levels[[i]]]
      local <- CreateSeuratObject(counts=counts[,selected_cells,drop=FALSE],
                                  min.cells=0, min.features=0)
      stopifnot(identical(rownames(local), genes), identical(colnames(local), selected_cells))
      local <- NormalizeData(local, normalization.method="LogNormalize", scale.factor=10000, verbose=FALSE)
      VariableFeatures(local) <- genes
      local <- ScaleData(local, features=genes, do.center=TRUE, do.scale=TRUE, scale.max=10, verbose=FALSE)
      local <- RunPCA(local, features=genes, npcs=dimensions, seed.use=seed, verbose=FALSE)
      stopifnot(ncol(Embeddings(local, "pca")) == dimensions)
      loadings <- Loadings(local, "pca")
      scaled <- GetAssayData(local, layer="scale.data")
      stopifnot(setequal(rownames(scaled), genes), identical(colnames(scaled), selected_cells))
      input_list[[i]] <- list(scale.data=scaled[genes,,drop=FALSE], loadings=loadings)
      effective_pca_features[[batch_levels[[i]]]] <- rownames(loadings)
      fit_cells <- c(fit_cells, selected_cells)
    }
    preprocessing_seconds <- unname((proc.time()-preprocessing_start)[["elapsed"]])
    params$cova_weight <- weight
    params$pre_L2 <- TRUE
    params$post_L2 <- TRUE
    params$local_pca_dimensions <- dimensions
    params$scaling_scope <- "within each tech batch before its local PCA"
    params$reticulate_python <- Sys.getenv("RETICULATE_PYTHON")
    set.seed(seed)
    integration_start <- proc.time()
    fit <- .pca_fit(input_list, weight=weight, pc_num=dimensions)
    embedding <- as.matrix(fit$pca)
    stopifnot(nrow(embedding) == length(fit_cells), !anyDuplicated(fit_cells),
              setequal(fit_cells, cells))
    # NumPy multiplication drops dimnames; Cova stacks input batches in list order.
    rownames(embedding) <- fit_cells
    fit$pca <- embedding
    params$cova_output_cell_order <- "input_list batch order; restored before metadata-order export"
    saveRDS(fit, file.path(stage, "cova_fit.rds"))
  } else {
    obj <- CreateSeuratObject(counts=counts, min.cells=0, min.features=0, meta.data=fit_metadata)
    stopifnot(identical(rownames(obj), genes), identical(colnames(obj), cells),
              !"celltype" %in% colnames(obj[[]]))
    obj[["RNA"]] <- split(obj[["RNA"]], f=tech)
    obj <- NormalizeData(obj, normalization.method="LogNormalize", scale.factor=10000, verbose=FALSE)
    VariableFeatures(obj) <- genes
    obj <- ScaleData(obj, features=genes, do.center=TRUE, do.scale=TRUE, scale.max=10, verbose=FALSE)
    obj <- RunPCA(obj, features=genes, npcs=dimensions, seed.use=seed, verbose=FALSE)
    stopifnot(ncol(Embeddings(obj, "pca")) == dimensions,
              setequal(Features(obj, assay="RNA", layer="scale.data"), genes))
    effective_pca_features$global <- rownames(Loadings(obj, "pca"))
    preprocessing_seconds <- unname((proc.time()-preprocessing_start)[["elapsed"]])
    params$scaling_scope <- "pooled scale.data; RPCA additionally scales within batch internally"
    reduction <- paste0("integrated.", method)
    set.seed(seed)
    integration_start <- proc.time()
    if (method == "pca") {
      embedding <- Embeddings(obj, "pca")
      params$integration <- "none (unintegrated PCA control)"
    } else if (method %in% c("cca", "rpca")) {
      params$dims <- seq_len(dimensions)
      params$dims_to_integrate <- seq_len(dimensions)
      params$k_weight <- min(100L, min(as.integer(batch_sizes))-1L)
      params$k_filter <- "NA"
      params$k_anchor <- 5L
      if (method == "rpca") params$internal_batch_pca_seed <- 42L
      integration_method <- if (method == "cca") CCAIntegration else RPCAIntegration
      obj <- IntegrateLayers(object=obj, method=integration_method, orig.reduction="pca",
        new.reduction=reduction, features=genes, normalization.method="LogNormalize",
        dims=seq_len(dimensions), dims.to.integrate=seq_len(dimensions),
        k.weight=params$k_weight, k.filter=NA, k.anchor=5L, verbose=TRUE)
      embedding <- Embeddings(obj, reduction)
    } else if (method == "harmony") {
      params$harmony_npcs <- dimensions
      params$harmony_do_pca <- FALSE
      obj <- IntegrateLayers(object=obj, method=HarmonyIntegration, orig.reduction="pca",
        new.reduction=reduction, features=genes, npcs=dimensions, verbose=TRUE)
      embedding <- Embeddings(obj, reduction)
    } else if (method == "mnn") {
      params$fastmnn_d <- dimensions
      params$fastmnn_cos_norm <- TRUE
      params$fastmnn_k <- 20L
      obj <- IntegrateLayers(object=obj, method=FastMNNIntegration, orig.reduction="pca",
        new.reduction=reduction, features=genes, d=dimensions, k=20L,
        cos.norm=TRUE, BPPARAM=BiocParallel::SerialParam(), verbose=TRUE)
      embedding <- Embeddings(obj, reduction)
    }
  }
  integration_seconds <- unname((proc.time()-integration_start)[["elapsed"]])
  embedding <- validate_embedding(as.matrix(embedding), cells)
  embedding_file <- file.path(stage, "embedding.csv")
  write.csv(data.frame(cell=cells, embedding, check.names=FALSE), embedding_file,
            row.names=FALSE, quote=TRUE)
  readback <- read.csv(embedding_file, row.names=1, check.names=FALSE)
  validate_embedding(as.matrix(readback), cells)
  saveRDS(embedding, file.path(stage, "embedding.rds"))
  writeLines(capture.output(sessionInfo()), file.path(stage, "sessionInfo.txt"))
  jsonlite::write_json(effective_pca_features, file.path(stage, "pca_feature_ids.json"),
                       auto_unbox=TRUE, pretty=TRUE)
  output_names <- list.files(stage)
  for (name in output_names) {
    if (!file.rename(file.path(stage, name), file.path(out, name))) stop("Failed to publish ", name)
  }
  # Input hashes are checked again so no completion marker can bless changing inputs.
  stopifnot(identical(input_hashes, lapply(input_paths, sha256)))
  packages <- c("Seurat", "SeuratObject", "SeuratWrappers", "harmony", "batchelor",
                "Matrix", "irlba", "reticulate", "jsonlite", "digest")
  versions <- setNames(lapply(packages, function(p) {
    if (requireNamespace(p, quietly=TRUE)) as.character(packageVersion(p)) else NA_character_
  }), packages)
  finished_at <- Sys.time()
  manifest <- list(status="complete", method=method, scenario=scenario, input_directory=input,
    configuration=configuration,
    started_at=format(started_at, "%Y-%m-%dT%H:%M:%S%z"),
    finished_at=format(finished_at, "%Y-%m-%dT%H:%M:%S%z"),
    elapsed_seconds=as.numeric(difftime(finished_at, started_at, units="secs")),
    preprocessing_seconds=preprocessing_seconds, integration_seconds=integration_seconds,
    cells=length(cells), genes=length(genes), dimensions=dimensions,
    input_sha256=input_hashes, source_sha256=source_hashes,
    embedding_sha256=sha256(file.path(out, "embedding.csv")),
    parameters=params, versions=versions, validation=list(finite=TRUE, exact_dimensions=TRUE,
      exact_input_cell_order=TRUE, csv_readback=TRUE, no_celltype_labels_for_fitting=TRUE),
    notes=paste("PCA may omit zero-variance genes internally; supplied features never change.",
      "The actual PCA loading features are recorded in pca_feature_ids.json.",
      "Integration APIs can apply their standard method-specific transforms."))
  atomic_json(manifest, "method_manifest.json")
  atomic_json(manifest, "complete.json")
  if (file.exists(file.path(out, "error.json"))) unlink(file.path(out, "error.json"))
  cat("COMPLETE", method, length(cells), dimensions, format(finished_at), "\n")
}

tryCatch(main(), error=function(error) {
  if (requireNamespace("jsonlite", quietly=TRUE)) {
    atomic_json(list(status="failed", method=method, scenario=scenario,
      failed_at=format(Sys.time(), "%Y-%m-%dT%H:%M:%S%z"),
      error=conditionMessage(error)), "error.json")
  }
  message("FAILED ", method, ": ", conditionMessage(error))
  quit(save="no", status=1L)
})
