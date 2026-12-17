# T103のTFサイズとLogicFilter処理時間

結合run000668の100,000 TFについて、実装A, 実装B, 走査と初期化を融合した実装Dを各1 RUN測定。索引方式リプレイヤー1個, LogicFilter 1個, Sink 4個。受信とPoll/routingを含む送信処理全体を除いた処理時間を用いる。元CSVの系列名は、それぞれ `cpu-baseline`, `cpu-fused`, `gpu-fused`。

data/plot-points.csv は LogicFilter-GPU-SPADI-A-WG4/measurements/20261126-fused-file-not-sink8/scatter/data/misc/plot-points.csv の固定コピー。SHA-256 は 4a470865cd7874fb6a99b5d42f8922dd73b07bde97df6a2aab89dbdc98fa1d54。入力サイズは10進MB、処理時間はms。

表示範囲は0–1.3 MB/TF、0–8 ms/TF。等重み一次回帰には表示範囲外を含む各実装の100,000 TFすべてを使う。元の測定条件と集計記録は[作業ログ](../../../workspace/20261210/logicfilter-draft/index.html)を参照。

このフォルダで root -l -b -q plot.C を実行すると、input-time-tproc.pdf を生成する。PDFは共通の pdf_output.hxx で余白と座標を正規化する。
