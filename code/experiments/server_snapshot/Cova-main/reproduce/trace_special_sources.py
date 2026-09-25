from pathlib import Path
from zipfile import ZipFile, BadZipFile
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'Cova-main/reproduction/hcl_50pc_rerun/diagnostic'
OUT.mkdir(parents=True, exist_ok=True)
matches = []
for path in sorted((ROOT / 'draft').rglob('*')):
    if path.suffix.lower() not in ('.docx', '.pptx') or path.name.startswith('~$'):
        continue
    try:
        with ZipFile(path) as archive:
            for name in archive.namelist():
                if name != 'word/document.xml' and not re.fullmatch(r'ppt/slides/slide\d+\.xml', name):
                    continue
                tree = ET.fromstring(archive.read(name))
                paragraphs = []
                for element in tree.iter():
                    if element.tag.rsplit('}', 1)[-1] == 'p':
                        paragraphs.append(''.join(node.text or '' for node in element.iter()
                            if node.tag.rsplit('}', 1)[-1] == 't'))
                hits = [i for i, line in enumerate(paragraphs)
                        if re.search(r'1\.106|1\.067|2\.675|special_coval|coval_sp|#\s*[Cc]ova', line)]
                if hits:
                    matches.append(f'FILE: {path.relative_to(ROOT)} :: {name}')
                    selected = sorted({j for i in hits for j in range(max(0, i-4), min(len(paragraphs), i+6))})
                    matches.extend(f'{j+1}: {paragraphs[j]}' for j in selected)
                    matches.append('')
    except BadZipFile:
        continue
(OUT / 'source_text_matches.txt').write_text('\n'.join(matches), encoding='utf-8')
print('\n'.join(matches))
