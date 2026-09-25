from pathlib import Path
from copy import deepcopy
from io import BytesIO
from bisect import bisect_right
import ast, csv, hashlib, json, re, shutil, subprocess, sys, unicodedata, zipfile

ROOT=Path('/home/dt2024/dt2024020307/Feng_bioinformatics')
WORK=ROOT/'Cova-main/reviewer_work/package_clarification_20260922'
SRC=ROOT/'1'
OUT=SRC/'Cova_Revision_20260922_dimensionality'
REPO=SRC/'Cova_GitHub_20260922_dimensionality'
BASE=ROOT/'draft/Cova_Revision_20260922_runtime'
BASE_REPO=ROOT/'draft/Cova_GitHub_20260922_runtime'
AUDIT=ROOT/'draft/PBMC_score_audit_20260922'
sys.path[:0]=[str(ROOT/'Cova-main/reviewer_work/build_editable_ppt/vendor'),'/tmp/cova_pdf_label_vendor_fast']
from lxml import etree as ET
from docx import Document
import fitz
from PIL import Image, ImageDraw
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
NS={'w':W,'r':R}

def dump(p,x):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def xmltext(e):return ''.join(e.xpath('.//w:t/text()',namespaces=NS))
def paragraphs(d):return d.find('w:body',NS).findall('w:p',NS)
def read_docx(path):
 with zipfile.ZipFile(path) as z:parts={n:z.read(n) for n in z.namelist()}
 return parts,ET.fromstring(parts['word/document.xml']),ET.fromstring(parts['word/_rels/document.xml.rels'])
def save_docx(path,parts,d,rels):
 parts['word/document.xml']=ET.tostring(d,encoding='UTF-8',xml_declaration=True,standalone=True)
 parts['word/_rels/document.xml.rels']=ET.tostring(rels,encoding='UTF-8',xml_declaration=True,standalone=True)
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
  for n,b in parts.items():z.writestr(n,b)
def replace_span(e,old,new):
 text=xmltext(e);assert text.count(old)==1,(old[:90],text[:90])
 a=text.index(old);b=a+len(old);pos=0;first=True
 for t in e.xpath('.//w:t',namespaces=NS):
  s=t.text or '';end=pos+len(s)
  if pos<b and end>a:
   left=max(0,a-pos);right=min(len(s),b-pos)
   t.text=s[:left]+(new if first else '')+s[right:]
   t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');first=False
  pos=end
 assert xmltext(e)==text[:a]+new+text[b:]
def get_para(d,needle):
 ps=[p for p in paragraphs(d) if needle in xmltext(p)];assert len(ps)==1,(needle,len(ps));return ps[0]
def add_run(p,text,template=None,bold=None,color=None):
 run=ET.SubElement(p,'{'+W+'}r')
 if template is not None and template.find('w:rPr',NS) is not None:run.append(deepcopy(template.find('w:rPr',NS)))
 pr=run.find('w:rPr',NS)
 if pr is None:pr=ET.SubElement(run,'{'+W+'}rPr')
 for tag,value in [('b',None if bold is None else ('1' if bold else '0')),('color',color)]:
  if value is not None:
   node=pr.find('w:'+tag,NS)
   if node is None:node=ET.SubElement(pr,'{'+W+'}'+tag)
   node.set('{'+W+'}val',value)
 t=ET.SubElement(run,'{'+W+'}t');t.text=text;t.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
 return run
def hyperlink(p,rels,text,target,template=None):
 ids={r.get('Id') for r in rels};i=1
 while 'rId'+str(i) in ids:i+=1
 rid='rId'+str(i);ET.SubElement(rels,'{'+REL+'}Relationship',Id=rid,Type=R+'/hyperlink',Target=target,TargetMode='External')
 h=ET.SubElement(p,'{'+W+'}hyperlink');h.set('{'+R+'}id',rid)
 add_run(h,text,template,color='7030A0');return h
def export_pdf(path,label):
 profile=WORK/('lo_'+label);profile.mkdir(exist_ok=True)
 cmd=['libreoffice','-env:UserInstallation='+profile.as_uri(),'--headless','--convert-to','pdf','--outdir',str(path.parent),str(path)]
 p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,check=True)
 (WORK/(label+'_export.log')).write_text(p.stdout)
 assert path.with_suffix('.pdf').is_file(),p.stdout
 return str(path.with_suffix('.pdf'))
