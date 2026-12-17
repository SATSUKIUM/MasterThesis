# LogicFilterの処理時間の計測区間

計測システム研究会の発表資料「補足：ConditionalRunの計測境界」（バックアップB22）を基に、処理の順序と計測境界を示す模式図に整理した。

- スライドの出典は master-thesis の `workspace/20261102/LogicFilter-GPU-SPADI-A-WG4/slides/index.html`
- 図の原本は同じプロジェクトの `measurements/20261126-exclude-poll/image/clock-method.svg`
- 原本のSHA-256は `febf263c27cd441185bca2e358535441dbb4d8482d77776810be303277c6a240`

元のスライド図は `clock-method.svg` に保存した。本文用の `timing-diagram.svg` から、librsvgの `rsvg-convert` を使ってベクターPDFを生成する。

```sh
rsvg-convert --format=pdf1.5 --output=clock-method.pdf timing-diagram.svg
```
