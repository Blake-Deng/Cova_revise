# Validation records

publication_checks.json records checks performed when preparing this repository. SHA256SUMS at the root records delivered file contents.

Other JSON files here and under outputs/validation are historical records supplied with the revision archive. They document earlier plotting, layout, or runtime checks and do not mean that the full benchmark was rerun for publication.

In particular, plotting_execution.json contains a 27-page intermediate supplementary deck; the current Supplementary_editable.pptx has 13 pages. reproduction_checks.json also reports the corresponding 14-page Word Supplementary. Historical paths identify the original server workspace; bundled runtime source files are now under source/runtime.

Original and revision PBMC runtimes were measured in separate sessions on the same server. See pbmc_runtime_extension.json and source/runtime; publication does not rerun those timings.

## Dimensionality update

The current accompanying Word Supplementary has 15 pages, while the figure-only deck retains 13 slides. The author-supplied [PBMC audit](pbmc_dimensionality_audit/README.md) documents controlled 50/30-dimensional rescoring and score provenance. Its validation/final_audit.json reports 48 baseline metric values, fixed input identities and evaluation versions, and the scope of the Cova comparator. These evaluations were performed in the author’s recorded environment, not rerun during this upload.

[dimensionality_publication_checks.json](dimensionality_publication_checks.json) records integrity checks for this update. publication_checks.json remains the record of the initial public-package preparation.
