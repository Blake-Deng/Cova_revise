"""Build the ten-item Supplementary from reviewed artwork and measured tables.

No integration, metric calculation or UMAP fitting occurs in this layout step.
The frozen 13-item master preserves the author's manually reviewed arrangement.
"""
from pathlib import Path
from copy import deepcopy
import csv,json,re
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from pptx.oxml.xmlchemy import OxmlElement

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/figure_decks'
FIGURES=[('S1',1,'Pancreas comparison'),('S2A',2,'PBMC L2 ablation'),('S2B',3,'Pancreas L2 ablation'),('S3',4,'Weight sensitivity'),('S4A',5,'Complete pancreas UMAP'),('S4B',6,'Controlled pancreas UMAP'),('S5',11,'Rare-population F1'),('S6',13,'Exclusive-population diagnostics')]
FMAP={'S1':[('F','S1')],'S2':[('F','S2')],'S2A':[('F','S2A')],'S2B':[('F','S2B')],'S3':[('F','S3')],'S4':[('F','S4')],'S4A':[('F','S4A')],'S4B':[('F','S4B')],'S5':[('T','S2'),('T','S3')],'S5A':[('T','S2')],'S5B':[('T','S3')],'S6':[('D','D14')],'S6A':[('D','D14')],'S6B':[('D','D14')],'S7':[('F','S5')],'S8':[('T','S1')],'S9':[('F','S6')]}
TMAP={'S1':[('T','S1')],'S1A':[('T','S1')],'S1B':[('T','S1')],'S1C':[('D','D19')],'S2':[('D','D01'),('D','D04'),('D','D05'),('D','D06')],'S2A':[('D','D01')],'S2B':[('D','D04')],'S2C':[('D','D05')],'S2D':[('D','D06')],'S3':[('T','S2'),('T','S3'),('D','D09')],'S3A':[('T','S2')],'S3B':[('T','S3')],'S3C':[('D','D09')],'S4':[('T','S4'),('D','D10'),('D','D11'),('D','D12')],'S4A':[('T','S4')],'S4B':[('D','D11')],'S4C':[('D','D12')]}
REF=re.compile(r'(?:Supplementary )?(Figures?|Tables?) (S\d+[ABCD]?(?:[–-]S?\d+[ABCD]?)?(?:(?:,\s*| and )S\d+[ABCD]?(?:[–-]S?\d+[ABCD]?)?)*)')
def expand(s):
    out=[]
    for t in re.split(r',\s*| and ',s):
        if re.search('[–-]',t):
            a,b=re.split('[–-]',t)
            if a[-1].isalpha():out.extend(a[:-1]+chr(c) for c in range(ord(a[-1]),ord(b[-1])+1))
            else:out.extend('S'+str(n) for n in range(int(a[1:]),int(b.lstrip('S'))+1))
        else:out.append(t)
    return out
def labels(ids):
    ids=sorted(set(ids),key=lambda x:(int(re.search(r'\d+',x)[0]),x[-1]))
    if len(ids)<=1:return ''.join(ids)
    # Short lists are explicit, avoiding ambiguous ranges after renumbering.
    return ', '.join(ids[:-1])+' and '+ids[-1]
def references(text):
    def repl(m):
        result=[];mapping=FMAP if m[1].startswith('Figure') else TMAP
        for sid in expand(m[2]):
            if sid in mapping:result.extend(mapping[sid])
            else:
                base=re.sub('[ABCD]$','',sid)
                assert base in mapping,(sid,text)
                result.extend((kind,dest+sid[-1]) for kind,dest in mapping[base])
        parts=[]
        for kind,name in [('F','Supplementary Figure'),('T','Supplementary Table'),('D','Repository Table')]:
            ids=list(dict.fromkeys(i for k,i in result if k==kind))
            if ids:parts.append(name+('s' if len(ids)>1 else '')+' '+labels(ids))
        return ' and '.join(parts)
    return REF.sub(repl,text)
def readcsv(path):
    with path.open(newline='') as f:return list(csv.DictReader(f))
