"""Assemble the English handoff report, per-comment notes, workbook and archive."""
from pathlib import Path
import hashlib
import html
import json
import shutil
import sys
import zipfile
import subprocess
from html.parser import HTMLParser
import numpy as np
import pandas as pd
from PIL import Image
from openpyxl.styles import Font, PatternFill, Alignment

WORK = Path(__file__).resolve().parents[1]
PACK = Path(sys.argv[1]) if len(sys.argv)>1 else WORK/'Cova_revision_review_pack_20260907'
TITLES = {
    '01_method_comparison': 'Comment 1: Method comparison and rare populations',
    '02_L2_ablation': 'Comment 2: L2 normalization ablation',
    '03_method_clarity': 'Comment 3: Method clarity and claim boundaries',
    '04_weight_guidance': 'Comment 4: Weight sensitivity and guidance',
    '05_reference_RAG': 'Comment 5: Reference mapping and RAG scope',
}
NOTES = {
    '01_method_comparison': [
        ('Completed work', 'PBMC: 10,434 cells, nine batches, seven methods evaluated in 30 dimensions. scVI (200 epochs) and Scanorama were added. Pancreas: 16,382 cells, nine batches, 14 types, seven methods. There are 98 per-type F1/ASW results, prevalence tables and a rare-population subset table. Isolated-subset means reproduce the saved scIB aggregate scores.'),
        ('Results supported by the data', 'No method dominates all metrics. On PBMC, CCA has the highest iLISI and scVI the highest batch ASW. On pancreas, CCA has the highest iLISI and RPCA the highest cell-type ASW. Cova has the highest isolated-label F1/ASW under the current pancreas protocol, but the default isolated subset contains only seven T cells. Cova has the highest F1 for four of five types below 1% prevalence; epsilon is a clear counterexample, with fastMNN F1 about 0.862 versus Cova about 0.066.'),
        ('Protocol limitations requiring review', 'The pancreas comparison is not fully matched: R methods use approximately 2,000 Seurat HVGs while scVI/Scanorama use all 19,093 input genes; Cova/scVI are evaluated in 30 dimensions and other methods in 50. This is disclosed in protocol_by_method.csv. All UMAPs use the first 30 dimensions for visualization, which differs from the metric dimensions of some pancreas methods. No cell type in this pancreas dataset is exclusive to a single batch.'),
        ('Relation to the discussion plan', 'The added methods, pancreas benchmark, isolated-label scores and per-type comparisons are complete. A strictly matched pancreas gene-set/dimension protocol is not established by these runs. The optional second mouse-brain benchmark was not run. These gaps should be considered before making broad competitiveness claims.'),
        ('Suggested manuscript use', 'Use overall metrics and UMAP panels for the main comparison; include protocol, prevalence and per-type tables in supplementary material. Restrict biological-preservation claims to the specific observed metrics and populations, retaining the epsilon counterexample.'),
    ],
    '02_L2_ablation': [
        ('Completed work', 'A 2x2 pre/post-L2 ablation on PBMC and pancreas at w=0.1, 0.5 and 1.0 produced 24 embeddings. Graph LISI, ASW and pancreas isolated-label scores are complete. Thirty dataset-by-weight-by-metric contrasts include main effects, conditional effects and interactions.'),
        ('Interpretation', 'Across tested weights, post-L2 has a larger mean absolute main effect on iLISI for both datasets. Pre-L2 has a larger effect on pancreas isolated-label F1/ASW. The pancreas cell-type ASW magnitudes are approximately 0.019519 and 0.019518: effectively tied, rather than a meaningful win for one step.'),
        ('Reading the figures', 'Full Cova is shown with red circles and connecting lines; the other conditions use distinct symbols. Absolute effect size measures impact, not necessarily improvement. Consult the signed effects and interaction terms in the CSV. Some curve panels use expanded y axes; absolute changes remain available in the tables.'),
        ('Evidence boundaries', 'These are single-seed descriptive contrasts, not significance tests. Weights are distinct parameter settings, not independent biological replicates. No error bars or P values are invented. The sample-specific-HVG #Cova analysis remains a separate preprocessing analysis.'),
        ('Suggested manuscript use', 'Use the factorial curves and effect summary to motivate both normalization steps. Explain that their contributions depend on dataset, weight and metric; a small effect in one setting does not establish that a step can be removed universally.'),
    ],
    '03_method_clarity': [
        ('Prepared material', 'The new flow diagram follows cova.R: sample-specific loadings, shared rotation, projection, pre-L2, covariance target, weighted whitening/recoloring and post-L2. This is an implementation audit and wording proposal, not a new numerical benchmark.'),
        ('Suggested core definition', 'Cova performs covariance alignment in a shared PC space with a user-controlled correction strength. Cova returns corrected low-dimensional representations rather than corrected gene-expression values.'),
        ('Claims to moderate', 'Avoid optimizes biological preservation, ensures preservation and guarantee. The closed-form transformation contains no explicit objective that distinguishes biological from technical covariance. Empirical rare-population claims require dataset-, metric- and cell-type-specific qualification.'),
        ('Mathematical boundaries', 'The implementation uses an eigenvalue floor of epsilon=1e-10. At w=0, L2 steps still apply, so the output is not the original unnormalized PC matrix. Statements about exact alignment at w=1 must address rank/regularization and the distinction between the pre-post-L2 state and the final normalized output.'),
        ('Current status', 'Code, an implementation-aligned figure and a claim/evidence table are supplied for author review. The manuscript and formal response have not been edited.'),
    ],
    '04_weight_guidance': [
        ('Available evidence', 'Two sources are separated: original-protocol PBMC/HCL curves at 11 weights from 0 to 1, and new scIB scores at w=0.1/0.5/1.0 for full-L2 PBMC/pancreas. These use different metric definitions and must not be joined into one curve.'),
        ('Uncompleted proposals', 'The discussion plan proposed a full 11-weight pancreas sweep and label-free neighborhood-overlap or distance-correlation diagnostics. Those experiments were not run. Current results do not validate an automatic weight selector or a universal default.'),
        ('Label-free metric caveat', 'The current scIB silhouette_batch calculation stratifies by cell type and therefore requires cell-type labels. It cannot be presented as label-free selection evidence. iLISI needs only batch labels, but optimizing mixing alone can remove biological structure.'),
        ('Defensible guidance', 'Describe w as user-controlled correction strength. PBMC w=0.5 and pancreas w=0.1 are the settings used in these runs, not demonstrated automatic optima. Use the three-point curves to show trade-offs. A proposed neutral starting point or label-free heuristic needs explicit qualification and potentially additional validation.'),
        ('Suggested manuscript use', 'Place observed sensitivity curves in supplementary material with clear protocol labels. Use plan_vs_available_evidence.csv to distinguish tested results from pending guidance.'),
    ],
    '05_reference_RAG': [
        ('Prepared material', 'Existing step06-step11 reproduction evidence and Figure 5 cluster-count comparisons are organized here. The query bar chart is redrawn with the author\'s gray bars and red fetal-brain highlights, using the reproduced counts. No new LLM call or RAG benchmark was performed.'),
        ('Recommended positioning', 'Present this as a reference-projection and downstream-workflow proof of concept. Mouse-brain to human fetal-brain mapping is a positive-control-style demonstration, not automatic biological discovery or evidence of reduced hallucination.'),
        ('Meaning of the bar chart', 'Only 25 reference clusters with more than 200 assigned cells are shown. Their sum is not the total number of query cells. Counts are reproduced outputs, not classification accuracies, and are not replaced by original-paper printed values.'),
        ('Evidence boundaries', 'Stable reference mapping is not unique to Cova. File and count checks support workflow reproduction but do not establish superiority over other mappers or per-cell stability by themselves. No new matched timing comparison or LLM evaluation is available.'),
        ('Suggested manuscript use', 'Keep a concise application example in the main text, with workflow details and limitations in supplementary material. Address previously noted figure-label issues, including the incorrect PBMC legend in the original Figure 4, during manuscript revision.'),
    ],
}

