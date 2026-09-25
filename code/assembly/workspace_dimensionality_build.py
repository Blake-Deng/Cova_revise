from common import *

OUT.mkdir(parents=True,exist_ok=True)
shutil.copytree(BASE,OUT,dirs_exist_ok=True)
shutil.copytree(BASE_REPO,REPO,dirs_exist_ok=True)
(WORK/'validation').mkdir(exist_ok=True)
mapping={'Cova_revised_highlighted.docx':'manuscript','Cova_Response_to_Reviewers.docx':'response','Cova_Supplementary_Figures_and_Tables.docx':'suppl'}
for name,folder in mapping.items():shutil.copy2(SRC/name,OUT/folder/name)
dump(WORK/'validation/input_documents.json',[{'file':str(SRC/n),'sha256':sha(SRC/n)} for n in mapping])

# Merge the audit into D17 before adding formal document references.
record=REPO/'validation/pbmc_dimensionality_audit'
for folder in ['code','results','validation','provenance','tables']:
 shutil.copytree(AUDIT/folder,record/folder,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
audit_readme='''# PBMC evaluation-dimensionality and score-provenance audit

This record accompanies [Repository Table D17](../../tables/complete/D17.md). It compares all 50 versus the first 30 dimensions of the same four baseline reproduction embeddings. Cell IDs, labels, original metric functions and evaluation-package versions were fixed within the audit. The historical comparison is limited to the first manuscript's displayed precision.

- `tables/D17_PBMC_score_provenance.xlsx`: source paths, dimensions, all four metrics, environment versions and Cova replay comparators.
- `results/`: twelve baseline evaluations (four methods × three input conditions), two additional Cova checks and full metric comparisons.
- `validation/`: input identity checks, SHA-256 manifest, actual evaluation function, environment, execution logs and audit checks.
- `provenance/`: original and executed scripts and historical environment records.
- `code/`: audit scripts. Run the R scripts from the original workspace root; large input RDS/CSV files are identified by path and SHA-256 and are not duplicated here.

The packaged Cova replay reference is the 20 September revision checkpoint. Relative to the 5 September Cova reproduction, the maximum absolute difference is approximately 6.83 × 10⁻⁷. The original pre-submission full-precision outputs were unavailable. Current 30-dimensional comparison scores are retained; 50-dimensional scores are included only in this provenance audit.
'''
(record/'README.md').write_text(audit_readme)

summary=list(csv.DictReader((AUDIT/'tables/D17_part2_PBMC_dimension_provenance.csv').open()))
parts={
 2:(['Method','Original displayed LISI (batch)','Recomputed: all 50 dimensions','Recomputed: first 30 dimensions'],
    [[r['method'],f"{float(r['first_version_LISI_batch']):.3f}",float(r['full50_LISI_batch']),float(r['first30_LISI_batch'])] for r in summary]),
}
for n,file in [(3,'D17_part3_PBMC_all_four_metrics.csv'),(4,'D17_part2_PBMC_dimension_provenance.csv'),(5,'D17_part4_evaluation_environment.csv'),(6,'Cova_replay_comparator.csv')]:
 rows=list(csv.reader((AUDIT/'tables'/file).open()));parts[n]=(rows[0],rows[1:])
wb=load_workbook(REPO/'tables/Complete_Evidence_Tables.xlsx')
for n,(headers,rows) in parts.items():
 p=REPO/f'tables/complete/D17_part{n}.csv'
 with p.open('w',newline='') as f:writer=csv.writer(f);writer.writerow(headers);writer.writerows(rows)
 ws=wb.create_sheet('D17_'+str(n));ws.append(headers)
 for row in rows:ws.append(row)
 ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
 for cell in ws[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='35546A');cell.alignment=Alignment(wrap_text=True)
 for col in ws.columns:ws.column_dimensions[col[0].column_letter].width=min(55,max(18,len(str(col[0].value))*.8))
 ws.row_dimensions[1].height=45
 for row in ws.iter_rows(min_row=2):
  for cell in row:
   if isinstance(cell.value,float):cell.number_format='0.000000000000000'
wb.save(REPO/'tables/Complete_Evidence_Tables.xlsx')
catalog=load(REPO/'tables/catalog.json')
entry=next(x for x in catalog if x['id']=='D17')
entry['csv_files'] += [f'tables/complete/D17_part{n}.csv' for n in parts]
entry['audit_directory']='validation/pbmc_dimensionality_audit'
entry['audit_workbook']='validation/pbmc_dimensionality_audit/tables/D17_PBMC_score_provenance.xlsx'
dump(REPO/'tables/catalog.json',catalog)
section='''
## PBMC evaluation-dimensionality and score-provenance audit

| Method | Original displayed LISI (batch) | Recomputed: all 50 dimensions | Recomputed: first 30 dimensions |
| --- | ---: | ---: | ---: |
'''
for r in summary:section+=f"| {r['method']} | {float(r['first_version_LISI_batch']):.3f} | {float(r['full50_LISI_batch']):.6f} | {float(r['first30_LISI_batch']):.6f} |\n"
section+='''
The original displayed values are transcribed from the first manuscript. Recomputed values shown here use the baseline reproduction objects saved on 5 September 2026. The 50-dimensional LISI (batch) values reproduce the first manuscript's three-decimal displays under its truncation convention; the first-30-dimensional values correspond to the revised comparison. Cell order, labels, metric functions and evaluation-package versions were held fixed within the audit. The original pre-submission full-precision outputs were unavailable.

The expanded seven-method comparison uses 30 evaluated dimensions. For CCA, RPCA, Harmony and fastMNN, these are the first 30 coordinates of stored 50-dimensional embeddings, scored without refitting. The original analysis evaluated all 50 coordinates. Full-precision recomputed values are retained in the CSVs; the historical display column preserves the first manuscript's truncated values, and the current comparison retains its existing rounding rule.

The complete [audit record](../../validation/pbmc_dimensionality_audit/README.md) contains [the workbook](../../validation/pbmc_dimensionality_audit/tables/D17_PBMC_score_provenance.xlsx), input paths and hashes, code, environments and execution records. Additional D17 parts provide:

- [Part 2](D17_part2.csv): the LISI (batch) summary above, with full-precision recomputed values.
- [Part 3](D17_part3.csv): all four metrics for each baseline, including saved, full-50, first-30 and exported-30 results.
- [Part 4](D17_part4.csv): source objects, reduction names, cell and label checks, and coordinate-export comparisons.
- [Part 5](D17_part5.csv): evaluation-package versions.
- [Part 6](D17_part6.csv): Cova replay comparison with the 20 September revision checkpoint and the 5 September reproduction. The former agrees at the recorded precision; the maximum absolute difference from the latter is approximately 6.83 × 10⁻⁷. No original pre-submission full-precision comparator was available.

These parts are also supplied as D17_2–D17_6 in [Complete_Evidence_Tables.xlsx](../Complete_Evidence_Tables.xlsx). The current benchmark values in D01 are unchanged.
'''
p=REPO/'tables/complete/D17.md';s=p.read_text()
s=s.replace('PBMC extends existing embeddings at 30 dimensions.','PBMC extends the existing experiment using 30 evaluated dimensions; the four reused baseline embeddings retain 50 stored dimensions.')
s=s.replace('Existing PBMC experiment; original baseline embeddings reused at 30 dimensions','Existing PBMC experiment; the four baseline embeddings saved during the 5 September reproduction are scored using their first 30 of 50 stored dimensions, without refitting')
p.write_text(s+section)
sections=load(REPO/'source/table_sections.json');sec=next(x for x in sections if x['id']=='S17')
sec['blocks'].append(['text','PBMC evaluation-dimensionality and score-provenance audit. Historical displayed values use truncation; recomputed values retain full precision. See validation/pbmc_dimensionality_audit/README.md.'])
for n,(headers,rows) in parts.items():sec['blocks'].append(['table',{'headers':headers,'rows':rows}])
dump(REPO/'source/table_sections.json',sections)
index='# Complete evidence tables\n\nRepository Tables D01–D22 accompany the manuscript and response. D17 includes the PBMC dimensionality audit as additional parts, without creating new D numbers.\n\n| Table | Description |\n| --- | --- |\n'
for e in catalog:index+=f"| [{e['id']}](complete/{e['id']}.md) | {e['title']} |\n"
index+='\nThe [workbook](Complete_Evidence_Tables.xlsx) contains all table parts. [D17 audit records](../validation/pbmc_dimensionality_audit/README.md) provide source paths, code, environment and full-precision comparisons.\n'
(REPO/'tables/README.md').write_text(index)
p=REPO/'README.md';s=p.read_text().replace('It is prepared for a GitHub upload; this local archive does not imply a public repository release or archival DOI.','Revision repository: https://github.com/Blake-Deng/Cova_revise. This archive contains the updated local files for that repository.')
s=s.replace('Only presentation and destinations were changed in this iteration.','The PBMC evaluation-dimensionality audit is appended to D17; the benchmark values and figure artwork are retained.')
s+='\n## PBMC evaluation dimensionality\n\nThe expanded comparison scores all seven methods in 30 dimensions. The four reused baseline embeddings contain 50 dimensions; their first 30 are scored without refitting. [D17](tables/complete/D17.md) documents controlled 50/30-dimensional rescoring and the scope of the Cova replay. The complete [audit directory](validation/pbmc_dimensionality_audit/README.md) supplies code, input provenance, environments and all four metrics. The table index is [tables/README.md](tables/README.md).\n'
p.write_text(s)

# Apply the user's requested wording to their uploaded DOCX files, preserving runs and images.
changes=[]
methods_old='PBMC used 30 evaluated dimensions.'
methods_new='The expanded PBMC comparison used 30 evaluated dimensions for all seven methods. For CCA, RPCA, Harmony and fastMNN, the first 30 coordinates of the stored 50-dimensional embeddings were scored without refitting. The original LISI and ASW definitions and evaluation functions were retained; the dimensionality audit explains the differences from the originally displayed baseline scores (Supplementary Methods; Repository Table D17).'
legend='All integration scores are evaluated in 30 dimensions; CCA, RPCA, Harmony and fastMNN are scored using the first 30 coordinates of their stored 50-dimensional embeddings.'
path=OUT/'manuscript/Cova_revised_highlighted.docx';parts_doc,d,rels=read_docx(path)
for needle,old,new in [(methods_old,methods_old,methods_new),('Cova integrates single-cell data across different sequencing platforms with high efficiency.',' (B) UMAP Visualization:',' '+legend+' (B) UMAP Visualization:')]:
 p=get_para(d,needle);before=xmltext(p);replace_span(p,old,new);changes.append({'file':str(path.relative_to(OUT)),'before':before,'after':xmltext(p)})
save_docx(path,parts_doc,d,rels)
for node in d.xpath('.//w:highlight',namespaces=NS):node.getparent().remove(node)
save_docx(OUT/'manuscript/Cova_revised_clean.docx',parts_doc,d,rels)

path=OUT/'response/Cova_Response_to_Reviewers.docx';parts_doc,d,rels=read_docx(path)
anchor=get_para(d,'(2) Speed and adjustable correction strength.')
p=ET.Element('{'+W+'}p')
if anchor.find('w:pPr',NS) is not None:p.append(deepcopy(anchor.find('w:pPr',NS)))
template=anchor.find('w:r',NS)
add_run(p,'Evaluation dimensionality. ',template,bold=True,color='000000')
add_run(p,'The expanded PBMC comparison uses 30 evaluated dimensions for all seven methods. For CCA, RPCA, Harmony and fastMNN, we scored the first 30 coordinates of the stored 50-dimensional embeddings without refitting. Re-evaluation of the reproduction objects saved on 5 September 2026 recovered the originally displayed baseline scores when all 50 dimensions were used, and the revised Table R1 scores when the first 30 dimensions were used, while keeping the original metric functions, cell order and labels fixed. The comparison with the original manuscript is limited to its displayed precision. The dimensionality audit and score provenance are documented in ',template,bold=False,color='000000')
hyperlink(p,rels,'Repository Table D17','https://github.com/Blake-Deng/Cova_revise/blob/main/tables/complete/D17.md',template)
add_run(p,'.',template,bold=False,color='000000');anchor.addprevious(p)
changes.append({'file':str(path.relative_to(OUT)),'before':None,'after':xmltext(p)})
p=get_para(d,'Figure R1. Seven-method PBMC comparison.');before=xmltext(p)
replace_span(p,' (B) UMAPs colored by batch and cell type.',' '+legend+' (B) UMAPs colored by batch and cell type.')
changes.append({'file':str(path.relative_to(OUT)),'before':before,'after':xmltext(p)})
save_docx(path,parts_doc,d,rels)

path=OUT/'suppl/Cova_Supplementary_Figures_and_Tables.docx';parts_doc,d,rels=read_docx(path)
p=get_para(d,'The PBMC comparison contains 10,434 cells');before=xmltext(p)
timing=before[before.index('Main Figure 2C retains'):]
new='The PBMC comparison contains 10,434 cells from nine sequencing platforms and uses 30 evaluated dimensions for all seven methods. For CCA, RPCA, Harmony and fastMNN, the expanded comparison scores the first 30 coordinates of the stored 50-dimensional embeddings without refitting. Cova, scVI and Scanorama are evaluated in their 30-dimensional representations.'
replace_span(p,before,new)
extra=deepcopy(p);replace_span(extra,new,'To examine the differences from the original manuscript, we rescored the baseline reproduction objects saved on 5 September 2026 using either all 50 dimensions or their first 30 dimensions. Cell order, labels, metric functions and evaluation-package versions were held fixed within this audit. The 50-dimensional evaluations reproduced the originally displayed baseline scores under the original display convention, whereas the 30-dimensional evaluations reproduced the revised scores. All four metrics were checked for each of the four methods. The original pre-submission full-precision outputs were unavailable; therefore, agreement with the original manuscript is established at its displayed precision rather than by an exact full-precision comparison. Detailed results and provenance are provided in Repository Table D17.')
p.addnext(extra)
times=deepcopy(p);replace_span(times,new,timing);extra.addnext(times)
changes.append({'file':str(path.relative_to(OUT)),'before':before,'after':[xmltext(x) for x in [p,extra,times]]})
p=get_para(d,'the original PBMC Cova replay agrees exactly for all four scores.');before=xmltext(p)
old='The original-metric audit comprises 126 evaluations, including shared-population subsets; the original PBMC Cova replay agrees exactly for all four scores.'
new='The original-metric audit comprises 126 evaluations, including shared-population subsets. The packaged-code replay matched the four PBMC Cova scores recorded for the 20 September 2026 revision at the recorded precision. This check used revision outputs as its reference, not the original pre-submission outputs, and does not establish replay agreement for the four baseline methods. Relative to the Cova reproduction saved on 5 September 2026, the maximum absolute difference across the four metrics was approximately 6.83 × 10⁻⁷. The original pre-submission full-precision outputs were unavailable, so exact agreement with those historical outputs could not be assessed.'
replace_span(p,old,new);changes.append({'file':str(path.relative_to(OUT)),'before':before,'after':xmltext(p)})
save_docx(path,parts_doc,d,rels)
dump(WORK/'validation/document_changes.json',changes)
dump(REPO/'source/pbmc_dimensionality_document_changes.json',changes)
print('Built documents from folder 1 and incorporated the audit into D17.',flush=True)
