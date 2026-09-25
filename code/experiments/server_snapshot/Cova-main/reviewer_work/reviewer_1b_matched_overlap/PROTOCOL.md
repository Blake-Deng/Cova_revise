# Reviewer 1(b): Matched Pancreas and Controlled Population Overlap

This prospective extension is separate from the September 7 results. The original
Word/PPT deliveries and numerical results remain the historical comparison.

## Fixed Conditions

- Source: human_pancreas_norm_complexBatch.h5ad, 16,382 cells, 19,093 genes.
- Features: the exact 2,000 VariableFeatures from the original prepared Seurat
  object, exported once before the new method results are inspected. Both
  scenarios and all methods use this same gene list, not independently selected
  lists of the same length. This fixes features across scenarios; it is not a
  held-out prediction benchmark.
- Output: 50 dimensions for Cova, CCA, RPCA, Harmony, fastMNN, scVI, Scanorama.
  An unintegrated PCA control is also reported.
- Outer seed: 123. The installed RPCA wrapper uses seed 42 for its internal
  batch PCA; this is recorded in each RPCA manifest. Cova weight: 0.1, fixed
  from the previous pancreas protocol.
- scVI: the supplied counts layer, negative binomial likelihood, 50 latent dimensions, 200
  epochs, full training set, no early stopping. Smoke: two epochs only.
- Other pipelines: log-normalized counts using library size 10,000, with
  scaling and transformations appropriate to the method. Restricting input
  genes and output dimensions does not make internal preprocessing identical.
- Cell-type labels are used only to construct the controlled scenario, make
  the smoke subset, and evaluate results; fitting uses batch labels only.

Input audit identified fractional values in the supplied counts layer for
celseq/celseq2, fluidigmc1 and smarter. Values are preserved, without rounding or
claiming raw integer-count provenance. The installed scIB scVI wrapper likewise
uses the supplied counts layer. This permits an as-supplied benchmark run, but
the negative-binomial observation model has an input limitation on these
technologies. Gene/dimension matching does not remove that limitation. Inspect
data/count_layer_audit.csv and report this qualification with the scVI result.

## Scenarios Fixed Before Evaluation

1. `full`: all original cells, matched genes and dimensions.
2. `controlled`: retain acinar cells only in celseq, delta cells only in celseq2,
   and gamma cells only in celseq2/inDrop1/inDrop2/inDrop3/inDrop4. Retain all
   other cells. This creates two batch-exclusive populations and one partially
   overlapping population while retaining shared and naturally rare types.

The controlled scenario is an intentionally constructed stress test, not a
claim of naturally batch-exclusive biology. These rules are not selected using
integration scores. Every method is refitted after removal; no previous
embedding is merely subsetted. Report every method and selected population,
including unfavorable outcomes. A single composition/seed cannot establish
general performance for every missing-population pattern.

## Smoke and Evaluation

Smoke uses stratified subsets with at least 100 cells per batch and all small
batch/type strata retained, the same 2,000 genes and 50 dimensions. It verifies
all methods and metrics; smoke results must not enter scientific comparisons.

Full evaluation includes scIB iLISI/cLISI, batch/type ASW, isolated-label F1/ASW,
all-type F1/ASW, population counts, and cross-type nearest-neighbor fractions.
Batch-mixing scores are also reported on types present in every batch so that
exclusive populations are not required to mix into batches where they do not
exist. Per-type scores are essential because the default isolated subset changes
between full and controlled data.

The 30-neighbor cross-type fraction is descriptive and smaller is better for
same-type local purity. For a population with fewer than 31 cells, its minimum
possible cross-type fraction is max(0, (31-n)/30), where n is population size;
compare methods within a type, not raw values across different population sizes.
Low cross-type fractions alone also do not establish successful batch removal.

Saved embeddings, metric checkpoints and scVI epoch checkpoints enable restart.
A completed marker is written only after validating all expected result rows.

## Dataset Definitions

The supplied `tech` labels are the current integration batches. They are not
automatically equivalent to study accessions. Accession mapping is audited
separately; no unverified study assignment is used to create this experiment.