extra_tables = {
    '03_method_clarity/claim_evidence_map.csv': [
        {'original_claim':'optimizes biological preservation','suggestion':'covariance alignment with user-controlled correction strength','evidence':'cova.R .fit_op/.pca_fit','status':'wording change pending'},
        {'original_claim':'ensures rare-population preservation','suggestion':'report specific tested populations and metrics','evidence':'per_celltype_metrics.csv including epsilon counterexample','status':'conditional empirical claim only'},
        {'original_claim':'corrected expression','suggestion':'corrected low-dimensional representation','evidence':'cova.R result$pca','status':'wording change pending'},
        {'original_claim':'identical final covariances at w=1','suggestion':'qualify rank, regularization and post-L2','evidence':'cova.R eigenvalue floors and .l2_norm','status':'mathematical qualification pending'},
    ],
    '04_weight_guidance/plan_vs_available_evidence.csv': [
        {'proposal':'PBMC/HCL original 11 weights','available':'yes, original metric definitions','gap':'not directly comparable to scaled graph LISI'},
        {'proposal':'PBMC/pancreas scaled scores at three weights','available':'yes, full-L2 subset of ablation','gap':'no intermediate pancreas weights'},
        {'proposal':'pancreas 11 weights','available':'no','gap':'not run'},
        {'proposal':'label-free neighborhood preservation','available':'no','gap':'not run; automatic selection not validated'},
        {'proposal':'universal default w','available':'not established','gap':'current values are dataset-specific choices'},
        {'proposal':'batch ASW without cell-type labels','available':'not with current silhouette_batch','gap':'current scIB function stratifies by cell type'},
    ],
    '05_reference_RAG/evidence_scope.csv': [
        {'item':'query counts','evidence':'25 clusters with >200 assigned cells','supports':'positive-control example','does_not_support':'classification accuracy or discovery'},
        {'item':'reference mapping','evidence':'existing step06-step11 artifacts','supports':'workflow reproduction','does_not_support':'uniqueness or new comparative performance'},
        {'item':'LLM/RAG','evidence':'no new call or benchmark','supports':'proposed downstream use','does_not_support':'reduced hallucination or superiority'},
        {'item':'timing','evidence':'previous runs used differing conditions','supports':'individual logs','does_not_support':'new matched timing comparison'},
    ],
}
for key, rows in extra_tables.items():
    folder, filename=key.split('/')
    pd.DataFrame(rows).to_csv(PACK/folder/'tables'/filename,index=False)

