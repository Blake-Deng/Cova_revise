from common import *

supp_pages=load(WORK/'validation/supp_pages.json')
spec=load(REPO/'validation/dimensionality_manuscript_locations.json')
main_figure_page=next(r for r in spec if r['id']=='M26')['revised_location']['ranges'][0]['page']
resp=fitz.open(OUT/'response/Cova_Response_to_Reviewers.pdf')
r1=next(i+1 for i,p in enumerate(resp) if 'Figure R1. Seven-method' in p.get_text())
minor=next(i+1 for i,p in enumerate(resp) if 'MINOR COMMENTS' in p.get_text())
resp.close()
updates={
 1:f'Pages: manuscript {main_figure_page}; response {r1}',
 2:'Pages: '+', '.join(str(supp_pages[x]) for x in ['Figure S1','Figure S4A','Figure S4B','Table S1']),
 3:'Pages: '+', '.join(str(supp_pages[x]) for x in ['Figure S5','Figure S6','Table S2','Table S3']),
 4:'Pages: '+', '.join(str(supp_pages[x]) for x in ['Figure S2A','Figure S2B','Table S4']),
 5:'Pages: '+', '.join(str(supp_pages[x]) for x in ['Figure S1','Figure S6','Table S3']),
 6:'Pages: '+str(supp_pages['Figure S3']),
 7:'Page: response '+str(minor),
}
path=OUT/'suppl/Cova_Supplementary_Figures_and_Tables.docx';parts,d,rels=read_docx(path)
table=d.find('w:body',NS).find('w:tbl',NS)
for i,new in updates.items():
 cell=table.findall('w:tr',NS)[i].findall('w:tc',NS)[1];text=xmltext(cell)
 old=re.search(r'Pages?:.*$',text).group(0);replace_span(cell,old,new)
save_docx(path,parts,d,rels)
dump(WORK/'validation/supplementary_index.json',updates)

# Retain editable slide art; update only the index's archive name and clarify its slide numbering.
deck=OUT/'suppl/Cova_Supplementary_Figures_and_Tables.pptx'
with zipfile.ZipFile(deck) as z:parts={n:z.read(n) for n in z.namelist()}
pres=ET.fromstring(parts['ppt/presentation.xml']);prels=ET.fromstring(parts['ppt/_rels/presentation.xml.rels'])
targets={r.get('Id'):r.get('Target') for r in prels}
rid=pres.xpath('.//p:sldIdLst/p:sldId',namespaces={'p':'http://schemas.openxmlformats.org/presentationml/2006/main'})[0].get('{'+R+'}id')
name='ppt/'+targets[rid];text=parts[name].decode()
assert 'Cova_GitHub_20260921.zip' in text
text=text.replace('Cova_GitHub_20260921.zip','Cova_GitHub_20260922_dimensionality.zip').replace('Page(s):','Slide(s):')
parts[name]=text.encode()
with zipfile.ZipFile(deck,'w',zipfile.ZIP_DEFLATED) as z:
 for n,b in parts.items():z.writestr(n,b)
shutil.copy2(deck,REPO/'outputs/figure_decks/Supplementary_editable.pptx')
caption=get_para(read_docx(OUT/'manuscript/Cova_revised_highlighted.docx')[1],'Cova integrates single-cell data across different sequencing platforms with high efficiency.')
meta=load(REPO/'source/current_main_figure2_caption.json');meta['caption']=xmltext(caption)
dump(REPO/'source/current_main_figure2_caption.json',meta)
print('Updated Supplementary PDF index and editable slide index.',flush=True)
