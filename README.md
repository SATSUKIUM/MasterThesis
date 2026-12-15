# MasterThesis

- `src/main.tex`：表紙、共通設定、章の読み込み
- `src/subfiles/*.tex`：章ごとの本文、参考文献、付録
- `figure/`：章別・図別のデータ、ROOTマクロ、生成PDF
- `docs/`：参考資料・提出版PDF
- `misc/`：補助スクリプト・メモ
- `out/`：生成PDF・SyncTeXファイル（Git対象外）
- `build/latexmk/`：補助ファイル、ログ、DVI（Git対象外）
- `workspace/20261111/latex-git-setup/index.html`：準備の記録

## ビルド

リポジトリのルートで `make` を実行すると `out/main.pdf` を生成する。
VS Codeの専用レシピも同じ出力先を使用する。ビルドエラーのログは `build/latexmk/` にある。
補助ファイルの削除は `make clean`（生成PDFを保持）。
<!-- 章のみのビルド例：

```sh
latexmk -r .latexmkrc src/subfiles/03-introduction.tex
``` -->

図は `\includegraphics{example.pdf}` のように `figure/` 内の名前を指定する。
