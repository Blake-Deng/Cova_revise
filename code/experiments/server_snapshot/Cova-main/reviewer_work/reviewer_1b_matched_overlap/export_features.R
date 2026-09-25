#!/usr/bin/env Rscript
args <- commandArgs(trailingOnly=TRUE)
script_arg <- grep("^--file=", commandArgs(), value=TRUE)
script_file <- normalizePath(sub("^--file=", "", script_arg[[1]]), mustWork=TRUE)
task_dir <- dirname(script_file)
source_file <- if (length(args) >= 1L) args[[1]] else file.path(task_dir, "..",
  "reviewer_1a_state_of_art", "results", "pancreas_prepared_seurat.rds")
output_file <- if (length(args) >= 2L) args[[2]] else file.path(task_dir, "data", "genes.txt")
if (length(args) > 2L) stop("Usage: Rscript export_features.R [SOURCE_RDS [GENES_TXT]]")
source_file <- normalizePath(source_file, mustWork=TRUE)
.libPaths(c("/home/dt2024/dt2024020307/R/x86_64-pc-linux-gnu-library/4.2",
            "/home/toolkit/local/lib64/R/library", .libPaths()))
suppressPackageStartupMessages(library(Seurat))
obj <- readRDS(source_file)
stopifnot(inherits(obj, "Seurat"))
genes <- VariableFeatures(obj)
stopifnot(length(genes) == 2000L, !anyDuplicated(genes), all(nzchar(genes)),
          all(genes %in% rownames(obj)))
dir.create(dirname(output_file), recursive=TRUE, showWarnings=FALSE)
if (file.exists(output_file)) {
  stopifnot(identical(readLines(output_file, warn=FALSE), genes))
} else {
  temporary <- tempfile(".genes-", tmpdir=dirname(output_file))
  writeLines(genes, temporary)
  if (!file.rename(temporary, output_file)) stop("Could not publish ", output_file)
}
metadata <- list(source=source_file, source_sha256=digest::digest(file=source_file, algo="sha256"),
  genes_sha256=digest::digest(file=output_file, algo="sha256"),
  features=length(genes), assay=DefaultAssay(obj),
  selection="Exact stored VariableFeatures from original prepared object; no reselection",
  Seurat=as.character(packageVersion("Seurat")))
jsonlite::write_json(metadata, paste0(output_file, ".provenance.json"),
                     auto_unbox=TRUE, pretty=TRUE)
cat("EXPORTED", length(genes), "exact original features:", output_file, "\n")
