#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -f "$work/methods.hpp" "$work/demo"; rmdir "$work"' EXIT

# 測定用 main の直前までを取り込み、Test::run をそのまま呼ぶ。
sed '/^int main() {/,$d' source/perf_lut/cpu/main.cpp > "$work/methods.hpp"
clang++ -std=c++17 -O2 -I"$work" -Isource/perf_lut/cpu -Isource/verification/subtr \
    -Isource/nestdaq-user-impl -Isource/nestdaq-user-impl/LogicFilter \
    demo.cpp -o "$work/demo"
"$work/demo"