overview = [
    '# Cova Revision: Experiments and Figures for Author Review', '',
    'Prepared 2026-09-07 from the completed runs. There is one reviewer with five major comments; the five folders represent comments, not five separate reviewers.', '',
    'Start with index.html, ALL_REDRAWN_FIGURES.pdf and TABLES.xlsx. Each comment folder contains code/, tables/, figures/, README.md and FIGURE_CAPTIONS.md.', '',
    'The manuscript and formal response have not been rewritten. This is a traceable evidence and plotting package, not a claim that all reviewer concerns are resolved.', '',
    '## Decisions That Need Author Review', '',
    '1. Pancreas gene sets and evaluated dimensions are not fully matched; see protocol_by_method.csv.',
    '2. No pancreas type is batch-exclusive. Default isolated metrics cover seven T cells. Retain per-type results and the epsilon counterexample.',
    '3. Label-free w selection and a full pancreas weight sweep remain unvalidated. The RAG material is an application example, not an LLM benchmark.', '',
    '## Plotting and Metric Conventions', '',
    'Visuals follow the author\'s white background, fine frames, red Cova circles/lines, gray controls, original categorical palette and paired UMAP views. All methods and adverse results are retained. No replicates, confidence intervals or significance claims are invented.',
    'New scIB scores are scaled and higher-is-better. Original-protocol LISI/ASW curves are separate and must not be mixed with those scores.',
    'UMAP is recomputed from the first 30 embedding dimensions: uwot, cosine, 30 neighbors, min_dist=0.3, spread=1, seed=42. Quantitative metrics come from existing CSVs, not two-dimensional UMAP.', '',
    '## Reproduction and Portability', '',
    'Run bash code/redraw.sh to redraw PDF/PNG from the shipped tables and UMAP coordinates. No integration training is needed. Plotting uses R (base graphics and jsonlite), pdftoppm and pdfunite. The Python plotting script has been removed.',
    'author_templates.R extracts and executes actual plot/abline/barplot expressions from the archived author step03, step05 and step11 scripts, and the palette assignment from cova.R. Data, axis limits and labels are substituted; new layouts, tables, ablation conditions, heatmaps and the schematic are added in base R. provenance/author_plot_source_map.csv records the exact source lines and expressions. The original analysis scripts are not executed wholesale.',
    'TABLES.xlsx additionally uses openpyxl. The archived training/evaluation scripts retain server-specific paths: consult each script and the provenance notes before running them.',
    'Large h5ad/RDS matrices, training checkpoints and models stay on the server and are not duplicated in the archive. prepare.py and compute_umap.R are server-side build scripts; render_author.R and author_templates.R are portable with this package. Python remains only for experiment/evaluation scripts and non-plotting package assembly.',
    'provenance/source_manifest.csv records source paths and SHA256 digests. delivery_manifest.csv covers the delivered files. Original reviewer and discussion documents are kept unchanged, including their original languages.', '',
    '## Figure Files', '',
    'Figures are provided as PDF and 200 dpi PNG. C1-C5 identifiers refer to comments, not final manuscript figure numbers. Captions and source tables are listed in each folder and in figure_catalog.json.', '',
]
for folder,title in TITLES.items():
    lines=['# '+title,'']
    for head,text in NOTES[folder]:lines.extend(['## '+head,'',text,''])
    lines.extend(['## Files','','tables/ contains full-precision CSV data; figures/ contains PDF/PNG; code/ contains related experiment-script snapshots.',
                  'The shared redraw entry point is code/redraw.sh at the package root.',''])
    (PACK/folder/'README.md').write_text('\n'.join(lines))
    overview.extend(['### '+title,'',NOTES[folder][0][1],'',f'Details: {folder}/README.md.',''])
