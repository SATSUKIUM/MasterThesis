#!/usr/bin/env python3
"""Rebuild original SVGs, PDF inclusion copies and appendix text, locally only."""
from pathlib import Path
from html import escape
import argparse,json,os,re,shutil,subprocess,tempfile
import xml.etree.ElementTree as ET
P=Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--from-existing-svg', action='store_true',
                    help='Preserve the archived display SVGs while rebuilding the inclusion PDFs')
args = parser.parse_args()


def font_environment(root):
    font_dir = root / 'noto-serif'
    font_dir.mkdir()
    for face in ('Regular', 'Bold', 'Italic', 'BoldItalic'):
        font = P / 'fonts' / f'NotoSerif-{face}.ttf'
        (font_dir / font.name).symlink_to(font)
    config = root / 'fonts.conf'
    config.write_text(f'''<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <dir>{escape(str(font_dir))}</dir>
  <cachedir>{escape(str(root / 'cache'))}</cachedir>
  <alias binding="strong">
    <family>NestDAQ Noto Serif</family>
    <prefer><family>Noto Serif</family></prefer>
  </alias>
</fontconfig>
''')
    return dict(os.environ, FONTCONFIG_FILE=str(config), PANGOCAIRO_BACKEND='fc')


def generate_editable_svg(root):
    # Preserve the original generator and provide its expected directory layout.
    working = root / 'docs/format-study'
    working.mkdir(parents=True)
    for name in ('schema', 'fonts'):
        shutil.copytree(P / name, working / name)
    for name in ('build_format.py', 'packing-notes.html', 'pipeline-notes.html',
                 'format-notes.html', 'font-controls.js'):
        shutil.copy2(P / name, working / name)
    shutil.copytree(P / 'reference/source', root / 'resources/GitHub/nestdaq-user-impl')
    subprocess.run(['python3', str(working / 'build_format.py'), '--verify-cpp'], check=True)
    return working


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


def render_appendix_pdfs(editable, env):
    ET.register_namespace('', 'http://www.w3.org/2000/svg')
    ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
    offsets = appendix_crop_offsets()
    (P / 'pdf').mkdir(exist_ok=True)
    for svg in sorted((P / 'svg').glob('*.svg')):
        # Use the archived viewport dimensions and the editable lettering.
        archived = ET.parse(svg).getroot()
        diagram = ET.parse(editable / svg.name).getroot()
        x, y, width, height = archived.attrib['viewBox'].split()
        crop = offsets[svg.stem]
        cropped_height = float(height) - crop
        diagram.set('height', str(cropped_height))
        diagram.set('viewBox', f'{x} {float(y) + crop:g} {width} {cropped_height}')
        pdf = subprocess.check_output(
            ['rsvg-convert', '--format=pdf1.5'],
            input=ET.tostring(diagram, encoding='utf-8'), env=env,
        )
        names = {name.split(b'+')[-1]
                 for name in re.findall(rb'/BaseFont\s*/([^\s/<>]+)', pdf)}
        expected = {f'NotoSerif-{face}'.encode('ascii')
                    for face in ('Regular', 'Bold', 'Italic', 'BoldItalic')}
        embedded = re.findall(rb'/FontFile[23]?\s+\d+\s+0\s+R', pdf)
        if not names or names - expected or len(embedded) < len(names):
            raise ValueError(f'{svg.name}: expected embedded Noto Serif faces, got {sorted(names)!r}')
        (P / 'pdf' / f'{svg.stem}.pdf').write_bytes(pdf)


with tempfile.TemporaryDirectory(prefix='nestdaq-format-svg-') as tmp:
    root = Path(tmp)
    working = generate_editable_svg(root)
    editable = working / 'figures'
    env = font_environment(root)
    if not args.from_existing_svg:
        shutil.copytree(editable, P / 'editable-svg', dirs_exist_ok=True)
        shutil.copy2(working / 'layout-verification.json', P / 'layout-verification.json')
        # The preview SVGs retain the original export path.
        archive_env = dict(os.environ, FONTCONFIG_FILE=env['FONTCONFIG_FILE'])
        for svg in sorted((P / 'svg').glob('*.svg')):
            subprocess.run(['rsvg-convert', '--format=svg', '--output', str(svg),
                            str(editable / svg.name)], env=archive_env, check=True)
    render_appendix_pdfs(editable, env)

subprocess.run(['python3', str(P / 'article_to_tex.py')], check=True)
print('Vector PDFs with Noto Serif and appendix-body.tex generated.')
