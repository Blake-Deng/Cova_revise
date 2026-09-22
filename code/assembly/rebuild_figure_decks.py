"""Portable regrouping of preserved native figure/table objects.

Run update_metric_panels.py first to regenerate metric panels from final CSVs.
This script preserves the reviewed panel layouts and saved UMAP layers.
"""
from pathlib import Path
from copy import deepcopy
import json,re,hashlib
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/figure_decks'
FIGMAP={'S1':'main Figure 2','S2':'S1','S3':'S2A','S4':'S2B','S5':'S3','S6':'S4A','S7':'S4B','S8':'S5A','S9':'S6A','S10':'S5B','S11':'S6B','S12':'S7','S13':'S8','S14':'S9'}
TABLEMAP={'S1':'S2A','S2':'D02','S3':'S1','S4':'S2B','S5':'S2C','S6':'S2D','S7':'S3A','S8':'S3B','S9':'S3C','S10':'S4A','S11':'S4B','S12':'S4C','S13':'D13','S14':'D14','S15':'D15','S16':'D16','S17':'D17','S18':'D18','S19':'S1C','S20':'D20','S21':'D21','S22':'D22'}
INDEXED_TABLEMAP={'S1':'S2A','S2':'D02','S2A':'D02','S2B':'D17','S3':'S1','S3A':'S1A','S3B':'S1B','S3C':'S1C','S4':'S2B','S5':'S2C','S6':'S2D','S7':'S3A','S8':'S3B','S9':'S3C','S10':'S4A','S10A':'S4A','S10B':'D21','S11':'S4B','S12':'S4C','S13':'D13','S14':'D14','S15':'D15','S16':'D16','S17':'D18','S18':'D20','S19':'D22'}
TABLE_PARTS=[('S1A','S3',1),('S1B','S3',2),('S1C','S19',1),('S2A','S1',1),('S2B','S4',1),('S2C','S5',1),('S2D','S6',1),('S3A','S7',1),('S3B','S8',1),('S3C','S9',1),('S4A','S10',1),('S4B','S11',1),('S4C','S12',1)]

def compact(ids,kind=None):
    ids=list(dict.fromkeys(ids))
    groups=({'S2':'AB','S4':'AB','S5':'AB','S6':'AB'} if kind=='Figure' else {'S1':'ABC','S2':'ABCD','S3':'ABC','S4':'ABC'})
    for base,letters in groups.items():
        parts=[base+c for c in letters]
        if all(x in ids for x in parts):ids=[x for x in ids if x not in parts]+[base]
    ids=sorted(ids,key=lambda s:(s[0],int(re.search(r'\d+',s).group()),s[-1] if s[-1].isalpha() else ''))
    out=[];i=0
    while i<len(ids):
        j=i
        if re.fullmatch(r'[SD]\d+',ids[i]):
            while j+1<len(ids) and re.fullmatch(r'[SD]\d+',ids[j+1]) and ids[j+1][0]==ids[i][0] and int(ids[j+1][1:])==int(ids[j][1:])+1:j+=1
        elif re.fullmatch(r'S\d+[ABCD]',ids[i]):
            while j+1<len(ids) and ids[j+1][:-1]==ids[i][:-1] and ord(ids[j+1][-1])==ord(ids[j][-1])+1:j+=1
        out.append(ids[i]+('–'+ids[j] if j>i else ''));i=j+1
    return ', '.join(out)

REF=re.compile(r'(?:Supplementary )?(Figures?|Tables?) (S\d+[ABCD]?(?:[–-]S?\d+[ABCD]?)?(?:(?:,\s*| and )S\d+[ABCD]?(?:[–-]S?\d+[ABCD]?)?)*)')
def expand_ids(text):
    ids=[]
    for token in re.split(r',\s*| and ',text):
        if '–' in token or '-' in token:
            a,b=re.split('[–-]',token)
            if a[-1].isalpha() and b[-1].isalpha():ids += [a[:-1]+chr(i) for i in range(ord(a[-1]),ord(b[-1])+1)]
            else:ids += ['S'+str(i) for i in range(int(a[1:]),int(b.lstrip('S'))+1)]
        else:ids.append(token)
    return ids
def page_ranges(pages):
    groups=[]
    for n in sorted(set(pages)):
        if groups and n==groups[-1][-1]+1:groups[-1].append(n)
        else:groups.append([n])
    return ', '.join(str(g[0]) if len(g)==1 else f'{g[0]}–{g[-1]}' for g in groups)
