#!/bin/sh
set -eu

cd "$(dirname "$0")"
font_dir=$(cd ../../10-3-nestdaq-dataformat/fonts && pwd)
font_environment=$(mktemp -d)
trap 'rm -rf "$font_environment"' EXIT
mkdir -p "$font_environment/share/fonts" "$font_environment/cache"
ln -s "$font_dir/NotoSerif-Regular.ttf" "$font_dir/NotoSerif-Bold.ttf" "$font_environment/share/fonts/"

export XDG_DATA_HOME="$font_environment/share"
export XDG_CACHE_HOME="$font_environment/cache"
export PANGOCAIRO_BACKEND=fc
for weight in Regular Bold; do
  selected_font=$(fc-match --format='%{file}' "Noto Serif:style=$weight")
  if [ "$(basename "$selected_font")" != "NotoSerif-$weight.ttf" ]; then
    printf 'Could not select the repository font NotoSerif-%s.ttf\n' "$weight" >&2
    exit 1
  fi
done

for diagram in tf-structure batch-comparison; do
  rsvg-convert --format=pdf --output="$diagram.pdf" "$diagram.svg"
done