def dump(path,data):path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
def tables():
    comp=readcsv(ROOT/'tables/numeric/population_composition.csv')
    roles={'acinar':'Batch-exclusive','delta':'Batch-exclusive','gamma':'Partial overlap','alpha':'Fully shared','beta':'Fully shared'}
    rows=[]
    for r in comp:
        role='Rare (<1%)' if r['rare_below_1pct']=='True' else roles.get(r['celltype'],'Retained')
        rows.append([r['celltype'].replace('_',' '),r['full_cells'],r['full_batches']+'/9',r['controlled_cells'],r['controlled_batches']+'/9',role])
    result=[dict(id='S1',title='Population size and technology-batch coverage.',headers=['Cell type','Complete\ncells','Complete\ncoverage','Controlled\ncells','Controlled\ncoverage','Controlled role'],rows=rows,widths=[1.43,.76,.82,.83,.88,1.12],size=10,
        note='Complete: 16,382 cells; controlled: 13,755 cells. Acinar is retained only in celseq, delta only in celseq2, and gamma in celseq2 and inDrop1–4; all other cells are retained. Rare populations remain below 1% in both scenarios. Coverage refers to nine technology batches, not study accessions. Removal rules and prevalence are in Repository Tables D19–D20; exact batch-by-type counts are in tables/complete/population_batch_counts_full.csv and population_batch_counts_controlled.csv.',sources=['D03','D19','D20','population_composition.csv'])]
    methods=['Cova','CCA','RPCA','Harmony','fastMNN','scVI','Scanorama','PCA']
    methodkeys=['cova','cca','rpca','harmony','mnn','scvi','scanorama','pca']
    data=readcsv(ROOT/'tables/numeric/pancreas_per_celltype_all_224.csv')
    lookup={(r['scenario'],r['celltype'],r['method'].lower()):r for r in data}
    for sid,scenario in [('S2','full'),('S3','controlled')]:
        rows=[[r['celltype'].replace('_',' ')]+[f"{float(lookup[scenario,r['celltype'],m]['F1']):.4f}" for m in methodkeys] for r in comp]
        result.append(dict(id=sid,title=('Complete' if scenario=='full' else 'Controlled-overlap')+' pancreas: per-cell-type F1.',headers=['Cell type']+methods,rows=rows,widths=[1.43]+[.615]*6+[.81,.615],size=9.5,
            note='Fourteen cell types; seven integration methods and PCA. All methods use the supplied 2,000 genes and 50 dimensions; Cova uses Weight = 0.1. F1 is the best cluster-match F1 across the evaluated Leiden resolutions; higher values indicate better cell-type recovery. All methods were refitted after controlled removal. Values are displayed to four decimal places. Full-precision F1, per-type ASW, cross-type-neighbor fractions and selected resolutions (224 entries) are provided in Repository Table D14 and tables/numeric/pancreas_per_celltype_all_224.csv.',sources=['D14','pancreas_per_celltype_all_224.csv']))
    effects=readcsv(ROOT/'tables/complete/D10_part1.csv')
    chosen=[r for r in effects if r['Metric']=='LISI (batch)' or r['Metric'] in ['Isolated-label F1','Isolated-label ASW']]
    rows=[[r['Dataset'],r['Metric'],r['Pre-L2\nmean |effect|'],r['Post-L2\nmean |effect|']] for r in chosen]
    result.append(dict(id='S4',title='Summary of normalization effects across all 11 weights.',headers=['Dataset','Metric','Pre-L2 effect','Post-L2 effect'],rows=rows,widths=[1.0,2.6,1.33,1.33],size=11,
        note='Mean absolute effects across 11 weights; magnitude indicates impact, not improvement. This separate 30-dimensional 2 × 2 × 11 design contains 44 embeddings per dataset and 88 in total. Effects are compared within each metric because the scales differ. The full effect table is Repository Table D10; all embedding scores and contrasts are D15–D16; interactions are D21. Complete 11-weight tables for both L2 steps are D11–D12.',sources=['D10','D15','D16','D21']))
    return result
INDEX=[
 ('1(a): PBMC comparison','Main Figure 2 / Response R1','D01–D02; D17; D22'),
 ('1(b): population overlap','Figures S1, S4; Table S1','D03–D06; D17–D20'),
 ('1(c): rare / isolated populations','Figures S5–S6; Tables S2–S3','D07–D09; D14; D20'),
 ('2: L2 ablation','Figure S2; Table S4','D10; D15–D16; D21'),
 ('3: interpretation','Figures S1, S6; Table S3','D06; D09; D14'),
 ('4: Weight guidance','Figure S3','D11–D12'),
 ('5 / Minor comments','Response; no new RAG benchmark','D13: workflow; D22: metrics')]
def walk(shapes):
    for s in shapes:
        yield s
        if s.shape_type==6:yield from walk(s.shapes)
def settext(s,text):
    runs=[r for p in s.text_frame.paragraphs for r in p.runs]
    prop=deepcopy(runs[0]._r.rPr) if runs else None
    s.text_frame.clear();r=s.text_frame.paragraphs[0].add_run();r.text=text
    if prop is not None:r._r.insert(0,prop)