def references(text,indexed=False):
    def repl(m):
        ids=expand_ids(m[2])
        mapping=FIGMAP if m[1].startswith('Figure') else INDEXED_TABLEMAP if indexed else TABLEMAP
        def mapped_id(k):
            if k in mapping:return mapping[k]
            base=re.sub('[ABCD]$','',k)
            if base in mapping:return mapping[base]+k[-1]
            raise KeyError(k)
        mapped=list(dict.fromkeys(mapped_id(k) for k in ids));kind='Figure' if m[1].startswith('Figure') else 'Table'
        supp=[x for x in mapped if x.startswith('S')];repo=[x for x in mapped if x.startswith('D')];main=[x for x in mapped if x.startswith('main')]
        parts=[]
        if supp:
            labels=compact(supp,kind)
            plural=',' in labels or '–' in labels
            parts.append('Supplementary '+kind+('s' if plural else '')+' '+labels)
        if repo:parts.append('Repository Table'+('s' if len(repo)>1 else '')+' '+compact(repo))
        parts.extend(main)
        return ' and '.join(parts)
    return REF.sub(repl,text)

def walk(shapes):
    for s in shapes:
        yield s
        if s.shape_type==6:yield from walk(s.shapes)
def settext(s,text):
    runs=[r for p in s.text_frame.paragraphs for r in p.runs]
    if len(runs)==1:runs[0].text=text
    else:
        prop=deepcopy(runs[0]._r.rPr) if runs else None
        s.text_frame.clear();r=s.text_frame.paragraphs[0].add_run();r.text=text
        if prop is not None:r._r.insert(0,prop)
def textbox(s,x,y,w,h,text,size=10,bold=False,name=None):
    sh=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
    if name:sh.name=name
    tf=sh.text_frame;tf.word_wrap=True;tf.margin_left=tf.margin_right=Inches(.02);tf.margin_top=tf.margin_bottom=0
    for i,line in enumerate(text.split('\n')):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.text=line;p.space_after=p.space_before=Pt(0);p.line_spacing=1.03
        for r in p.runs:r.font.name='Arial';r.font.size=Pt(size);r.font.bold=bold;r.font.color.rgb=RGBColor.from_string('222222')
    return sh

