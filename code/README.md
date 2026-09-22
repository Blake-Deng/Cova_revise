# Code guide

| Entry point | Purpose | Inputs and requirements |
| --- | --- | --- |
| [minimal_example/](minimal_example/README.md) | Fit a Cova reference and project synthetic query cells | Self-contained example; R packages and Python NumPy |
| [author_original/cova.R](author_original/cova.R) | Original Cova source | Historical source retained as supplied |
| [minimal_example/cova.R](minimal_example/cova.R) | Cova source used by the example | Paired with minimal_workflow.R |
| [evaluate_original_metrics.R](evaluate_original_metrics.R) | Evaluate original LISI and ASW | User-supplied embeddings, labels, job JSON; additional R packages |
| [original_evaluateMethod.R](original_evaluateMethod.R) | Original metric implementation | Dependencies in source and recorded environments |
| [plotting/](plotting/) | Replot curves, populations, saved UMAPs, runtime values | Repository CSVs, metadata and masters; Python or base R |
| [assembly/rebuild_figure_decks.py](assembly/rebuild_figure_decks.py) | Assemble main, response, supplementary and table decks | Saved artwork and numeric records |
| [assembly/render_decks.py](assembly/render_decks.py) | Export figure decks to PDF | Python dependencies, LibreOffice, Poppler |
| [environments/](environments/) | Recorded original environments | Historical versions, not one cross-platform environment lock |

Run portable commands from the repository root as described in [Reproduction instructions](../docs/REPRODUCIBILITY.md).

The original analysis scripts in `author_original/` refer to historical server paths and external inputs that are not all included here. The R replotters parse selected plotting expressions from these files without executing the full analysis scripts.

Local scripts used to assemble manuscript and response Word documents are omitted. They are not dependencies of the figure-reproduction commands.
