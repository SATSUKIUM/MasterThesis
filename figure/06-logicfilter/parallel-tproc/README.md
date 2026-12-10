# T103を用いた複数LogicFilter・複数GPUの処理率

結合run000668を8個の索引方式リプレイヤーから再生し、各条件で計800,000 TFを測定。8 FileNotSink、走査・初期化融合と全STF一括転送を適用。1 GPUで5条件、2 GPUで5条件、各1 RUN。

data/results.csv は LogicFilter-GPU-SPADI-A-WG4/measurements/20261126-fused-file-not-sink8/data/results.csv の固定コピー。SHA-256 は d43447f2ccfd62ef723310d972631ceb3dd23061664fc73d2c96fd2bc7eac812。プロセス別の総入力バイト数を各プロセスの総処理時間で割り、同一条件の処理率を合計した値を描画する。処理時間は受信とPoll/routingを含む送信処理全体を除く。測定条件と出典は[作業ログ](../../../workspace/20261210/logicfilter-draft/index.html)を参照。

このフォルダで root -l -b -q plot.C を実行すると、parallel-tproc.pdf を生成する。PDFは共通の pdf_output.hxx で余白と座標を正規化する。
