# 検出器配置の3D模式図

`render.tex`が現行の原本。LuaLaTeXとLua-TikZ3dtoolsで立体の面、辺、粒子軌道を同一シーンで隠面処理する。ラベルは正面向きの注記として描画する。`diagram.tex`は移行前の手描き投影版として保持し、本文では使わない。

## 再生成

リポジトリルートから：

```sh
python3 figure/06-logicfilter/segment-pair-layout/build.py
```

出力は`detector-layout.pdf`。論文PDFはビルドしない。一時生成物とフォントキャッシュは一時ディレクトリへ出力する。最終ログは`build-last.log`（Git対象外）。LuaLaTeX、luatexja-fontspec、HaranoAjiMincho、TeX Gyre Termesが必要。

Lua-TikZ3dtoolsは`vendor/`に固定版を同梱。配布元とコミットは`vendor/VERSION.txt`、ライセンスは`vendor/LICENSE.txt`を参照。利用APIは同コミットの公式例・文書で確認した。

## 配置と条件

xは横、yはビーム奥方向、zは鉛直。投影は `(x+0.7y, z+0.45y)`、奥行きは`0.7x-y+0.45z`。立体を三角形に分割し、パッケージが面・線分をソート・遮蔽処理する。

リファレンス検出器A、標的、隙間なく並ぶ縦ストリップ3本と上下端センサを配置。L/Rは論理式で使う信号名を保持。寸法と飛跡は説明用で、実機形状・測定結果ではない。図PDFを画像化して、ラベル・重なり・余白を確認した。

## 論理回路との接続

右側に標準的なAND/ORゲートを配置し、上下端の各センサから信号線を引く。各セグメントのAND→3入力OR→AとのANDの順に接続。交差する信号線は白抜きで接続点と区別し、信号名は全配線の後に描画。物体名の引き出し線は細い灰色で信号線と区別。前面のセグメント境界は0.9 ptで描画し、ストリップ間の隙間は設けない。
