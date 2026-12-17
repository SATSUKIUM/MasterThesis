# LogicFilterの入力転送方式の模式図

計測システム研究会の発表スライド [LogicFilterのGPU化](../../../../../20261102/LogicFilter-GPU-SPADI-A-WG4/slides/index.html) から、比較の模式図に使われたSVGを取得した。図中のFEE台数はT103の入力とトリガー条件に対応する。

| 論文の図 | スライド | 原本のパス |
| --- | --- | --- |
| 実装Cと実装DのGPU入力転送 | 本編10/19 | `measurements/20261128-diagram-layout-refinement/image/p9-packed-h2d.svg` |
| 実装Dと実装EのGPU転送対象 | 補足B4 | `measurements/20261201-merge-target-stf/image/target-stf-test.svg` |

同梱したSVG原本からベクターPDFを再生成する。コマンドはこのディレクトリで実行する。

```sh
rsvg-convert --format=pdf1.5 --output=all-stf-transfer/all-stf-transfer.pdf all-stf-transfer/p9-packed-h2d.svg
rsvg-convert --format=pdf1.5 --output=selected-stf-transfer/selected-stf-transfer.pdf selected-stf-transfer/target-stf-test.svg
```
