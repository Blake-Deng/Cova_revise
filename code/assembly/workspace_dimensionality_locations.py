from common import *
import difflib

source=(ROOT/'draft/submission_package_20260920_minimal/source/build/map_locations.py').read_text().replace("page.get_text('dict')","page.get_text('dict',flags=fitz.TEXTFLAGS_TEXT)")
helpers=ast.Module(body=[n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)],type_ignores=[])
exec(compile(helpers,'location_helpers','exec'),globals())
idx=index_pdf(OUT/'manuscript/Cova_revised_highlighted.pdf')
_,main,_=read_docx(OUT/'manuscript/Cova_revised_highlighted.docx')
maintexts=[xmltext(p) for p in paragraphs(main)]
spec=load(BASE_REPO/'validation/runtime7_manuscript_locations.json')
supp=fitz.open(OUT/'suppl/Cova_Supplementary_Figures_and_Tables.pdf')
supp_pages={}
for pi,page in enumerate(supp):
 text=page.get_text()
 for tag in ['Figure S1','Figure S2A','Figure S2B','Figure S3','Figure S4A','Figure S4B','Figure S5','Figure S6','Table S1','Table S2','Table S3','Table S4']:
  if 'Supplementary '+tag in text and re.search(r'^Supplementary '+re.escape(tag)+r'(?:\s|\.)',text,re.M):supp_pages[tag]=pi+1
supp.close()
for rec in spec:
 if rec['id'] in ['M27','M28']:
  pg=supp_pages['Figure S1'];rec['revised_location_text']=f'Supplementary Information, Figure S1, p. {pg}'
  rec['revised_location']={'ranges':[{'page':pg}]};continue
 if rec['id']=='M25':text=next(t for t in maintexts if t.startswith('The original Cova software is available'))
 else:
  score,text=max((difflib.SequenceMatcher(None,rec['revised'],t).ratio(),t) for t in maintexts)
  assert score>.70,(rec['id'],score)
 rec['revised']=text;rec['revised_location']=locate(text,idx);rec['revised_location_text']=formatloc(rec['revised_location'])
lookup={r['id']:r for r in spec}
path=OUT/'response/Cova_Response_to_Reviewers.docx';parts,d,rels=read_docx(path)
relation_ids={r.get('Id') for r in rels};next_relation=1
hits=[]
for p in paragraphs(d):
 if not p.xpath('.//w:highlight',namespaces=NS):continue
 # Preserve the user's hyperlinks, descriptions, original locations and highlighting.
 text=xmltext(p)
 for m in list(re.finditer(r'(M\d{2})\s+—.*?→ (.*?\.)(?=M\d{2}\s+—|$)',text)):
  key=m[1];old=m[0];new=old[:old.index('→ ')+2]+lookup[key]['revised_location_text']+'.'
  replace_span(p,old,new);hits.append(key)
 for h in p.findall('w:hyperlink',NS):
  match=re.match(r'^(M\d{2})',xmltext(h));key=match.group(1) if match else None
  if key in lookup:
   pg=lookup[key]['revised_location']['ranges'][0]['page']
   doc='../suppl/Cova_Supplementary_Figures_and_Tables.pdf' if key in ['M27','M28'] else '../manuscript/Cova_revised_highlighted.pdf'
   while 'rId'+str(next_relation) in relation_ids:next_relation+=1
   rid='rId'+str(next_relation);relation_ids.add(rid);next_relation+=1
   ET.SubElement(rels,'{'+REL+'}Relationship',Id=rid,Type=R+'/hyperlink',Target=doc+'#page='+str(pg),TargetMode='External')
   h.set('{'+R+'}id',rid)
assert len(set(hits))==34,(len(set(hits)),set(lookup)-set(hits))

# Replace standalone page-break paragraphs with page-break-before on the following paragraph.
# This avoids an empty page when a full-page figure and caption consume the preceding page.
body=d.find('w:body',NS);breaks=0
for p in list(paragraphs(d)):
 if xmltext(p) or not p.xpath('.//w:br[@w:type="page"]',namespaces=NS):continue
 nxt=p.getnext()
 if nxt is None or nxt.tag!='{'+W+'}p':continue
 pr=nxt.find('w:pPr',NS)
 if pr is None:pr=ET.Element('{'+W+'}pPr');nxt.insert(0,pr)
 node=pr.find('w:pageBreakBefore',NS)
 if node is None:node=ET.SubElement(pr,'{'+W+'}pageBreakBefore')
 node.set('{'+W+'}val','1');body.remove(p);breaks+=1

# Keep the first location block compact after the newly requested paragraph.
first=next(p for p in paragraphs(d) if p.xpath('.//w:highlight',namespaces=NS))
pr=first.find('w:pPr',NS);spacing=pr.find('w:spacing',NS)
spacing.set('{'+W+'}before','40');spacing.set('{'+W+'}after','40')
spacing.set('{'+W+'}line','200');spacing.set('{'+W+'}lineRule','exact')
save_docx(path,parts,d,rels)
dump(REPO/'validation/dimensionality_manuscript_locations.json',spec)
dump(WORK/'validation/location_mapping.json',{'locations':len(set(hits)),'occurrences':len(hits),'supp_pages':supp_pages,'page_breaks_normalized':breaks})
dump(WORK/'validation/supp_pages.json',supp_pages)
print('Mapped all 34 manuscript edits and updated response hyperlinks.',flush=True)
