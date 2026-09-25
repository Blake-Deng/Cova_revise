from common import *

report={'source':'User documents in folder 1','scientific_values_changed':False,'runtime_records_changed':False}

def media(path):
 with zipfile.ZipFile(path) as z:return {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if n.startswith('word/media/')}
def textparas(path):return [xmltext(p) for p in paragraphs(read_docx(path)[1])]
def tablevalues(path):
 d=read_docx(path)[1]
 return [[[xmltext(c) for c in r.findall('w:tc',NS)] for r in t.findall('w:tr',NS)] for t in d.find('w:body',NS).findall('w:tbl',NS)]
def restore_images(docx,pdf):
 doc=Document(docx)
 blobs=[doc.part.related_parts[s._inline.graphic.graphicData.pic.blipFill.blip.embed].blob for s in doc.inline_shapes]
 d=fitz.open(pdf);text_before=[p.get_text() for p in d]
 xrefs=[]
 for line in subprocess.check_output(['pdfimages','-list',str(pdf)],text=True).splitlines():
  f=line.split()
  if len(f)>11 and f[2]=='image':xrefs.append(int(f[10]))
 assert len(xrefs)==len(blobs),(str(pdf),len(xrefs),len(blobs))
 stats=[]
 for xref,blob in zip(xrefs,blobs):
  im=Image.open(BytesIO(blob)).convert('RGBA');bg=Image.new('RGBA',im.size,'white');bg.alpha_composite(im);im=bg.convert('RGB')
  d.update_object(xref,f'<< /Type /XObject /Subtype /Image /Width {im.width} /Height {im.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 >>')
  d.update_stream(xref,im.tobytes(),compress=True);stats.append({'width':im.width,'height':im.height})
 assert text_before==[p.get_text() for p in d]
 tmp=pdf.with_suffix('.full_resolution.pdf');d.save(tmp,garbage=4,deflate=True);d.close();tmp.replace(pdf)
 # Verify actual PDF image pixels match the source, after saving.
 d=fitz.open(pdf);xr=[]
 for line in subprocess.check_output(['pdfimages','-list',str(pdf)],text=True).splitlines():
  f=line.split()
  if len(f)>11 and f[2]=='image':xr.append(int(f[10]))
 for xref,blob in zip(xr,blobs):
  src=Image.open(BytesIO(blob)).convert('RGBA');bg=Image.new('RGBA',src.size,'white');bg.alpha_composite(src)
  actual=Image.open(BytesIO(d.extract_image(xref)['image'])).convert('RGB')
  assert actual.size==src.size and actual.tobytes()==bg.convert('RGB').tobytes()
 d.close();return stats

mapping={'Cova_revised_highlighted.docx':'manuscript','Cova_Response_to_Reviewers.docx':'response','Cova_Supplementary_Figures_and_Tables.docx':'suppl'}
for name,folder in mapping.items():
 before=SRC/name;after=OUT/folder/name
 assert media(before)==media(after),(name,'image data changed')
 old=read_docx(before)[1];new=read_docx(after)[1]
 assert len(old.xpath('.//w:highlight',namespaces=NS))==len(new.xpath('.//w:highlight',namespaces=NS)),name
report['uploaded_docx_images_and_yellow_highlights_preserved']=True
assert tablevalues(SRC/'Cova_Response_to_Reviewers.docx')==tablevalues(OUT/'response/Cova_Response_to_Reviewers.docx')
assert tablevalues(SRC/'Cova_Supplementary_Figures_and_Tables.docx')[1:]==tablevalues(OUT/'suppl/Cova_Supplementary_Figures_and_Tables.docx')[1:]
assert tablevalues(SRC/'Cova_revised_highlighted.docx')==tablevalues(OUT/'manuscript/Cova_revised_highlighted.docx')
report['all_scientific_docx_tables_unchanged']=True
newresp=textparas(OUT/'response/Cova_Response_to_Reviewers.docx')
oldresp=textparas(SRC/'Cova_Response_to_Reviewers.docx')
quotes=load(ROOT/'draft/submission_package_20260920_minimal/source/review_quotes.json')['reviewer']
for q in quotes:
 assert q['text'] in newresp,q['id']
report['reviewer_quotations_preserved']=len(quotes)
for prefix in ['(1) Integration performance.','(2) Speed and adjustable correction strength.']:
 assert next(t for t in oldresp if t.startswith(prefix))==next(t for t in newresp if t.startswith(prefix))
