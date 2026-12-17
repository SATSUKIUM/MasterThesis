#!/usr/bin/env python3
"""Render the two transfer diagrams in the thesis's Noto Serif faces."""

from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
RENDERER = ROOT.parent / "06-logicfilter" / "render-svg-pdf.py"
FIGURES = (
    ("all-stf-transfer", "p9-packed-h2d.svg"),
    ("selected-stf-transfer", "target-stf-test.svg"),
)
ELLIPSIS = re.compile(r'<text x="(\d+)" y="(\d+)" text-anchor="middle">⋮</text>')


def draw_ellipsis(match):
    x, baseline = map(int, match.groups())
    dots = "".join(
        f'<circle cx="{x}" cy="{baseline - offset}" r="1.2"/>'
        for offset in (12, 6, 0)
    )
    return f'<g fill="#242F5B">{dots}</g>'


def main():
    with TemporaryDirectory(prefix="logicfilter-transfer-svg-") as temp:
        for directory, filename in FIGURES:
            source = (ROOT / directory / filename).read_text(encoding="utf-8")
            svg, replacements = ELLIPSIS.subn(draw_ellipsis, source)
            if replacements != 2:
                raise ValueError(f"Expected two vertical ellipses in {filename}, got {replacements}")
            prepared = Path(temp) / filename
            prepared.write_text(svg, encoding="utf-8")
            subprocess.run(
                [sys.executable, str(RENDERER), str(prepared), "--pdf-format", "pdf1.5",
                 "-o", str(ROOT / directory / f"{directory}.pdf")],
                check=True,
            )


if __name__ == "__main__":
    main()
