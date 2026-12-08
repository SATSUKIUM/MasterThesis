# コインシデンス判定の模式図

出典：/Users/kashima/codex-cli-workspace/master-thesis/workspace/20261102/LogicFilter-GPU-SPADI-A-WG4/measurements/20261126-coincidence-diagram/image/two-detector-time-region.svg

revision-20261128.htmlのP5の主図を無変更でコピー。SVGはフォント埋め込みで、外部参照なし。SHA256: 173cf19ab12a6d2483457dfd9c1c3770e24b69eb117df1b4c36b5e33a5c4b5f3

スライド左下のグループ化の挿絵は含まない。測定結果ではなく概念図。再作図用の元スクリプトと設定もsource-*として保存した（元の作業環境に依存する可能性がある）。掲載図の直接の原本はコピーしたSVG。

図PDFの再生成：
```sh
rsvg-convert --format=pdf --output=figure/06-logicfilter/coincidence-algorithm/two-detector-time-region.pdf figure/06-logicfilter/coincidence-algorithm/two-detector-time-region.svg
```
論文PDFのビルドとは独立。

## MarkとScanの分割

`python3 figure/06-logicfilter/coincidence-algorithm/split-diagram.py`で保存済みの原本SVGからmark.svg/pdfとscan.svg/pdfを生成する。図形・ビットパターンは原本を保持し、表示する要素とページ範囲を分ける。論文全体はビルドしない。