def textbox(slide,x,y,w,h,text,size=10,bold=False):
    s=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=s.text_frame
    tf.word_wrap=True;tf.margin_left=tf.margin_right=Inches(.015);tf.margin_top=tf.margin_bottom=0
    for i,line in enumerate(text.split('\n')):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.space_before=p.space_after=Pt(0);p.line_spacing=1.06
        for r in p.runs:r.font.name='Arial';r.font.size=Pt(size);r.font.bold=bold;r.font.color.rgb=RGBColor.from_string('222222')
    return s
def native_table(slide,rec):
    rows=[rec['headers']]+rec['rows'];ncol=len(rows[0]);width=6.86;y=1.36
    sh=slide.shapes.add_table(len(rows),ncol,Inches(.32),Inches(y),Inches(width),Inches(.48+len(rec['rows'])*.34));tab=sh.table
    sh.name='Editable Supplementary Table '+rec['id'];tab.first_row=False;tab.horz_banding=False
    for j,w in enumerate(rec['widths']):tab.columns[j].width=Inches(width*w/sum(rec['widths']))
    tab.rows[0].height=Inches(.49)
    for i,row in enumerate(rows):
        if i:tab.rows[i].height=Inches(.34)
        for j,value in enumerate(row):
            c=tab.cell(i,j);c.text=value;c.margin_left=c.margin_right=Inches(.035);c.margin_top=c.margin_bottom=Inches(.035);c.vertical_anchor=MSO_ANCHOR.MIDDLE
            c.fill.solid();c.fill.fore_color.rgb=RGBColor(255,255,255)
            pr=c._tc.get_or_add_tcPr()
            for edge in ['L','R','T','B']:
                draw=(i==0 and edge in ['T','B']) or (i==len(rows)-1 and edge=='B')
                ln=OxmlElement('a:ln'+edge);ln.set('w','10000' if draw else '0')
                if draw:
                    fill=OxmlElement('a:solidFill');color=OxmlElement('a:srgbClr');color.set('val','333333');fill.append(color);ln.append(fill)
                else:ln.append(OxmlElement('a:noFill'))
                pr.append(ln)
            for p in c.text_frame.paragraphs:
                p.alignment=PP_ALIGN.LEFT if j==0 else PP_ALIGN.CENTER;p.space_after=p.space_before=Pt(0)
                for r in p.runs:r.font.name='Arial';r.font.size=Pt(rec['size'] if i else min(rec['size'],8.5));r.font.bold=(i==0);r.font.color.rgb=RGBColor(0,0,0)
    # Suppress theme borders; only the three explicitly specified rules remain.
    for node in list(tab._tbl.tblPr):
        if node.tag.rsplit('}',1)[-1]=='tableStyleId':tab._tbl.tblPr.remove(node)
    end=y+.49+len(rec['rows'])*.34
    textbox(slide,.33,end+.22,6.84,1.7,rec['note'],10)
def prune(ppt,indices):
    ids=list(ppt.slides._sldIdLst)
    for i,e in enumerate(ids):
        if i not in indices:ppt.part.drop_rel(e.rId)
    for e in list(ppt.slides._sldIdLst):ppt.slides._sldIdLst.remove(e)
    for i in indices:ppt.slides._sldIdLst.append(ids[i])
def pages_for(text,pagemap):
    pages=[]
    for m in REF.finditer(text):
        kind='F' if m[1].startswith('Figure') else 'T'
        for sid in expand(m[2]):pages+=pagemap.get(kind+sid,[])
    return ', '.join(map(str,sorted(set(pages)))) or 'see response'
