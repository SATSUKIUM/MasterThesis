#!/usr/bin/env python3
"""Rebuild original SVGs, PDF inclusion copies and appendix text, locally only."""
from pathlib import Path
from html import escape
import argparse,json,os,shutil,subprocess,tempfile
import xml.etree.ElementTree as ET
P=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--from-existing-svg',action='store_true',help='Preserve the original display SVG bytes; only convert to PDF and typeset article');args=parser.parse_args()
if not args.from_existing_svg:
 # Preserve the original generator byte-for-byte, including its expected directory layout.
 with tempfile.TemporaryDirectory(prefix='nestdaq-format-svg-') as tmp:
  root=Path(tmp);d=root/'docs/format-study';d.mkdir(parents=True)
  for name in ['schema','fonts']:shutil.copytree(P/name,d/name)
  for name in ['build_format.py','packing-notes.html','pipeline-notes.html','format-notes.html','font-controls.js']:shutil.copy2(P/name,d/name)
  shutil.copytree(P/'reference/source',root/'resources/GitHub/nestdaq-user-impl')
  subprocess.run(['python3',str(d/'build_format.py'),'--verify-cpp'],check=True)
  shutil.copytree(d/'figures',P/'editable-svg',dirs_exist_ok=True)
  shutil.copy2(d/'layout-verification.json',P/'layout-verification.json')
  conf=root/'fonts.conf';conf.write_text('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd"><fontconfig><dir>'+escape(str(P/'fonts'))+'</dir><cachedir>'+escape(str(root/'cache'))+'</cachedir><alias><family>NestDAQ Noto Serif</family><prefer><family>Noto Serif</family></prefer></alias></fontconfig>')
  env=dict(os.environ,FONTCONFIG_FILE=str(conf))
  for dest in sorted((P/'svg').glob('*.svg')):
   subprocess.run(['rsvg-convert','--format=svg','--output',str(dest),str(d/'figures'/dest.name)],env=env,check=True)
def appendix_crop_offsets():
    # The archived generator starts the stage diagrams at y=90 or y=126.
    # With a callout, its border ends at y=113.
    offsets = {}
    for stage in json.loads((P/'schema/pipeline.json').read_text()):
        offsets[stage['id']] = 115 if stage.get('callout') else 76
        for side, comparison in stage.get('comparison', {}).items():
            offsets[f"{stage['id']}-{side}"] = 115 if comparison.get('callout') else 76
    for header in json.loads((P/'schema/headers-v1.json').read_text()):
        offsets[f"{header['id']}-bytes"] = 68
    for word in json.loads((P/'schema/words-v3.json').read_text()):
        offsets[f"{word['id']}-bits"] = 66
    return offsets


ET.register_namespace('', 'http://www.w3.org/2000/svg')
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
crop_offsets = appendix_crop_offsets()
(P/'pdf').mkdir(exist_ok=True)
for svg in sorted((P/'svg').glob('*.svg')):
    diagram = ET.parse(svg).getroot()
    x, y, width, height = diagram.attrib['viewBox'].split()
    crop = crop_offsets[svg.stem]
    cropped_height = float(height) - crop
    diagram.set('height', str(cropped_height))
    diagram.set('viewBox', f'{x} {float(y) + crop:g} {width} {cropped_height}')
    subprocess.run(
        ['rsvg-convert', '--format=pdf', '--output', str(P/'pdf'/f'{svg.stem}.pdf')],
        input=ET.tostring(diagram, encoding='utf-8'),
        check=True,
    )
subprocess.run(['python3',str(P/'article_to_tex.py')],check=True)
print('Archived SVG diagrams -> vector PDFs cropped for the appendix; HTML explanation -> appendix-body.tex.')