(PACK/'README.md').write_text('\n'.join(overview))
catalog=json.loads((PACK/'figure_catalog.json').read_text())
for folder in TITLES:
    lines=['# Figure Captions and Sources','']
    for item in catalog:
        if item['folder']==folder:
            lines.extend(['## '+item['name']+': '+item['title'],'',item['caption'],'',
                          'Sources: '+', '.join(item['sources']),''])
    (PACK/folder/'FIGURE_CAPTIONS.md').write_text('\n'.join(lines))

with pd.ExcelWriter(PACK/'TABLES.xlsx',engine='openpyxl') as writer:
    index=[]
    for folder in TITLES:
        for file in sorted((PACK/folder/'tables').glob('*.csv')):
            if file.name.startswith('UMAP_') or file.name.endswith('_metadata.csv'):continue
            frame=pd.read_csv(file)
            name=f'{folder[:2]}_{file.stem}'[:31]
            if name in writer.sheets:name=name[:27]+'_'+str(len(index))
            frame.to_excel(writer,sheet_name=name,index=False)
            index.append({'sheet':name,'source':str(file.relative_to(PACK)),'rows':len(frame)})
    pd.DataFrame(index).to_excel(writer,sheet_name='INDEX',index=False)
    for sheet in writer.book.worksheets:
        sheet.freeze_panes='A2';sheet.auto_filter.ref=sheet.dimensions
        for cell in sheet[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='666666')
        for col in sheet.columns:
            lengths=[len(str(c.value)) if c.value is not None else 0 for c in col]
            sheet.column_dimensions[col[0].column_letter].width=min(55,max(12,max(lengths)+2))
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment=Alignment(vertical='top')
                if isinstance(cell.value,float):cell.number_format='0.000000'
                if str(cell.value).lower()=='cova':cell.font=Font(color='CD5555',bold=True)

