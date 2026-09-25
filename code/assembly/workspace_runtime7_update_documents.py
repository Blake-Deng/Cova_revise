from pathlib import Path
from copy import deepcopy
import json,re,shutil,sys

ROOT=Path('/home/dt2024/dt2024020307/Feng_bioinformatics')
OUT=ROOT/'draft/Cova_Revision_20260922_runtime'
REPO=ROOT/'draft/Cova_GitHub_20260922_runtime'
WORK=ROOT/'Cova-main/reviewer_work/runtime_extension_20260922'
sys.path[:0]=[str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'),'/tmp/cova_pdf_label_vendor_fast',str(REPO/'code/assembly')]
from docx import Document
from docx.shared import RGBColor
from docx.enum.text import WD_COLOR_INDEX
from pptx import Presentation
from ten_items import prune
import fitz

deck=REPO/'outputs/figure_decks/Main_figures_editable.pptx'
pdf=REPO/'outputs/figure_decks/Main_figures_editable.pdf'
shutil.copy2(deck,OUT/'manuscript/Main_figures_editable.pptx')
shutil.copy2(pdf,OUT/'manuscript/Main_figures.pdf')

# Standalone editable Figure 2 and a publication-resolution raster.
p=Presentation(deck);prune(p,[1]);standalone=OUT/'manuscript/Figure_2_runtime7_editable.pptx';p.save(standalone)
d=fitz.open(pdf);pix=d[1].get_pixmap(dpi=600,alpha=False);png=OUT/'manuscript/Figure_2_runtime7_600dpi.png';pix.save(str(png));d.close()
assert pix.width==4500 and pix.height==6500,(pix.width,pix.height)

OLD_METHODS="The ScoreASW function from SeuratIntegrate was employed to calculate ASW, while compute_lisi from lisi was used to compute LISI. We retained the original evaluation code: Euclidean distances, arithmetic mean LISI across cells (perplexity = 30, nn_eps = 0), and ASW = (mean silhouette + 1)/2 using global batch or cell type labels. Higher LISI (batch) and ASW (cell type), and lower LISI (cell type) and ASW (batch), are preferred. Added population-specific evaluations used scIB isolated-label F1/ASW, per-type F1/ASW and cross-type-neighbor fractions (Supplementary Methods). The original computational performance evaluations were conducted on Intel(R) Xeon(R) CPU E5-2697 v2 @ 2.70GHz CPUs equipped with DDR3 memories. Cova’s runtime was measured under single-thread execution. Fisher's exact test was performed using the fisher.test function in R."
NEW_METHODS="The ScoreASW function from SeuratIntegrate was employed to calculate ASW, while compute_lisi from lisi was used to compute LISI. We retained the original evaluation code: Euclidean distances, arithmetic mean LISI across cells (perplexity = 30, nn_eps = 0), and ASW = (mean silhouette + 1)/2 using global batch or cell type labels. Higher LISI (batch) and ASW (cell type), and lower LISI (cell type) and ASW (batch), are preferred. Added population-specific evaluations used scIB isolated-label F1/ASW, per-type F1/ASW and cross-type-neighbor fractions (Supplementary Methods). The original computational performance evaluations and the revision timing runs were conducted on the same Intel(R) Xeon(R) CPU E5-2697 v2 @ 2.70GHz server. Cova’s runtime was measured under single-thread execution. Scanorama and scVI were timed in separate revision runs on the same 10,434 PBMC cells and 2,000 genes; Scanorama 1.7.4 used log-normalized input, whereas scVI 1.2.0 used raw counts for 200 CPU epochs with four threads. Because the original and revision timings were collected in separate sessions, their combined display is descriptive. Fisher's exact test was performed using the fisher.test function in R."
OLD_RESULTS="The metrics resulting from varying Weight values are shown in Figure 2A. Increasing Weight improved LISI (batch) while reducing ASW (cell type), illustrating adjustable integration strength. At Weight = 0.5, Cova gave LISI (batch), LISI (cell type), ASW (batch) and ASW (cell type) values of 3.039, 1.200, 0.478 and 0.619, respectively (Repository Table D01). Its LISI (batch) exceeded those of Harmony, fastMNN, scVI and Scanorama, and its ASW (cell type) exceeded those of scVI and Scanorama. CCA gave the highest LISI (batch) (3.400), RPCA the lowest ASW (batch) (0.443), and fastMNN the highest ASW (cell type) (0.639). Cova thus provided competitive integration performance, with relative performance depending on the metric. UMAPs show the resulting batch and cell type structure (Figure 2B). Cova also demonstrated rapid computation in the original PBMC runtime benchmark: approximately 2 seconds, compared with Harmony (36s), fastMNN (75s), RPCA (195s) and CCA (474s) (Figure 2C). These are the original timing measurements; scVI and Scanorama were not timed in that experiment."
NEW_RESULTS="The metrics resulting from varying Weight values are shown in Figure 2A. Increasing Weight improved LISI (batch) while reducing ASW (cell type), illustrating adjustable integration strength. At Weight = 0.5, Cova gave LISI (batch), LISI (cell type), ASW (batch) and ASW (cell type) values of 3.039, 1.200, 0.478 and 0.619, respectively (Repository Table D01). Its LISI (batch) exceeded those of Harmony, fastMNN, scVI and Scanorama, and its ASW (cell type) exceeded those of scVI and Scanorama. CCA gave the highest LISI (batch) (3.400), RPCA the lowest ASW (batch) (0.443), and fastMNN the highest ASW (cell type) (0.639). Cova thus provided competitive integration performance, with relative performance depending on the metric. UMAPs show the resulting batch and cell type structure (Figure 2B). Cova also demonstrated rapid computation. The original PBMC measurements were approximately 2 seconds for Cova, 36 seconds for Harmony, 75 seconds for fastMNN, 195 seconds for RPCA and 474 seconds for CCA. Separate revision runs on the same server and matched PBMC input required 15.8 seconds for Scanorama and 563.3 seconds for scVI (200 CPU epochs) (Figure 2C). Figure 2C distinguishes the two measurement sessions; their combined comparison is descriptive."
OLD_CAPTION="Cova integrates single-cell data across different sequencing platforms with high efficiency. (A) Quantitative Evaluation of Integration Metrics: Cova across the 11 Weight settings (0.0–1.0, step 0.1) is compared with CCA, RPCA, Harmony, fastMNN, scVI and Scanorama. The summary table reports Cova at Weight = 0.5. Higher LISI (batch) and ASW (cell type), and lower LISI (cell type) and ASW (batch), are preferred; all four follow the original definitions in Methods. (B) UMAP Visualization: Seven methods colored by batch (left) and cell type (right); Cova uses Weight = 0.5. (C) Original Runtime Benchmark: The original PBMC timing experiment (10,434 cells) reports Cova at 2s, compared with Harmony at 36s, fastMNN at 75s, RPCA at 195s and CCA at 474s. It is not a new matched timing comparison including scVI and Scanorama. Repository Table D01 provides the numerical comparison."
NEW_CAPTION="Cova integrates single-cell data across different sequencing platforms with high efficiency. (A) Quantitative Evaluation of Integration Metrics: Cova across the 11 Weight settings (0.0–1.0, step 0.1) is compared with CCA, RPCA, Harmony, fastMNN, scVI and Scanorama. The summary table reports Cova at Weight = 0.5. Higher LISI (batch) and ASW (cell type), and lower LISI (cell type) and ASW (batch), are preferred; all four follow the original definitions in Methods. (B) UMAP Visualization: Seven methods colored by batch (left) and cell type (right); Cova uses Weight = 0.5. (C) PBMC Running Time: Original measurements (dark teal; Cova in red) report Cova at 2s, Harmony at 36s, fastMNN at 75s, RPCA at 195s and CCA at 474s. Separate revision runs on the same server (light teal) report Scanorama at 15.8s and scVI at 563.3s; scVI used 200 CPU epochs. The sessions were not simultaneous, so the combined display is descriptive. Repository Table D01 provides the numerical integration scores; timing records are supplied in the accompanying code archive."

def rewrite(p,text,response=False):
    prop=deepcopy(p.runs[0]._r.rPr) if p.runs else None;yellow=bool(p._p.xpath('.//w:highlight'))
    p.clear();pattern=re.compile(r'(?:Figure R1C|Repository Table D\d+)') if response else None
    ranges=[(m.start(),m.end()) for m in pattern.finditer(text)] if pattern else []
    lead=re.match(r'^\(\d+\) [^.]+\.',text) if response else None
    cuts={0,len(text)}|{v for a,b in ranges for v in (a,b)}
    if lead:cuts.add(lead.end())
    cuts=sorted(cuts)
    for a,b in zip(cuts,cuts[1:]):
        r=p.add_run(text[a:b])
        if prop is not None:r._r.insert(0,deepcopy(prop))
        if response:
            r.font.color.rgb=RGBColor.from_string('7030A0') if any(x<=a and b<=y for x,y in ranges) else RGBColor(0,0,0)
            if lead and a<lead.end():r.bold=True
        if yellow:r.font.highlight_color=WD_COLOR_INDEX.YELLOW

highlight=Document(OUT/'manuscript/Cova_revised_highlighted.docx');found={}
mapping={OLD_METHODS:NEW_METHODS,OLD_RESULTS:NEW_RESULTS,OLD_CAPTION:NEW_CAPTION}
for p in highlight.paragraphs:
    if p.text in mapping:found[p.text]=True;rewrite(p,mapping[p.text])
assert set(found)==set(mapping),set(mapping)-set(found)
# Replace Figure 2 while retaining the other four exact image parts.
shape=highlight.inline_shapes[1];part=highlight.part.related_parts[shape._inline.graphic.graphicData.pic.blipFill.blip.embed];part._blob=png.read_bytes()
highlight.save(OUT/'manuscript/Cova_revised_highlighted.docx')
for p in highlight.paragraphs:
    for r in p.runs:r.font.highlight_color=None
highlight.save(OUT/'manuscript/Cova_revised_clean.docx')

OLD_RESPONSE="(2) Speed and adjustable correction strength. In the original PBMC runtime benchmark, Cova took approximately 2 s, compared with 36 s for Harmony, 75 s for fastMNN, 195 s for RPCA and 474 s for CCA (Figure R1C). These are the original measurements; scVI and Scanorama were not timed in that experiment. As shown in comment 4, increasing the weight improves batch mixing, while lower weights give better cell type separation in the tested data."
NEW_RESPONSE="(2) Speed and adjustable correction strength. In the original PBMC runtime benchmark, Cova took approximately 2 s, compared with 36 s for Harmony, 75 s for fastMNN, 195 s for RPCA and 474 s for CCA. We additionally timed the two new methods on the same server and matched PBMC input: Scanorama required 15.8 s, whereas scVI required 563.3 s for 200 CPU epochs (Figure R1C). Figure R1C distinguishes the original and revision sessions because they were measured separately. These observed values reinforce Cova’s low computational cost in this PBMC example. As shown in comment 4, increasing the weight improves batch mixing, while lower weights give better cell type separation in the tested data."
OLD_RCAP="Figure R1. Seven-method PBMC comparison. (A) LISI (batch), LISI (cell type), ASW (batch) and ASW (cell type); the red Cova curve evaluates correction strength; Table R1 reports w = 0.5. (B) UMAPs colored by batch and cell type. (C) Original PBMC runtime benchmark, not a new matched timing comparison including scVI and Scanorama. Numerical scores are given in Table R1."
NEW_RCAP="Figure R1. Seven-method PBMC comparison. (A) LISI (batch), LISI (cell type), ASW (batch) and ASW (cell type); the red Cova curve evaluates correction strength; Table R1 reports w = 0.5. (B) UMAPs colored by batch and cell type. (C) Observed PBMC running times. Dark teal bars (Cova in red) show the original Cova, Harmony, fastMNN, RPCA and CCA measurements; light teal bars show separate revision runs for Scanorama and scVI on the same server and matched input. Numerical integration scores are given in Table R1."
response=Document(OUT/'response/Cova_Response_to_Reviewers.docx');found={}
for p in response.paragraphs:
    if p.text==OLD_RESPONSE:found['response']=True;rewrite(p,NEW_RESPONSE,True)
    elif p.text==OLD_RCAP:found['caption']=True;rewrite(p,NEW_RCAP,True)
assert set(found)=={'response','caption'},found
shape=response.inline_shapes[0];part=response.part.related_parts[shape._inline.graphic.graphicData.pic.blipFill.blip.embed];part._blob=png.read_bytes()
response.save(OUT/'response/Cova_Response_to_Reviewers.docx')

OLD_SUPP="The PBMC comparison contains 10,434 cells from nine sequencing platforms. Existing Cova, CCA, RPCA, Harmony and fastMNN embeddings were evaluated at 30 dimensions, and scVI and Scanorama were added using the original 2,000 selected genes and 30-dimensional representations. This is an extension of the existing PBMC experiment, not a newly refitted 50-dimensional benchmark. The runtimes shown in main Figure 2C are the original five-method measurements. No runtime measurements for scVI or Scanorama were added."
NEW_SUPP="The PBMC comparison contains 10,434 cells from nine sequencing platforms. Existing Cova, CCA, RPCA, Harmony and fastMNN embeddings were evaluated at 30 dimensions, and scVI and Scanorama were added using the original 2,000 selected genes and 30-dimensional representations. This is an extension of the existing PBMC experiment, not a newly refitted 50-dimensional benchmark. Main Figure 2C retains the original five-method measurements and adds separate revision runs on the same Intel Xeon E5-2697 v2 server: 15.8 s for Scanorama 1.7.4 and 563.3 s for scVI 1.2.0 (200 CPU epochs, four threads). The sessions were measured separately, so the combined runtime display is descriptive."
supp=Document(OUT/'suppl/Cova_Supplementary_Figures_and_Tables.docx');hit=False
for p in supp.paragraphs:
    if p.text==OLD_SUPP:hit=True;rewrite(p,NEW_SUPP)
assert hit
supp.save(OUT/'suppl/Cova_Supplementary_Figures_and_Tables.docx')

changes={OLD_METHODS:NEW_METHODS,OLD_RESULTS:NEW_RESULTS,OLD_CAPTION:NEW_CAPTION}
(WORK/'validation/manuscript_runtime_changes.json').write_text(json.dumps(changes,indent=2,ensure_ascii=False)+'\n')
print('Updated Figure 2 artwork, manuscript, response and Supplementary text.')
