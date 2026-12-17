# 実装Cのコインシデンス判定の模式図

計測システム研究会2026発表資料の改訂版 `slides/revision-20261128.html` にあるスライド6「GPUでのコインシデンス判定」の図を使用した。検出器A・Bを例にした概念図で、測定値は含まない。改訂版と旧版の対応するスライドは同一のSVGを参照する。

- 原本 `workspace/20261102/LogicFilter-GPU-SPADI-A-WG4/measurements/20261127-gpu-coincidence-overview/image/gpu-coincidence-overview.svg`
- 原本SVGのSHA-256 `48cb586de4807717188fc03070affdd4cc41f11c334c59bd502d9a71160fdeff`
- 枠・矢印の座標と制御点は原本と同じ作業フォルダの `data/curved-layout.json` に由来する。

このフォルダで原本SVGから図PDFを再生成できる。変換スクリプトは論文リポジトリの Noto Serif Regular/Bold を指定し、PDFへの埋め込みを検証する。

```sh
python3 ../render-svg-pdf.py gpu-coincidence-overview.svg
```