css='''body{font-family:Arial,sans-serif;color:#222;background:#fff;margin:0;line-height:1.65}main{max-width:1180px;margin:auto;padding:28px}h1{font-size:28px}h2{font-size:23px;border-bottom:1px solid #bbb;padding-top:26px}h3{font-size:17px}a{color:#196583}p{max-width:1000px}nav{display:flex;gap:18px;flex-wrap:wrap;border-block:1px solid #bbb;padding:12px 0}figure{margin:32px 0;border-bottom:1px solid #ddd;padding-bottom:20px}img{max-width:100%;height:auto;display:block}figcaption{font-size:14px;max-width:1050px}table{border-collapse:collapse;width:100%;font-size:13px}td,th{border:1px solid #ccc;padding:6px;text-align:left}th{background:#eee}.table-wrap{overflow-x:auto}.notice{border-left:4px solid #CD5555;padding-left:15px}code{font-size:13px}@media print{nav{display:none}figure{break-inside:avoid}h2{break-before:page}}'''
content=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
    '<title>Cova Revision: Author Review Package</title><style>'+css+'</style><main>',
    '<h1>Cova Revision: Experiments and Figures</h1><p>2026-09-07 | Five major comments from one reviewer | For author review</p>',
    '<p><a href="ALL_REDRAWN_FIGURES.pdf">All figures (PDF)</a> | <a href="TABLES.xlsx">Tables (Excel)</a> | <a href="README.md">Overview</a> | <a href="provenance/source_manifest.csv">Source manifest</a> | <a href="provenance/author_plot_source_map.csv">Author plotting code: source lines</a></p>',
    '<nav>'+''.join(f'<a href="#{folder}">Comment {int(folder[:2])}</a>' for folder in TITLES)+'</nav>',
    '<p class="notice">The current Comment 1 and 2 computations are complete, but evidence gaps remain: unmatched pancreas gene sets/dimensions, an isolated subset of seven T cells, and no validated label-free weight selector. The manuscript and formal response have not been rewritten.</p>',
    '<p>All 17 figures are rendered in R. Actual plotting expressions are extracted from the author\'s step03, step05 and step11 R scripts; the categorical palette comes from cova.R. New layouts and reviewer-specific panels are added in base R. The Python plotting implementation has been removed. UMAP coordinates and experimental metric values remain unchanged. New scIB metrics are scaled, higher-is-better scores; original-protocol curves are separate.</p>']
for folder,title in TITLES.items():
    content.extend([f'<section id="{folder}"><h2>{html.escape(title)}</h2>',
                    f'<p><a href="{folder}/README.md">Detailed notes</a> | <a href="{folder}/FIGURE_CAPTIONS.md">Captions</a></p>'])
    for head,text in NOTES[folder]:content.extend(['<h3>'+html.escape(head)+'</h3>','<p>'+html.escape(text)+'</p>'])
    if folder=='01_method_comparison':
        frame=pd.read_csv(PACK/folder/'tables/combined_metrics.csv')
        content.extend(['<h3>Seven-method results</h3><div class="table-wrap">',
                        frame.to_html(index=False,float_format=lambda x:f'{x:.4f}',na_rep='N/A'),'</div>'])
    for item in catalog:
        if item['folder']!=folder:continue
        base=f"{folder}/figures/{item['name']}"
        content.extend(['<figure>',f'<h3>{html.escape(item["title"])}</h3>',
            f'<a href="{base}.pdf"><img loading="lazy" src="{base}.png" alt="{html.escape(item["title"])}"></a>',
            '<figcaption>'+html.escape(item['caption'])+f' <a href="{base}.pdf">PDF</a></figcaption>','</figure>'])
    content.append('</section>')
content.append('</main></html>')
(PACK/'index.html').write_text('\n'.join(content))

class LinkCheck(HTMLParser):
    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ('href', 'src') and value and not value.startswith('#'):
                assert (PACK/value).is_file(), value

