from common import *

def spacing(p,line,after=None,before=None):
 pr=p.find('w:pPr',NS)
 if pr is None:pr=ET.Element('{'+W+'}pPr');p.insert(0,pr)
 node=pr.find('w:spacing',NS)
 if node is None:node=ET.SubElement(pr,'{'+W+'}spacing')
 node.set('{'+W+'}line',str(line));node.set('{'+W+'}lineRule','exact')
 for k,v in [('after',after),('before',before)]:
  if v is not None:node.set('{'+W+'}'+k,str(v))

# Keep Figure 2 and its expanded caption on one page without changing the artwork or font size.
for name in ['highlighted','clean']:
 path=OUT/f'manuscript/Cova_revised_{name}.docx';parts,d,rels=read_docx(path)
 caption=get_para(d,'Cova integrates single-cell data across different sequencing platforms with high efficiency.')
 spacing(caption,260)
 pr=caption.find('w:pPr',NS);snap=pr.find('w:snapToGrid',NS)
 if snap is None:snap=ET.SubElement(pr,'{'+W+'}snapToGrid')
 snap.set('{'+W+'}val','0')
 for node in d.xpath('.//w:lnNumType',namespaces=NS):node.set('{'+W+'}restart','newPage')
 save_docx(path,parts,d,rels)

# Slightly reduce leading/paragraph space in 1(a) to keep the location list together.
path=OUT/'response/Cova_Response_to_Reviewers.docx';parts,d,rels=read_docx(path)
for needle in ['Response: We thank the reviewer for suggesting a broader comparison.','(1) Integration performance.','Evaluation dimensionality.','(2) Speed and adjustable correction strength.']:
 spacing(get_para(d,needle),240,after=60,before=0)
save_docx(path,parts,d,rels)
print('Adjusted only paragraph leading to avoid isolated spillover pages.')