before=textparas(SRC/'Cova_revised_highlighted.docx');after=textparas(OUT/'manuscript/Cova_revised_highlighted.docx')
assert len(before)==len(after)
changed=[i for i,(a,b) in enumerate(zip(before,after)) if a!=b]
assert len(changed)==2,changed
report['manuscript_changed_paragraphs']=changed
response_xml=read_docx(OUT/'response/Cova_Response_to_Reviewers.docx')[1]
purples=response_xml.xpath('.//w:color[@w:val="7030A0"]',namespaces=NS)
assert len(purples)>=27;report['purple_reference_runs']=len(purples)

# Verify formal PBMC results and figure sources stay on the same 30-dimensional values.
for p in (BASE_REPO/'tables/numeric').glob('*.csv'):assert sha(p)==sha(REPO/'tables/numeric'/p.name),p.name
for p in (BASE_REPO/'tables/complete').glob('*.csv'):assert sha(p)==sha(REPO/'tables/complete'/p.name),p.name
for p in (BASE/'manuscript').glob('*.pptx'):assert sha(p)==sha(OUT/'manuscript'/p.name)
for p in (BASE/'manuscript').glob('*.png'):assert sha(p)==sha(OUT/'manuscript'/p.name)
rows=list(csv.DictReader((REPO/'tables/numeric/pbmc_7_methods.csv').open()))
assert len(rows)==7 and all(int(r['dimensions'])==30 for r in rows)
lookup={r['method'].lower():r for r in rows};lookup['fastmnn']=lookup['mnn']
r1=tablevalues(OUT/'response/Cova_Response_to_Reviewers.docx')[0]
for row in r1[1:]:
 r=lookup[row[0].lower()]
 assert row[1:]==[f"{float(r[k]):.3f}" for k in ['iLISI','cLISI','ASW_batch','ASW_celltype']],row
report['pbmc_seven_method_scores_synchronized']=True

# All new D17 references resolve locally, including Markdown relative links.
catalog=load(REPO/'tables/catalog.json');assert len(catalog)==22
for e in catalog:
 assert (REPO/e['readable_table']).exists()
 for f in e['csv_files']:assert (REPO/f).exists(),f
for p in [REPO/'tables/complete/D17.md',REPO/'tables/README.md',REPO/'validation/pbmc_dimensionality_audit/README.md']:
 for target in re.findall(r'\]\(([^)]+)\)',p.read_text()):
  if not target.startswith('http'):assert (p.parent/target).resolve().exists(),(p,target)
workbook=load_workbook(REPO/'tables/Complete_Evidence_Tables.xlsx',read_only=True)
for i in range(1,7):assert 'D17_'+str(i) in workbook.sheetnames
report['D17_parts_in_catalog_csv_markdown_and_workbook']=6
report['D17_audit_included']=load(REPO/'validation/pbmc_dimensionality_audit/validation/final_audit.json')

# Update source/caption records and keep assembly code with the GitHub archive.
for p in WORK.glob('*.py'):shutil.copy2(p,REPO/'code/assembly'/('workspace_dimensionality_'+p.name))
shutil.copytree(WORK/'validation',REPO/'validation/document_update_dimensionality',dirs_exist_ok=True)
names=[('main_highlighted','manuscript/Cova_revised_highlighted.docx'),('main_clean','manuscript/Cova_revised_clean.docx'),('response','response/Cova_Response_to_Reviewers.docx'),('supplementary','suppl/Cova_Supplementary_Figures_and_Tables.docx')]
image_report={}
for key,rel in names:
 path=OUT/rel;image_report[key]=restore_images(path,path.with_suffix('.pdf'))
 print('Restored and verified original pixels:',key,flush=True)
dump(REPO/'validation/document_image_resolution.json',image_report)

