"""保存した原本SVGをMark図とScan図に分割する。"""
from pathlib import Path
import copy
import xml.etree.ElementTree as ET
import subprocess
import sys
root = Path(__file__).resolve().parent
ET.register_namespace('', 'http://www.w3.org/2000/svg')
source = ET.parse(root / 'two-detector-time-region.svg').getroot()
items = list(source)
assert items[190].text == 'A & B Coin.' and items[217].text == 'Mark' and items[219].text == 'Scan'
for name, box, indices in [
    ('mark', '10 40 1080 295', list(range(190)) + [215,216,217]),
    ('scan', '10 225 1080 275', [0,1,2,3,4] + list(range(61,215)) + list(range(218,226))),
]:
    # index 61 is the TimeRegion heading; exclude any detector elements explicitly below.
    svg = ET.Element(source.tag, dict(source.attrib))
    svg.set('viewBox', box)
    svg.set('width', '1080')
    svg.set('height', box.split()[-1])
    for i in indices:
        el = copy.deepcopy(items[i])
        if name == 'scan' and i >= 5 and i < 190:
            if el.tag.endswith('text') and el.text != 'array TimeRegion':
                continue
            if el.tag.endswith('rect') and float(el.get('y','0')) < 274:
                continue
        svg.append(el)
    path = root / (name + '.svg')
    ET.ElementTree(svg).write(path, encoding='utf-8', xml_declaration=True)
    subprocess.run([sys.executable, str(root.parent / 'render-svg-pdf.py'), str(path)],
                   check=True)
