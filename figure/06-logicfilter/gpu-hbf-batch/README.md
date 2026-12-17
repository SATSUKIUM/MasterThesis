# GPUバッチ処理の模式図

論文リポジトリの Noto Serif を欧文に、日本語用の Noto Serif CJK JP を和文に使う。
[Noto CJK Serif 2.003 の配布元](https://github.com/notofonts/noto-cjk/tree/Serif2.003/Serif/OTF/Japanese)から
`NotoSerifCJKjp-Regular.otf` と `NotoSerifCJKjp-Bold.otf` を用意する。
このフォルダで、その2ファイルを置いたディレクトリを指定して実行する。

```sh
NOTO_SERIF_CJK_JP_DIR=/path/to/japanese-fonts sh build.sh
```

変換時に元SVGのヒラギノ指定を Noto Serif CJK JP に割り当て、生成したPDFの書体の埋め込みを検証する。
