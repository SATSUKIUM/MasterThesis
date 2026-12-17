# DAQトポロジー図のビルダー

図を置く `figure` 環境内で `topology-builder.tex` を読み込み、続けて図ごとのTeXファイルを読み込む。TikZと `arrows.meta` は論文のプリアンブルで読み込んでいる。第6章の使用例は `06-logicfilter/measurement-topology/diagram.tex` にある。

- `\DAQDevice{ID}{列}{行}{表示名}` でデバイスを置く。列は右方向、行は上方向に増える。
- `\DAQDevice[個数]{ID}{列}{行}{表示名}` とすると、1つの箱にまとめた同種のプロセスの個数を表示する。
- `\DAQLink{送信元ID}{送信先ID}` でデバイス同士を結ぶ。1つのIDを複数の矢印に指定できる。

2台のリプレイヤーから1つのフィルターに入力する例。

```latex
\begin{DAQTopology}
  \DAQDevice{replay-a}{0}{1}{リプレイヤーA}
  \DAQDevice{replay-b}{0}{0}{リプレイヤーB}
  \DAQDevice{filter}{1}{0.5}{LogicFilter}
  \DAQDevice{sink}{2}{0.5}{Sink}

  \DAQLink{replay-a}{filter}
  \DAQLink{replay-b}{filter}
  \DAQLink{filter}{sink}
\end{DAQTopology}
```

1プロセスずつ描く場合は、次のコマンドで箱と矢印をまとめて生成できる。

- `\DAQDeviceStack{IDの接頭辞}{列}{中央の行}{個数}{表示名}` は、指定した個数の箱を1列に並べ、上から0始まりの番号を付ける。
- `\DAQFanIn{送信元の接頭辞}{個数}{送信先ID}` は、列の各箱から1つの送信先へ矢印を描く。
- `\DAQFanOut{送信元ID}{送信先の接頭辞}{個数}` は、1つの送信元から列の各箱へ矢印を描く。

第6章の個別表示の使用例は `06-logicfilter/measurement-topology/process-counts.tex` にある。
