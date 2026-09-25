from pathlib import Path
import csv,json,shutil,re,sys,hashlib
ROOT=Path('/home/dt2024/dt2024020307/Feng_bioinformatics')
REPO=ROOT/'draft/Cova_GitHub_20260921'
FULL=ROOT/'draft/submission_package_20260920_minimal'
WORK=ROOT/'Cova-main/reviewer_work/compact_submission_20260921'
sys.path.insert(0,str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'))
from openpyxl import Workbook
for folder in ['tables/complete','tables/numeric','source','code/author_original','code/plotting','code/assembly','validation','outputs']:(REPO/folder).mkdir(parents=True,exist_ok=True)
sections=json.loads((ROOT/'Cova-main/reviewer_work/suppl_response_20260920/validation/supplementary_source_sections.json').read_text())
(REPO/'source/table_sections.json').write_text(json.dumps(sections,indent=2)+'\n')
catalog=[];wb=Workbook();wb.remove(wb.active)
for section in sections:
    sid=section['id'];rid='D'+sid[1:].zfill(2);md=[f'# Repository Table {rid}: {section["title"]}',''];block=0;paths=[]
    for kind,data in section['blocks']:
        if kind=='text':md.extend([data,'']);continue
        block+=1;path=REPO/'tables/complete'/f'{rid}_part{block}.csv'
        with path.open('w',newline='') as f:csv.writer(f).writerows([data['headers']]+data['rows'])
        paths.append(str(path.relative_to(REPO)))
        sheet=wb.create_sheet(f'{rid}_{block}');sheet.append(data['headers'])
        for row in data['rows']:sheet.append(row)
        sheet.freeze_panes='A2';sheet.auto_filter.ref=sheet.dimensions
        esc=lambda x:str(x).replace('|','\\|').replace('\n','<br>')
        md += ['| '+' | '.join(map(esc,data['headers']))+' |','| '+' | '.join(['---']*len(data['headers']))+' |']
        md += ['| '+' | '.join(map(esc,row))+' |' for row in data['rows']]+['']
    (REPO/'tables/complete'/f'{rid}.md').write_text('\n'.join(md)+'\n')
    catalog.append({'id':rid,'original_table':sid,'title':section['title'],'csv_files':paths,'readable_table':f'tables/complete/{rid}.md'})
wb.save(REPO/'tables/Complete_Evidence_Tables.xlsx')
for path in (FULL/'tables').glob('*.csv'):shutil.copy2(path,REPO/'tables/numeric'/path.name)
(REPO/'tables/catalog.json').write_text(json.dumps(catalog,indent=2)+'\n')
shutil.copy2(ROOT/'draft/Cova_Suppl_Response_20260920_indexed/suppl/Cova_Supplementary_Figures_and_Tables.pptx',REPO/'source/indexed_panels.pptx')
shutil.copy2(FULL/'figures/All_current_figures_editable.pptx',REPO/'source/all_current_panels.pptx')
shutil.copy2(FULL/'figures/Population_diagnostics_editable.pptx',REPO/'source/population_panels.pptx')
shutil.copy2(ROOT/'20260426_Figures_revision.pptx',REPO/'source/author_uploaded_layout.pptx')
shutil.copy2(FULL/'validation/supplementary_figures.json',REPO/'source/original_figure_captions.json')
for p in (ROOT/'Cova-main/reviewer_work/Cova_revision_review_pack_20260907/code/author_original').glob('*'):
    if p.is_file():shutil.copy2(p,REPO/'code/author_original'/p.name)
template=(ROOT/'Cova-main/reviewer_work/Cova_revision_review_pack_20260907/code/author_templates.R').read_text()
template=template.replace('file.path(PACK, "code", "author_original")','file.path(REPO, "code", "author_original")')
(REPO/'code/plotting/author_templates.R').write_text(template)
# Current metric code is made portable; historical Graph-iLISI renderers are not
# used as the source of the final curves.
updater=(FULL/'code/plotting/update_presentation.py').read_text()
updater=updater.replace('ROOT=Path(__file__).resolve().parents[4]','ROOT=Path(__file__).resolve().parents[2]')
updater=updater.replace("OUT=ROOT/'draft/response_letter_20260920_original_metrics'","OUT=ROOT/'outputs'\n(OUT/'presentation').mkdir(parents=True,exist_ok=True)\n(OUT/'validation').mkdir(exist_ok=True)")
updater=updater.replace("sys.path.insert(0,str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'))",'')
updater=updater.replace("SRC=ROOT/'20260426_Figures_revision.pptx'","SRC=ROOT/'source/author_uploaded_layout.pptx'")
updater=updater.replace("with (OUT/'tables'/name).open()","with (ROOT/'tables/numeric'/name).open()")
(REPO/'code/plotting/update_metric_panels.py').write_text(updater)
for name in ['evaluate_original_metrics.R','original_evaluateMethod.R']:
    shutil.copy2(FULL/'code'/name,REPO/'code'/name)
shutil.copytree(FULL/'code/environments',REPO/'code/environments',dirs_exist_ok=True)
shutil.copytree(FULL/'code/minimal_example',REPO/'code/minimal_example',dirs_exist_ok=True)

# Base-R replotter: uses the original author's plotting expressions with the
# final, original-definition metric values, not historical scIB aggregate values.
curves=(ROOT/'Cova-main/reviewer_work/build_weight_sweep_11/render_author_curves.R').read_text()
start=curves.index('ROOT <-');stop=curves.index('stopifnot(nrow(data)')
curves=curves[:start]+'''REPO <- normalizePath(if (length(args)) args[[1]] else '.', mustWork=TRUE)
OUT <- file.path(REPO, 'outputs', 'author_R_plots')
dir.create(OUT, recursive=TRUE, showWarnings=FALSE)
source(file.path(REPO, 'code', 'plotting', 'author_templates.R'))
data <- read.csv(file.path(REPO, 'tables', 'numeric', 'l2_all_88_embeddings.csv'), stringsAsFactors=FALSE)
baselines <- read.csv(file.path(REPO, 'tables', 'numeric', 'pbmc_7_methods.csv'), stringsAsFactors=FALSE)
baselines$dataset <- 'PBMC'
'''+curves[stop:]
curves=curves.replace("iLISI='Graph iLISI', cLISI='Graph cLISI', ASW_batch='Batch ASW'","iLISI='LISI (batch)', cLISI='LISI (cell type)', ASW_batch='ASW (batch)'")
curves=curves.replace("ASW_celltype='Cell-type ASW'","ASW_celltype='ASW (cell type)'")
(REPO/'code/plotting/replot_author_curves.R').write_text(curves)

figuremap=[
 {'old_supp':'S1','new_supp':None,'main':'Figure 2','response':'R1','source_slide':2,'label':'PBMC comparison'},
 {'old_supp':'S2','new_supp':'S1','main':None,'response':'R2','source_slide':3,'label':'Pancreas overview; moved from main Figure 3'},
 {'old_supp':'S3','new_supp':'S2A','main':None,'response':'R3','source_slide':4,'label':'L2 ablation: PBMC'},
 {'old_supp':'S4','new_supp':'S2B','main':None,'response':'R4','source_slide':5,'label':'L2 ablation: pancreas'},
 {'old_supp':'S5','new_supp':'S3','main':None,'response':'R5','source_slide':6,'label':'Weight sensitivity'},
 {'old_supp':'S6','new_supp':'S4A','main':None,'response':None,'source_slide':7,'label':'Complete pancreas UMAP'},
 {'old_supp':'S7','new_supp':'S4B','main':None,'response':None,'source_slide':8,'label':'Controlled pancreas UMAP'},
 {'old_supp':'S8','new_supp':'S5A','main':None,'response':None,'source_slide':9,'label':'Complete per-type F1'},
 {'old_supp':'S10','new_supp':'S5B','main':None,'response':None,'source_slide':11,'label':'Controlled per-type F1'},
 {'old_supp':'S9','new_supp':'S6A','main':None,'response':None,'source_slide':10,'label':'Complete per-type ASW'},
 {'old_supp':'S11','new_supp':'S6B','main':None,'response':None,'source_slide':12,'label':'Controlled per-type ASW'},
 {'old_supp':'S12','new_supp':'S7','main':None,'response':None,'source_slide':13,'label':'Rare-population F1'},
 {'old_supp':'S13','new_supp':'S8','main':None,'response':None,'source_slide':14,'label':'Population coverage'},
 {'old_supp':'S14','new_supp':'S9','main':None,'response':None,'source_slide':15,'label':'Exclusive-population diagnostics'},
]
(REPO/'source/figure_correspondence.json').write_text(json.dumps(figuremap,indent=2)+'\n')
with (REPO/'figure_correspondence.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(figuremap[0]));w.writeheader();w.writerows(figuremap)
tablemap={'S1':['D03','D19'],'S2':['D01','D04','D05','D06'],'S3':['D07','D08','D09'],'S4':['D10','D11','D12']}
(REPO/'source/retained_tables.json').write_text(json.dumps(tablemap,indent=2)+'\n')
(REPO/'requirements.txt').write_text('python-pptx==1.0.2\npython-docx==1.1.2\nPillow>=10\nPyMuPDF>=1.24\nopenpyxl>=3.1\n')
(REPO/'README.md').write_text('''# Cova revision evidence and figure code

This archive accompanies the 2026-09-21 manuscript, response and compact Supplementary.
It is prepared for a GitHub upload; this local archive does not imply a public repository release or archival DOI.

## Finding a result

- `tables/catalog.json` and `tables/Complete_Evidence_Tables.xlsx` contain all 22 original evidence tables, identified as Repository Tables D01–D22.
- `tables/complete/Dxx.md` is a readable version with notes; adjacent CSV files contain each table part. These preserve the displayed values exactly.
- `tables/numeric/` contains the original full-precision analysis outputs, including all 88 L2 embeddings, 110 contrasts and 224 population-by-method entries.
- The compact Supplementary retains four core tables: S1 (population design), S2 (method comparison), S3 (rare/exclusive populations), and S4 (L2/Weight summaries). `source/retained_tables.json` records every source table.
- Protocol details: D02/D17; input audit: D18; prevalence: D20; L2 interactions: D21; metric definitions: D22; minimal-workflow checks: D13.

## Figure reuse and numbering

`figure_correspondence.csv` records main/Supplementary/response identities. Main Figure 2 is reproduced only in response Figure R1, not in the Supplementary. The former main Figure 3 is now Supplementary Figure S1 and response Figure R2. R3/R4 share Supplementary S2A/S2B; R5 shares S3. The remaining original main figures are renumbered sequentially; their scientific artwork is unchanged.

The Supplementary contains nine numbered figure groups, with paired full/controlled or PBMC/pancreas parts on separate pages for readability, and four numbered tables: 13 items in total. Figure part letters outside an artwork identify these grouped pages; lettering inside each artwork is retained.

## Rebuilding the figures

Install Python dependencies from `requirements.txt`; PDF export also requires LibreOffice. R plot export uses base R and Poppler (`pdftoppm`).

```bash
python code/plotting/update_metric_panels.py
Rscript code/plotting/replot_author_curves.R .
python code/assembly/rebuild_figure_decks.py
python code/assembly/render_decks.py
```

The metric updater recalculates the 678 native PowerPoint values/positions from the delivered CSVs and the author's uploaded layout. The R replotter extracts actual `plot`, `abline` and palette expressions from `code/author_original`; it uses the restored original LISI/ASW values and all 11 weights. Native PowerPoint assembly preserves manual layout and the original saved UMAP point layers. UMAP coordinates are not recomputed by deck assembly; it reproduces the stored figures. Standalone R panels and the manually composed PowerPoint pages have different arrangements by design.

`source/` includes the editable masters needed by assembly. Figure duplication is intentional only between response and main/Supplementary, as listed in the correspondence file. Exact scientific values are not altered during regrouping.

## Metric and experiment scope

The four principal metrics retain the original manuscript definitions: mean LISI with perplexity 30 and nn_eps 0; ASW = (mean silhouette + 1)/2 with Euclidean distances and global labels. Population-specific scIB metrics retain their separate definitions. Evaluator source and recorded environments are included. The current archive focuses on result tables and figure reproduction; it does not contain all raw expression matrices or refit every integration method. Historical runtime results remain historical measurements.
''')
print('Prepared repository: 22 complete tables, full-precision CSVs, author sources and portable metric/R plot scripts.')