def build():
    OUT.mkdir(parents=True,exist_ok=True)
    ppt=Presentation(ROOT/'source/compact_13items.pptx');source=list(ppt.slides)
    # The former ASW grids are archived as tables, not labelled as figures.
    archive=Presentation(ROOT/'source/compact_13items.pptx');prune(archive,[9,10,12])
    for n,s in enumerate(archive.slides):
        settext(s.shapes[0],['Repository Table D14 — complete per-type ASW','Repository Table D14 — controlled per-type ASW','Repository data — batch-by-type counts'][n])
        for sh in s.shapes:
            if sh.has_text_frame and sh!=s.shapes[0] and references(sh.text)!=sh.text:settext(sh,references(sh.text))
    archive.save(OUT/'Additional_data_tables_editable.pptx')
    # Archive exact full/controlled counts from the reviewed coverage grid.
    texts=[s.text for s in walk(source[12].shapes) if s.has_text_frame and s.text]
    starts=[i for i,t in enumerate(texts) if t=='Cell type'];assert len(starts)==2
    for scenario,start in zip(['full','controlled'],starts):
        cells=texts[start:start+150];assert len(cells)==150
        grid=[cells[i:i+10] for i in range(0,150,10)]
        with (ROOT/f'tables/complete/population_batch_counts_{scenario}.csv').open('w',newline='') as f:csv.writer(f).writerows(grid)
        comp=readcsv(ROOT/'tables/numeric/population_composition.csv')
        for row,r in zip(grid[1:],comp):
            nums=list(map(int,row[1:]));assert sum(nums)==int(r[scenario+'_cells']);assert sum(n>0 for n in nums)==int(r[scenario+'_batches'])
    index=ppt.slides.add_slide(ppt.slide_layouts[6]);idxid=ppt.slides._sldIdLst[-1]
    oldids=list(ppt.slides._sldIdLst)[:-1];selected=[];manifest=[]
    for sid,i,title in FIGURES:
        s=source[i];settext(s.shapes[0],'Supplementary Figure '+sid)
        for sh in s.shapes:
            if sh.has_text_frame and sh!=s.shapes[0]:
                before=sh.text;after=references(before)
                if after!=before:settext(sh,after)
        selected.append(oldids[i]);manifest.append(dict(kind='figure',id=sid,title=title,source_page=i+1))
    records=tables()
    for rec in records:
        s=ppt.slides.add_slide(ppt.slide_layouts[6]);selected.append(ppt.slides._sldIdLst[-1])
        textbox(s,.32,.22,6.85,.42,'Supplementary Table '+rec['id'],15,True)
        textbox(s,.33,.81,6.84,.42,rec['title'],11,True);native_table(s,rec)
        manifest.append(dict(kind='table',id=rec['id'],title=rec['title'],sources=rec['sources']))
    keep={e.rId for e in [idxid]+selected}
    for e in list(ppt.slides._sldIdLst):
        if e.rId not in keep:ppt.part.drop_rel(e.rId)
        ppt.slides._sldIdLst.remove(e)
    for e in [idxid]+selected:ppt.slides._sldIdLst.append(e)
    pagemap={}
    for page,rec in enumerate(manifest,2):
        rec['page']=page;pagemap[rec['kind'][0].upper()+rec['id']]=[page]
        s=ppt.slides[page-1]
        footer=[sh for sh in s.shapes if sh.has_text_frame and sh.text.isdigit() and sh.top>Inches(10.4)]
        if footer:settext(footer[0],str(page))
        else:textbox(s,6.62,10.56,.55,.16,str(page),8)
    pagemap['FS2']=pagemap['FS2A']+pagemap['FS2B'];pagemap['FS4']=pagemap['FS4A']+pagemap['FS4B']
    textbox(index,.32,.22,6.86,.55,'Supplementary information: 6 figures and 4 tables',15,True)
    textbox(index,.33,.95,6.84,.73,'Ten numbered items. Figures S2 and S4 each span two pages. Each table occupies one page. Main figures are not repeated. Complete records and code: https://github.com/Blake-Deng/Cova_revise (Repository Tables D01–D22).',10)
    y=1.94
    textbox(index,.33,y,6.8,.25,'Reviewer comment → core evidence → complete records',11,True);y+=.45
    for comment,core,data in INDEX:
        textbox(index,.33,y,1.60,.82,comment,10,True)
        textbox(index,2.04,y,5.07,.82,core+'\nPage(s): '+pages_for(core,pagemap)+'\nRepository tables: '+data,9.5);y+=.95
    textbox(index,.33,9.13,6.84,.91,'Figure correspondence: R1 = main Figure 2; R2 = Supplementary S1; R3/R4 = S2A/S2B; R5 = S3. The two per-type F1 grids are now editable Tables S2–S3. Population counts and coverage are summarized in Table S1; the complete batch matrices and per-type ASW are in the repository.',9)
    textbox(index,6.62,10.56,.55,.16,'1',8)
    ppt.save(OUT/'Supplementary_editable.pptx')
    dump(OUT/'manifest.json',manifest);dump(OUT/'page_map.json',pagemap)
    dump(ROOT/'source/core_tables_10items.json',records)
    dump(ROOT/'source/retained_tables.json',{r['id']:r['sources'] for r in records})
    print('Built 6 figure groups + 4 one-page native tables; 13 PDF/PPTX pages including index.')
if __name__=='__main__':build()