def legacy_main():
    OUT.mkdir(parents=True,exist_ok=True)
    source=ROOT/'source/indexed_panels.pptx';ppt=Presentation(source);slides=list(ppt.slides);ids=list(ppt.slides._sldIdLst)
    figs=[r for r in json.loads((ROOT/'source/figure_correspondence.json').read_text()) if r['new_supp']]
    entries=json.loads((ROOT/'source/indexed_slide_entries.json').read_text())
    sections=json.loads((ROOT/'source/table_sections.json').read_text());sec={s['id']:s for s in sections}
    captions={x['id']:x['caption'] for x in json.loads((ROOT/'source/original_figure_captions.json').read_text())}
    index=ppt.slides.add_slide(ppt.slide_layouts[6]);idx=ppt.slides._sldIdLst[-1]
    selected=[];manifest=[]
    for f in figs:
        old=f['source_slide']-1;s=slides[old];sid=f['new_supp']
        settext(s.shapes[0],'Supplementary Figure '+sid)
        caption=references(captions[f['old_supp']])
        # The sole top-level long text is the editable caption under the artwork.
        capshape=[x for x in s.shapes if x.has_text_frame and len(x.text)>150][-1];settext(capshape,caption)
        # Expanded destinations must not collide with the footer. Preserve the
        # artwork aspect ratio while reserving a little more caption space.
        group=next(x for x in s.shapes if x.shape_type==6)
        factor=(group.height-Inches(.32))/group.height
        group.height=round(group.height*factor);group.width=round(group.width*factor)
        group.left=round((ppt.slide_width-group.width)/2)
        for node in group._element.iter():
            if node.tag.rsplit('}',1)[-1] in ('rPr','defRPr','endParaRPr') and node.get('sz'):node.set('sz',str(round(int(node.get('sz'))*factor)))
        capshape.top-=Inches(.32)
        for cp in capshape.text_frame.paragraphs:
            for run in cp.runs:run.font.size=Pt(9.5)
        selected.append(old);manifest.append({'kind':'figure','id':sid,'old_id':f['old_supp'],'source_slide':old+1,'caption':caption})
    for sid,oldid,block in TABLE_PARTS:
        for n,(_,_,record) in enumerate(entries):
            if not record or record['id']!=oldid or record.get('block')!=block:continue
            old=n+1;s=slides[old];settext(s.shapes[0],'Supplementary Table '+sid)
            for sh in s.shapes:
                if sh.has_text_frame and not sh.name.startswith('table_cell|') and sh!=s.shapes[0]:
                    original=sh.text
                    updated=references(original,indexed=True)
                    if updated!=original:settext(sh,updated)
            # Replace previously appended cross-references by a concise title.
            title=sec[oldid]['title']
            if sid=='S1A':title='Controlled population design (summary).'
            if sid=='S1B':title='Complete and controlled population counts.'
            settext(s.shapes[1],title)
            selected.append(old);manifest.append({'kind':'table','id':sid,'original_table':oldid,'block':block,'source_slide':old+1,'title':title})
    for i,el in enumerate(ids):
        if i not in selected:ppt.part.drop_rel(el.rId)
    for el in list(ppt.slides._sldIdLst):ppt.slides._sldIdLst.remove(el)
    ppt.slides._sldIdLst.append(idx)
    for page,(old,record) in enumerate(zip(selected,manifest),2):
        ppt.slides._sldIdLst.append(ids[old]);record['page']=page
        for s in slides[old].shapes:
            if s.has_text_frame and s.text.isdigit() and s.top/Inches(1)>10.4:settext(s,str(page))
    pagemap={}
    for m in manifest:pagemap.setdefault(m['kind'][0].upper()+m['id'],[]).append(m['page'])
    for prefix in ['F','T']:
        for n in range(1,10 if prefix=='F' else 5):
            key=prefix+'S'+str(n)
            parts=[p for k,values in pagemap.items() if re.fullmatch(key+'[ABCDEF]',k) for p in values]
            if parts:pagemap[key]=sorted(set(parts))
    rows=[
      ('1(a): PBMC comparison','Main Figure 2 / Response R1','Table S2A','D02, D17, D22'),
      ('1(b): population overlap','Figures S1, S4, S8','Tables S1, S2B–S2D','D17–D20'),
      ('1(c): rare / isolated populations','Figures S5–S7, S9','Table S3','D14, D20'),
      ('2: L2 ablation','Figure S2','Table S4A','D15–D16, D21'),
      ('3: interpretation','Figures S1, S9','Tables S2D, S3C','See 1(b)/(c)'),
      ('4: Weight guidance','Figure S3','Tables S4B–S4C','D15–D16'),
      ('5 / Minor comments','Response; no new RAG benchmark','—','D13: workflow; D22: metrics')]
    textbox(index,.32,.22,6.86,.44,'Supplementary: core evidence and complete records',15,True)
    textbox(index,.33,.83,6.84,.67,'Nine figure groups and four tables. Paired figure parts remain on separate pages for readability. Complete records are in the accompanying GitHub archive (Repository Tables D01–D22).',10)
    y=1.64
    textbox(index,.33,y,6.8,.22,'Reviewer comment → core evidence → complete records',11,True);y+=.40
    for comment,fig,tab,data in rows:
        pages=[]
        for label,content in [('F',fig),('T',tab)]:
            for m in REF.finditer(content):
                for sid in expand_ids(m[2]):pages.extend(pagemap.get(label+sid,[]))
        pageinfo=page_ranges(pages) or 'See response'
        textbox(index,.33,y,1.62,.80,comment,10,True)
        textbox(index,2.02,y,5.12,.83,fig+'; '+tab+'\nCore page(s): '+pageinfo+'\nComplete records: '+data,9.5)
        y+=.96
    textbox(index,.33,9.01,6.84,.77,'Figure identity: R1 = main Figure 2; R2 = S1; R3/R4 = S2A/S2B; R5 = S3. Main figures are not duplicated in this Supplementary. Table source and code paths are listed in the GitHub archive’s catalog and figure_correspondence.csv.',9)
    textbox(index,6.63,10.56,.55,.15,'1',8)
    ppt.save(OUT/'Supplementary_editable.pptx')
    # Main and response panels come from the current final-value nine-slide deck.
    updated=ROOT/'outputs/presentation/20260920_Cova_Figures_original_metrics_editable.pptx'
    source=updated if updated.exists() else ROOT/'source/all_current_panels.pptx'
    for filename,numbers in [('Main_figures_editable.pptx',[1,2,4,5,7]),('Response_figures_editable.pptx',[2,3,8,9,6])]:
        p=Presentation(source);sourceids=list(p.slides._sldIdLst)
        for n,e in enumerate(sourceids,1):
            if n not in numbers:p.part.drop_rel(e.rId)
        for e in list(p.slides._sldIdLst):p.slides._sldIdLst.remove(e)
        for n in numbers:p.slides._sldIdLst.append(sourceids[n-1])
        p.save(OUT/filename)
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (OUT/'page_map.json').write_text(json.dumps(pagemap,indent=2)+'\n')
    print('Rebuilt 5 main figures, 5 response figures, 9 supplementary groups + 4 tables.')
def main():
    from ten_items import build,prune
    build()
    updated=ROOT/'outputs/presentation/20260920_Cova_Figures_original_metrics_editable.pptx'
    source=updated if updated.exists() else ROOT/'source/all_current_panels.pptx'
    for filename,numbers in [('Main_figures_editable.pptx',[1,2,4,5,7]),('Response_figures_editable.pptx',[2,3,8,9,6])]:
        p=Presentation(source);prune(p,[n-1 for n in numbers]);p.save(OUT/filename)
    print('Rebuilt 5 main figures, 5 response figures and 10 Supplementary items.')
if __name__=='__main__':main()