pages={}
pdftexts={}
for key,rel in names:
 p=(OUT/rel).with_suffix('.pdf');d=fitz.open(p);pages[key]=len(d);pdftexts[key]=[page.get_text() for page in d]
 assert all(len(t.strip())>120 for t in pdftexts[key]),(key,'near-empty page')
 outside=[]
 for pi,page in enumerate(d):
  for b in page.get_text('dict',flags=fitz.TEXTFLAGS_TEXT)['blocks']:
   if b['type']!=0:continue
   for line in b['lines']:
    x0,y0,x1,y1=line['bbox']
    if min(x0,y0)<-1 or x1>page.rect.width+1 or y1>page.rect.height+1:outside.append(pi+1)
 assert not outside,(key,outside)
 if key in ['response','supplementary']:
  thumbs=[]
  for pi,page in enumerate(d):
   pix=page.get_pixmap(dpi=45,alpha=False);im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples);ImageDraw.Draw(im).text((3,2),str(pi+1),fill='red');thumbs.append(im)
  w,h=thumbs[0].size;contact=Image.new('RGB',(4*w,((len(thumbs)+3)//4)*h),'#dddddd')
  for i,im in enumerate(thumbs):contact.paste(im,((i%4)*w,(i//4)*h))
  contact.save(WORK/'validation'/f'final_{key}_contact.jpg',quality=92)
 d.close()
normalize_pdf_text=lambda pages:[re.sub(r'\s+',' ',x).strip() for x in pages]
assert normalize_pdf_text(pdftexts['main_clean'])==normalize_pdf_text(pdftexts['main_highlighted'])
assert 12<=pages['response']<=15
assert 'the original PBMC Cova replay agrees exactly' not in '\n'.join(pdftexts['supplementary'])
report['pdf_pages']=pages

# Check the exact final PDF line locations and hyperlink pages.
spec=load(REPO/'validation/dimensionality_manuscript_locations.json')
parts,d,rels=read_docx(OUT/'response/Cova_Response_to_Reviewers.docx');linkmap={r.get('Id'):r.get('Target') for r in rels}
count=0
for p in paragraphs(d):
 if not p.xpath('.//w:highlight',namespaces=NS):continue
 for h in p.findall('w:hyperlink',NS):
  match=re.match(r'^(M\d{2})',xmltext(h));key=match.group(1) if match else None
  rec=next((r for r in spec if r['id']==key),None)
  if rec:
   target=linkmap[h.get('{'+R+'}id')];fname,pg=target.split('#page=')
   assert int(pg)==rec['revised_location']['ranges'][0]['page']
   assert (OUT/'response'/fname).resolve().is_file();count+=1
assert count>=34,count
report['location_hyperlinks_checked']=count;report['distinct_manuscript_locations']=len(spec)

readme=f'''# Cova revision package — 22 September 2026

This package incorporates the requested PBMC evaluation-dimensionality clarification into the three author-edited documents supplied in folder `1`.

- `manuscript/`: highlighted and clean DOCX/PDF, editable main figures and standalone Figure 2.
- `response/`: response letter DOCX/PDF, with purple evidence links and yellow original/revised manuscript locations.
- `suppl/`: Supplementary DOCX/PDF and editable PPTX. There are six numbered figures and four numbered tables. The Word/PDF includes Methods and has {pages['supplementary']} pages; the slide-only PPTX/PDF has 13 slides/pages and its index uses slide numbers.

Keep this package with `Cova_GitHub_20260922_dimensionality.zip`. Repository Table D17 now includes the complete PBMC 50/30-dimensional audit, all four metrics, input-object paths, source code, environments and Cova replay comparators; `tables/README.md` indexes all D01–D22 tables. The archive contains the files for updating https://github.com/Blake-Deng/Cova_revise.

The seven-method PBMC comparison remains at 30 evaluated dimensions. Current results, scientific tables, timing records and figure artwork are retained. The original uploaded DOCX files are preserved in the parent folder. PDF images retain the uploaded DOCX image pixels. Page/line references are tied to the accompanying `Cova_revised_highlighted.pdf`, with line numbering restarting on each page.
'''
(OUT/'README.md').write_text(readme)
p=REPO/'README.md';s=p.read_text()
s=s.replace('occupying 13 PDF/PPTX pages including the index (14 Word pages including Methods)',f'occupying 13 slide-only PDF/PPTX pages including the index ({pages["supplementary"]} Word/PDF pages including Methods)')
p.write_text(s)
# Update only the current slide-deck inventory entries whose index text changed.
manifest_path=REPO/'outputs/figure_decks/manifest.json'
manifest=load(manifest_path)
dump(REPO/'validation/dimensionality_document_audit.json',report)
dump(WORK/'validation/final_audit.json',report)
print(json.dumps(report,indent=2),flush=True)

# Package after all checks; hashes describe the delivered contents.
for folder in [OUT,REPO]:
 files=[p for p in sorted(folder.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='file_manifest.json']
 dest=(folder/'validation/file_manifest.json') if folder==REPO else (WORK/'validation/submission_file_manifest.json')
 dump(dest,[{'path':str(p.relative_to(folder)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files])
 archive=folder.with_suffix('.zip');temp=archive.with_suffix('.building.zip')
 with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in sorted(folder.rglob('*')):
   if p.is_file() and '__pycache__' not in p.parts:z.write(p,p.relative_to(folder.parent))
 with zipfile.ZipFile(temp) as z:assert z.testzip() is None
 temp.replace(archive)
 print('PACKAGED',archive,archive.stat().st_size,sha(archive),flush=True)
