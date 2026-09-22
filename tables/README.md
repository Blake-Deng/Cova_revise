# Complete evidence tables

Repository Tables D01–D22 contain the detailed records cited in the Supplementary Information. Download the [complete workbook](Complete_Evidence_Tables.xlsx), browse a readable table below, or use the individual CSV parts.

Table identifiers beginning with D refer to this repository. The current Supplementary retains only four summary tables, S1–S4; historical S labels in the machine-readable catalog refer to the earlier full table collection.

## Repository table index

| ID | Description | CSV data |
| --- | --- | --- |
| [D01](complete/D01.md) | PBMC comparison using 30 evaluated dimensions. | [D01_part1](complete/D01_part1.csv) |
| [D02](complete/D02.md) | Conditions of the additional comparisons. | [D02_part1](complete/D02_part1.csv) |
| [D03](complete/D03.md) | Controlled population design and complete composition. | [D03_part1](complete/D03_part1.csv), [D03_part2](complete/D03_part2.csv), [population_batch_counts_full](complete/population_batch_counts_full.csv), [population_batch_counts_controlled](complete/population_batch_counts_controlled.csv) |
| [D04](complete/D04.md) | Pancreas aggregate scores. Complete data; isolated subset: seven T cells. | [D04_part1](complete/D04_part1.csv) |
| [D05](complete/D05.md) | Pancreas aggregate scores. Controlled data; isolated subset: acinar and delta. | [D05_part1](complete/D05_part1.csv) |
| [D06](complete/D06.md) | Mixing evaluated only within types present in every batch. | [D06_part1](complete/D06_part1.csv) |
| [D07](complete/D07.md) | F1 for all five rare types: complete data. | [D07_part1](complete/D07_part1.csv) |
| [D08](complete/D08.md) | F1 for all five rare types: controlled data. | [D08_part1](complete/D08_part1.csv) |
| [D09](complete/D09.md) | Exclusive-population preservation after controlled removal. | [D09_part1](complete/D09_part1.csv) |
| [D10](complete/D10.md) | Effects of normalization across the complete 11-weight grid. | [D10_part1](complete/D10_part1.csv) |
| [D11](complete/D11.md) | Both-L2 sensitivity: PBMC. | [D11_part1](complete/D11_part1.csv) |
| [D12](complete/D12.md) | Both-L2 sensitivity: pancreas. | [D12_part1](complete/D12_part1.csv) |
| [D13](complete/D13.md) | Checks from the packaged minimal workflow. | [D13_part1](complete/D13_part1.csv) |
| [D14](complete/D14.md) | All 224 population-specific results. | [D14_part1](complete/D14_part1.csv) |
| [D15](complete/D15.md) | Complete 88-embedding L2 factorial grid. | [D15_part1](complete/D15_part1.csv) |
| [D16](complete/D16.md) | All 110 per-weight factorial contrasts. | [D16_part1](complete/D16_part1.csv) |
| [D17](complete/D17.md) | Benchmark protocols and PBMC dimensionality / score-provenance audit. | [D17_part1](complete/D17_part1.csv), [D17_part2](complete/D17_part2.csv), [D17_part3](complete/D17_part3.csv), [D17_part4](complete/D17_part4.csv), [D17_part5](complete/D17_part5.csv), [D17_part6](complete/D17_part6.csv) |
| [D18](complete/D18.md) | Fractional-count audit of the supplied pancreas layer. | [D18_part1](complete/D18_part1.csv) |
| [D19](complete/D19.md) | Controlled-removal rules. | [D19_part1](complete/D19_part1.csv) |
| [D20](complete/D20.md) | Prevalence, batch membership and isolated-label status. | [D20_part1](complete/D20_part1.csv), [D20_part2](complete/D20_part2.csv) |
| [D21](complete/D21.md) | Interaction summaries across the full 11-weight grid. | [D21_part1](complete/D21_part1.csv) |
| [D22](complete/D22.md) | Metric definitions and preferred directions. | [D22_part1](complete/D22_part1.csv) |

## Full-precision numerical results

CSV parts above preserve displayed evidence-table values. The files below retain the supplied analysis precision.

| File | Data rows | Columns |
| --- | --- | --- |
| [benchmark_protocols.csv](numeric/benchmark_protocols.csv) | 23 | 18 |
| [exclusive_acinar_delta_diagnostics.csv](numeric/exclusive_acinar_delta_diagnostics.csv) | 16 | 17 |
| [l2_all_88_embeddings.csv](numeric/l2_all_88_embeddings.csv) | 88 | 14 |
| [l2_both_steps_11_weight_sensitivity.csv](numeric/l2_both_steps_11_weight_sensitivity.csv) | 22 | 14 |
| [l2_effects_11_weights_recomputed.csv](numeric/l2_effects_11_weights_recomputed.csv) | 10 | 9 |
| [l2_signed_contrasts_110.csv](numeric/l2_signed_contrasts_110.csv) | 110 | 10 |
| [metric_legend.csv](numeric/metric_legend.csv) | 6 | 4 |
| [pancreas_controlled_8_methods.csv](numeric/pancreas_controlled_8_methods.csv) | 8 | 17 |
| [pancreas_count_layer_audit.csv](numeric/pancreas_count_layer_audit.csv) | 9 | 6 |
| [pancreas_full_8_methods.csv](numeric/pancreas_full_8_methods.csv) | 8 | 17 |
| [pancreas_per_celltype_all_224.csv](numeric/pancreas_per_celltype_all_224.csv) | 224 | 17 |
| [pancreas_retention_rules.csv](numeric/pancreas_retention_rules.csv) | 3 | 10 |
| [pbmc_7_methods.csv](numeric/pbmc_7_methods.csv) | 7 | 8 |
| [pbmc_runtime_7methods.csv](numeric/pbmc_runtime_7methods.csv) | 7 | 7 |
| [population_composition.csv](numeric/population_composition.csv) | 14 | 10 |
| [rare_celltype_f1_all_methods_full.csv](numeric/rare_celltype_f1_all_methods_full.csv) | 5 | 11 |

The machine-readable [catalog](catalog.json) records table-to-file mappings. Summary-table source mappings are in [retained_tables.json](../source/retained_tables.json); exact displayed summary-table cells are in [core_tables_10items.json](../source/core_tables_10items.json).

D17 parts 2–6 extend the original protocol inventory without introducing new table identifiers. The [PBMC dimensionality audit](../validation/pbmc_dimensionality_audit/README.md) contains code, input provenance, environments and full-precision comparisons.