LinkCheck().feed((PACK/'index.html').read_text())
checks={'figures':len(catalog),'html_local_links':'pass','UMAP_matrices':0,'nonblank_PNGs':0}
assert len(catalog)==17
for item in catalog:
    path=PACK/item['folder']/'figures'/item['name']
    pixels=np.asarray(Image.open(path.with_suffix('.png')).convert('RGB'))
    # The inspected text-and-arrow schematic intentionally uses more whitespace.
    threshold=.005 if item['name']=='C3_method_flow' else .015
    assert np.mean(np.any(pixels<235,axis=2))>threshold, path
    assert path.with_suffix('.pdf').stat().st_size>1000
    checks['nonblank_PNGs']+=1
for dataset in ['PBMC','pancreas']:
    meta=pd.read_csv(PACK/f'01_method_comparison/tables/{dataset}_metadata.csv',index_col='cell')
    for path in (PACK/'01_method_comparison/tables').glob(f'UMAP_{dataset}_*.csv'):
        frame=pd.read_csv(path,index_col='cell')
        assert frame.index.is_unique and frame.index.equals(meta.index)
        assert frame.shape==(len(meta),2) and np.isfinite(frame.to_numpy()).all()
        checks['UMAP_matrices']+=1
assert checks['UMAP_matrices']==14
for table,expected in [('01_method_comparison/tables/combined_metrics.csv',14),
                       ('01_method_comparison/tables/per_celltype_metrics.csv',98),
                       ('02_L2_ablation/tables/ablation_metrics.csv',24)]:
    assert len(pd.read_csv(PACK/table))==expected
info=subprocess.run(['pdfinfo',str(PACK/'ALL_REDRAWN_FIGURES.pdf')],capture_output=True,text=True,check=True).stdout
pages=int(next(line.split(':',1)[1].strip() for line in info.splitlines() if line.startswith('Pages:')))
assert pages==17
checks['combined_PDF_pages']=pages
assert not any('\u4e00'<=char<='\u9fff' for char in (PACK/'index.html').read_text())
checks['english_generated_overview']='pass'
(PACK/'validation_report.json').write_text(json.dumps(checks,indent=2))

# Refresh snapshots and manifests only after all source edits are finalized.
manifest=pd.read_csv(PACK/'provenance/source_manifest.csv')
manifest=manifest[manifest.pack_file!='code/render.py']
for source in Path(__file__).parent.iterdir():
    if source.suffix in ['.py','.R','.sh']:
        destination=PACK/'code'/source.name
        shutil.copy2(source,destination)
        manifest=manifest[manifest.pack_file!=str(destination.relative_to(PACK))]
        manifest=pd.concat([manifest,pd.DataFrame([{'source':str(source.relative_to(WORK.parent.parent)),
            'pack_file':str(destination.relative_to(PACK)),'bytes':source.stat().st_size,
            'sha256':hashlib.sha256(source.read_bytes()).hexdigest()}])],ignore_index=True)
manifest.to_csv(PACK/'provenance/source_manifest.csv',index=False)
session=WORK/'.review_pack_build/umap_R_session.txt'
if session.exists():shutil.copy2(session,PACK/'provenance/umap_R_session.txt')
for n in [2,3,4,5]:
    source=WORK.parent/f'reproduction/comparison/visuals/original_figure-{n}.png'
    shutil.copy2(source,PACK/f'provenance/author_figure_{n}_style_reference.png')
files=[]
for path in sorted(PACK.rglob('*')):
    if path.is_file() and path.name!='delivery_manifest.csv':
        files.append({'file':str(path.relative_to(PACK)),'bytes':path.stat().st_size,
                      'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
pd.DataFrame(files).to_csv(PACK/'delivery_manifest.csv',index=False)
archive=PACK.with_suffix('.zip')
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for path in sorted(PACK.rglob('*')):
        if path.is_file():z.write(path,arcname=str(Path(PACK.name)/path.relative_to(PACK)))
print('REPORT_COMPLETE',len(files),'files',archive,flush=True)
