#!/usr/bin/env python3
"""Convert a LogicFilter SVG to PDF with the intended Noto Serif faces."""

import argparse
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--pdf-format", choices=("pdf", "pdf1.5"), default="pdf",
                        help="use pdf1.5 for figures included in a PDF 1.5 document")
    parser.add_argument("--japanese-font-dir", type=Path,
                        help="directory containing the Regular and Bold Noto Serif CJK JP OTFs")
    args = parser.parse_args()

    font_dir = Path(__file__).resolve().parent.parent / "10-3-nestdaq-dataformat" / "fonts"
    fonts = [font_dir / f"NotoSerif-{weight}.ttf" for weight in ("Regular", "Bold")]
    if args.japanese_font_dir:
        fonts.extend(args.japanese_font_dir / f"NotoSerifCJKjp-{weight}.otf"
                     for weight in ("Regular", "Bold"))
    for font in fonts:
        if not font.is_file():
            parser.error(f"Font file does not exist: {font}")

    output = args.output or args.svg.with_suffix(".pdf")
    with TemporaryDirectory(prefix="logicfilter-noto-") as temp:
        stage = Path(temp)
        (stage / "fonts").mkdir()
        for font in fonts:
            (stage / "fonts" / font.name).symlink_to(font.resolve())
        config = stage / "fonts.conf"
        config.write_text(f"""<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <dir>{escape(str(stage / "fonts"))}</dir>
  <cachedir>{escape(str(stage / "cache"))}</cachedir>
  <alias binding="strong">
    <family>NestDAQ Noto Serif</family>
    <prefer><family>Noto Serif</family></prefer>
  </alias>
  <alias binding="strong">
    <family>Hiragino Mincho ProN</family>
    <prefer><family>Noto Serif CJK JP</family></prefer>
  </alias>
</fontconfig>
""", encoding="utf-8")
        generated = stage / "figure.pdf"
        env = dict(os.environ, FONTCONFIG_FILE=str(config), PANGOCAIRO_BACKEND="fc")
        subprocess.run(["rsvg-convert", f"--format={args.pdf_format}", "--output", str(generated), str(args.svg)],
                       env=env, check=True)
        pdf = generated.read_bytes()
        names = {name.split(b"+")[-1] for name in re.findall(rb"/BaseFont\s*/([^\s/<>]+)", pdf)}
        expected = {font.stem.encode("ascii") for font in fonts}
        embedded = re.findall(rb"/FontFile[23]?\s+\d+\s+0\s+R", pdf)
        if not names or names - expected or len(embedded) < len(names):
            raise SystemExit(f"Expected embedded Noto Serif faces, got {sorted(names)!r}")
        if args.japanese_font_dir and not any(name.startswith(b"NotoSerifCJKjp-") for name in names):
            raise SystemExit("Expected an embedded Noto Serif CJK JP face")
        output.write_bytes(pdf)


if __name__ == "__main__":
    main()
