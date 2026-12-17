#!/bin/sh
set -eu

cd "$(dirname "$0")"
font_dir=${NOTO_SERIF_CJK_JP_DIR:?Set NOTO_SERIF_CJK_JP_DIR to the directory containing the Japanese Regular and Bold OTFs}

for diagram in tf-structure batch-comparison; do
  python3 ../render-svg-pdf.py --japanese-font-dir "$font_dir" "$diagram.svg"
done
