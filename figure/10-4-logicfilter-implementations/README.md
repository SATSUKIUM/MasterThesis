# LogicFilterの入力転送方式の模式図

計測システム研究会の発表スライド [LogicFilterのGPU化](../../../../../20261102/LogicFilter-GPU-SPADI-A-WG4/slides/index.html) から、比較の模式図に使われたSVGを取得した。図中のFEE台数はT103の入力とトリガー条件に対応する。

| 論文の図 | スライド | 原本のパス |
| --- | --- | --- |
| 実装Cと実装DのGPU入力転送 | 本編10/19 | `measurements/20261128-diagram-layout-refinement/image/p9-packed-h2d.svg` |
| 実装Dと実装EのGPU転送対象 | 補足B4 | `measurements/20261201-merge-target-stf/image/target-stf-test.svg` |

同梱したSVG原本からベクターPDFを再生成する。変換には第6章と共通のスクリプトを使い、Fontconfigで論文リポジトリの Noto Serif 2.004 を指定する。原図には和文や太字のラベルがなく、PDFには Noto Serif Regular を埋め込む。指定書体にない縦三点リーダーは変換時に三つの円で描く。

リポジトリルートから実行する。

```sh
python3 figure/10-4-logicfilter-implementations/build.py
```
