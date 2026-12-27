"""Generate the standalone diagrams in a new output directory. Run with python3 draw-guide.py OUTPUT_DIR."""
import sys
from pathlib import Path
from html import escape as h
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=False)
pages=[]
def page(group, title, focus, question, source, *blocks):
    pages.append((group,title,focus,question,source,blocks))
def flow(*rows):return ('flow',rows)
def grid(title, rows):return ('grid',(title,rows))
def bars(title, rows):return ('bars',(title,rows))

page("入口", "1件の発火ができるまで","0123456",
"まず、方式名を伏せて1件の発火を作ってみましょう。各図の上に同じ工程を並べ、今回注目する部分を濃く示します。最後の「受信」はGPUから結果を戻すときの工程です。実装によっては複数の工程を一つのループで済ませます。",
"40 ch の共通条件　｜　perf_lut/cpu/main.cpp と cpu/trigger.hpp",
flow(("設定時","左右の組","親の所属","判定式を準備"),("HBFごと","前回分を消す","時刻を補正","窓を登録"),("判定","両端をAND","組を親へOR","式で判定"),("出力","直前と比較","0→1を抽出","時刻列を返す")),
"設定は何度も使えます。作業領域は次の入力のために初期化します。HBFは一まとまりの時間区間で、今回は131,072ビンです。1ビンは時刻を数える最小の目盛りです。",
"式Aでは40本の入力を隣り合う2本ずつの20組にします。組番号を4で割った余りが行き先です。組0, 4, 8, 12, 16のいずれかで両端がそろえば、親G0が1になります。G1, G2, G3も同様です。",
flow(("前半","G0 と G1","両方が1","条件1"),("後半","G2 と G3","両方が1","条件2"),("式A","条件1 OR 条件2","成立を F とする","立ち上がりへ")),
"以降は、設定のうち組0と組1にだけヒットを入れます。残りを0とするので、式Aの答えはG0 AND G1です。まず02で正解を作り、03～09で同じ答えを得るCPUの処理を比べてください。10以降では部分測定、MARQ相当、CUDAで何が変わるかを見ます。",
"図の読み方　　Markはヒットの有効範囲を書き込む処理、Scanは登録済みの情報から判定し、時刻を取り出す処理です。最上段は仕事の種類を表します。実際の実行順は各図の矢印で追ってください。ここでワードとは一度に扱う32ビットや64ビットの整数、LUTとは入力を番地にして答えを読む表です。")

page("共通の例","4ヒットを手で追ってみる","12345",
"前の解説の8ビン例から、測定した式Aと同じ5ビン窓に移ります。入力は説明用に選んだ4件です。下の時刻はすべて補正後で、左から時間順に読みます。",
"手計算用の入力　｜　実測の乱数データとは区別する",
grid("1. Mark　中心の前後2ビンを1にする", [("左  ch0  中心3","0111110000"),("右  ch1  中心5","0001111100"),("左  ch2  中心4","0011111000"),("右  ch3  中心6","0000111110")]),
"組0は1～5と3～7が重なるので、3～5で成立します。組1は2～6と4～8が重なり、4～6で成立します。同じ親の残りの組はすべて空なので、これがそのまま親の値になります。",
grid("2. 親から判定し、発火時刻を取り出す",[("G0　組0から","0001110000"),("G1　組1から","0000111000"),("親の番地","0001332000"),("式Aの答え F","0000110000"),("立ち上がり","0000100000")]),
"親の番地はG0を1の位、G1を2の位、G2を4の位、G3を8の位として足します。ビン4は1＋2＝3なので、最終LUTの3番を引くと1です。ビン5も1ですが、直前も1です。",
"答え合わせ　　真になったビンは4, 5、返す時刻列は［4］です。以降のどの実装でもここは変わりません。数字を2進数で書くときは上位ビットを左に置きます。時刻の図だけはビン0を左に置きます。")

page("CPU・縦にまとめる","Direct16　1ビンごとに表を引く","234",
"ビン4だけを取り出します。縦方向は同じ時刻の別チャンネル、横方向は同じチャンネルの別時刻です。ここでは4本の入力がそろっています。両端がどの組に属するかは、表を作ったときに織り込んでおけます。",
"Trigger.cxx　MarkImpl, ScanSubTRandMarkMainTR, Scan　｜　PackedSubTR.h",
flow(("登録前","使用ビットが1","未ヒット","初期値"),("ch0 到着","下位4ビット","1111 → 1110","該当ビットを消す"),("ch1, 2, 3","1110 → 1100","1100 → 1000","1000 → 0000")),
"符号に注意してください。Direct16の組の記録は、ヒットが来たらビットを0にします。両端が00なら成立です。図02では、信号があるときに1を表示しています。親の出力ビットは成立時に1です。",
flow(("ch0～15","下位16ビット","表のFFF0番","G0, G1 → 3"),("ch16～31","上位16ビット","すべて未ヒット","寄与は0"),("ch32～39","次のワード","8本とも空","寄与は0"),("合流","3 OR 0 OR 0","最終表の3番","F＝1")),
"FFF0は16進表記です。下の4ビットだけが0で、上の12ビットは1です。残りの2区画の出力をORしてから最後の表に渡します。ANDと所属先の振り分けが前段の表引きに含まれます。",
"16は1回に表へ入れるビット数です。32ビットの整数を二つ使い、最初の整数を16ビットずつに分けて表を2回、次の整数で1回引きます。前段の参照は合計3回です。後段では隣り合うビンの判定を比べます。",
"残る仕事　　従来のDirect16は入力をチャンネルごとに走査し、空の時刻も含めて広い配列を初期化し、全域を調べます。次の図では、再走査と全域の処理を順に減らします。")

page("CPU・縦にまとめる","索引とSparse16　何を探さずに済むか","01235",
"入力を探す回数と、時刻を調べる個数は別々に変えられます。40チャンネルのうち4件だけ届く例に戻ります。",
"Trigger.cxx　MarkIndexed, ResetRegions, DirectPass　｜　D16_index, Sparse16_index",
flow(("Direct16","ch0を探す","4件を読み直す","40 ch分繰り返す"),("D16_index","1件を読む","FEMとchで引く","該当先へ書く")),
"元のループは、チャンネル番号を固定して一致する入力を探します。索引を付けると、受け取った1件から書き込み先の一覧が分かります。FEMは入力元の装置です。この例では入力を調べる回数は40×4回から4回になります。窓の書き込み自体は残ります。",
grid("Sparse16_index　入力が触れたビンには目印を残す",[("どれかが到着","0111111110"),("親が一つ以上","0001111000"),("最終判定","0000110000")]),
"登録時に、書いたビンに対応する目印を1にします。Scanではそのビンを順に訪ね、前段の表から親を求めます。図では1～8です。ビン1は片端だけなので、目印はあっても親は0です。次のHBFの初期化でも、前回触れたビンの入力と親だけを元に戻して目印を消します。",
flow(("索引","入力列を1周","全域を調べる","395.25 µs"),("索引＋Sparse16","入力列を1周","目印をたどる","70.92 µs")),
"時間は式A、各チャンネル16ヒットでのCPUで初期化から発火時刻の抽出までを測った中央値です。Sparse16では前段の集約と立ち上がり処理も同じ走査にまとめます。差には目印を付けること以外の変更も含まれます。")

page("CPU・縦にまとめる","ByteLUTとByteSkip　登録しながら親を作る","0234",
"同じビン4にch0, ch1, ch2, ch3の順に来たとします。今度はヒットが来たビットを1にします。1バイトに4組を入れ、更新のたびにそのバイトを番地として使います。",
"perf_lut/cpu/trigger.hpp　ByteLUT::mark, ByteLUT::reset",
flow(("ch0","00000001","表の1番 → 0","親は0"),("ch1","00000011","表の3番 → 1","G0が立つ"),("ch2","00000111","表の7番 → 1","G0のまま"),("ch3","00001111","表の15番 → 3","G0とG1が立つ")),
"この図はByteLUTです。ch0が一番右のビットです。表は256要素です。40本を8本ずつにすると5区画でき、どれも4組の所属先がG0, G1, G2, G3の順なので同じ表を使えます。成立した親はHBF内で消えないため、前の親にORしてかまいません。",
flow(("ByteSkip","窓は5ビンか","5バイトとも0か","ともに満たせば省略"),("省略する場合","ch0の窓1～5","全てに1を書込","前段表は引かない"),("通常の場合","ch1の窓3～7","重なる場所あり","5ビンとも表引き")),
"ByteSkipは同じ8チャンネル区画の5バイトを先に見ます。すべて0なら、そこへ片端を1本加えてもペアはできません。窓全体を書き込んで終了します。1バイトでも値がある場合や、窓が先頭で切れた場合には通常の手順を使います。",
"次に消す場所も覚える　　各窓の先頭位置をdirtyに残します。次のHBFでは記録した範囲だけを消します。最終LUTを引くのは親が出そろってからです。途中で発火を確定すると、後から来る別の親で条件が変わる式を扱えません。")

page("CPU・横にまとめる","CとC_onepass　時間を1本の整数にする","12345",
"図02の1行をそのまま一つの整数に入れると考えてください。実物の1ワードには64ビンが入ります。左端と右端を一度に重ね、同じ親に属する組の結果をORします。",
"verification/subtr/time-axis.h　TimeAxis　｜　perf_lut/cpu/main.cpp　decode",
grid("1ビットが1ビン。演算は行ごとに行う",[("ch0","0111110000"),("ch1","0001111100"),("両端のAND","0001110000"),("親G1","0000111000"),("G0 AND G1","0000110000")]),
"式Aは、G0とG1のAND、G2とG3のAND、二つの結果のORです。設定時に決めた演算を各ワードで行います。ビンごとに親を抜き出して番地を作る必要がありません。64ビンを一括で計算しても、最後には発火したビットの位置だけを時刻に戻します。",
flow(("C","chごとに探す","窓の各ビンにOR","64ビンを一括判定"),("C_onepass","1件ずつ読む","窓のマスクをOR","同じ一括判定"),("境界の例","ビン63が中心","61～63をOR","64～65をOR")),
"『横に並べた』だけでは、窓もまとめて書くとは限りません。元のCは5ビンの登録を5回に分けます。C_onepassでは、1を並べた窓の形を先に作ります。61～65のように境界をまたぐときだけ2ワードに分けます。",
"各チャンネル16ヒットで、全体は84.96から41.50 µs/HBFへ短くなりました。最後の式は共通です。入力列の再走査と窓の登録を一緒に変えた比較です。")

page("CPU・横にまとめる","WordLUT　相手が来た瞬間に重なりを拾う","0234",
"時間方向に64ビンを詰める点はCと同じです。ByteLUTと同じく、登録の途中で親も更新します。では、前段の表の代わりに何を読むのでしょうか。",
"perf_lut/cpu/trigger.hpp　WordLUT::mark, update, reset",
flow(("ch0 が来る","ch0に窓を置く","ch1は未登録","ここで戻る"),("ch1 が来る","ch1に窓を置く","ch0は登録済み","新しい窓とAND"),("重なりあり","ビン3, 4, 5","親G0にOR","目印を付ける")),
"入力を64ビンごとに区切り、その区間で今のHBFにどのチャンネルが来たかをpresentに記録します。ch0の相手はch1、ch1の相手はch0です。チャンネル番号の最下位ビットを反転すると相手が分かります。",
grid("ch1の新しい窓と、既に蓄えたch0を比較",[("蓄積 ch0","0111110000"),("今回 ch1","0001111100"),("ANDの1を列挙","0001110000"),("組1も登録後の親","0001332000")]),
"ch1が先に来ても、後から来たch0が同じ重なりを見つけます。片側が複数回来た場合は、今回の窓と反対側の累積値だけを照合します。もう見つけたビンを再び見つけても、同じビットをORしているので親は変わりません。",
"初期化も変わります。前回の入力配列を全部消さず、presentを消します。ある区間への最初の書き込みは上書きし、2回目からORします。未登録の相手の古い値は読みません。親マスク側の初期化は09の手順です。",
"ヒットが少ないと相手がいない段階で戻れます。同じ区間に何度も来ると、そのたびに相手を調べることになります。そこを変えるのが次の一括処理です。")

page("CPU・横にまとめる","DenseLUTとRowLUT　隣に何を置くか","023",
"両方式とも全ヒットを登録した後で左右のANDを取ります。違いはメモリ上の隣人です。ここだけ4チャンネル、時間区間を3個に縮め、1マスを64ビンの整数として読みます。",
"perf_lut/cpu/trigger.hpp　DenseLUT::mark, collect　｜　RowLUT::mark, collect",
bars("DenseLUT　横に同じチャンネルの続きが並ぶ",[("ch0","*0早 0中 0遅 余白"),("ch1","*1早 1中 1遅 余白"),("ch2","*2早 2中 2遅 余白"),("ch3","*3早 3中 3遅 余白")]),
"DenseLUTはチャンネルを先に選びます。色を付けた早い区間の4本を集めると、各行の先頭を拾います。実際の1行は2,048ワードと余白1ワードです。窓が境界を越えなくても後ろのワードに0をORできるため、登録時の分岐を減らせます。",
bars("RowLUT　横に同じ時間区間の別チャンネルが並ぶ",[("早い区間","*0早 *1早 *2早 *3早"),("中間","0中 1中 2中 3中"),("遅い区間","0遅 1遅 2遅 3遅")]),
"RowLUTでは、同じ早い区間を読むときに4本が隣り合います。実物では40本を順に読み、隣り合う2本をANDします。境界をまたぐ窓だけ、もう一つの区間にも書きます。",
"実測での選び方　　16ヒットでは登録中に相手を探すWordLUTが12.58、RowLUTが18.71 µs/HBFです。512ヒットでは159.96と106.25です。RowLUTで調べる組と区間の数は20×2,048のままです。配置と書き込み方が同時に変わるので、差のすべてをキャッシュの効果にはできません。")

page("CPU・共通の出口","親がそろったら、空白をどう飛ばすか","045",
"ByteLUT, ByteSkip, WordLUT, DenseLUT, RowLUTが共有している出口です。入力が来たビンと、左右がそろって親が立ったビンを分けて管理します。",
"perf_lut/cpu/trigger.hpp　Parents::add, visit, finish, reset",
flow(("登録","親のビットをOR","activeに印","blocksに印"),("検索","blocksを読む","有効な64ビンへ","activeの1を列挙"),("初期化","同じ順で訪問","該当の親を消す","印を消す")),
"activeは64ビンを1ワードで表します。blocksは、このactiveのどのワードに中身があるかを64ワードずつまとめた目次です。上の目次から順に1の位置をたどると、親の立ったビンが時刻順に出てきます。",
grid("点のあるビンだけ最終表を引く。空白の先頭も残す",[("親の番地","0001332000"),("active","0001111000"),("最終表を読む","1001111100"),("F","0000110000"),("立ち上がり","0000100000")]),
"この例で調べるのは0, 3, 4, 5, 6, 7です。空の区間0～2と7～9は、どこでも同じ表の0番を引くので、先頭だけで済みます。0番が真になる否定を含む式でも、空白に入った瞬間を見落としません。HBFのビン0自体は出力しません。",
"なぜ目印が二種類あるか　　Sparse16の目印は入力が触れたことを示します。こちらの目印は親が立ったことを示します。図02でビン1にヒットはありますが、片端だけなので、こちらのactiveには印が付きません。")

page("旧資料を読む","C1～C4　ANDを試す区間を絞る","23",
"この図だけ、1マスは複数ビンの入った区間です。左から5区間を並べます。色の濃いマスは、そこを調べる候補に残すという意味です。",
"verification/subtr/candidates.h　Candidate::candidates　｜　cuda/device.cu　collect",
bars("ある組を調べる。区間IVでは左右の時刻がずれている",[("区間","I II III IV V"),("中身","別の組 左だけ 右だけ 両方 空"),("C","*調べる *調べる *調べる *調べる *調べる"),("C1","*調べる *調べる *調べる *調べる 省く"),("C2","省く *調べる *調べる *調べる 省く"),("C3","省く *調べる 省く *調べる 省く"),("C4","省く 省く 省く *調べる 省く")]),
"C1はどの組でもよいのでヒットがある区間を残します。C2は今の組のどちらか、C3は今の組の左側、C4は今の組の両側にヒットがある区間を残します。両端のANDには左側が必ず要るので、C3で右だけの区間を捨てても安全です。",
flow(("区間IV","左はビン1","右はビン6","候補には残る"),("実際のAND","左 01000000","右 00000010","結果はすべて0")),
"同じ区間にヒットがあることと、同じビンに重なることは別です。C4にも最後のANDが必要です。CPUは候補だけを列挙できます。旧CUDA版では各区間のスレッドを起動し、その中で目印を確認するため、候補を減らしても目印を作る費用が残ります。",
"名前の注意　　C1は候補の選び方です。C_onepassの1回は入力列の走査回数です。両者は違うループを変えています。")

page("前段だけの試験","Fused16, Byte16, Byte8とNEON4","3",
"ここで時計を動かすのは、登録済みの入力から親を作る間だけです。入力2ワードのうち有効な部分は32ビットと8ビットです。どの行も同じ親への寄与を得ます。",
"perf_lut/direct/main.cpp　direct, fused, neon, zip16　｜　front_only",
flow(("Direct16","1面目を走査","2面目を走査","親に順次OR"),("Fused16","両面を同時に読む","16ビット表を3回","まとめてOR"),("Byte16","16ビット表を共有","結果を1バイト化","3回引く"),("Byte8","8ビット表を共有","有効な5バイト","5回引く")),
"Byte16の16は入力幅で、表の答えは1バイトです。Byte16_skipは二つのワードがともに未ヒットならそのビンを飛ばします。Byte8と、Mark中に親も作ったByteLUTは比較区間が違います。",
flow(("NEON4","1バイトを半分に","4ビット表を2個","結果をOR"),("skip16等","入力ブロック確認","全部空なら省く","残りを一括処理"),("zip","16ビンを並べ替え","有効な5列を抽出","同じ位置で表引き"),("zip_skip","親を計算済み","16ビンの親が0","書き戻しを省く")),
"NEONは複数の値をまとめて扱うCPUの命令です。4ビットなら表は16要素なので、1バイトずつの答えが16個入るレジスタに置けます。上位4ビットと下位4ビットは所属先が違うため、二つの表を使います。",
"skip16, skip32, skip64は入力を調べるまとまりの大きさです。zip_skipは出力を見ます。16ヒットでDirect16の138.29、NEON4_skip16の27.25 µs/HBFはこの区間だけです。全体の時間に読み替えないでください。")

page("MARQ相当・CPU","31ビンの窓をどこに書くか","123",
"ここからは装置構成を模した1,498チャンネルの例です。1 TF（タイムフレーム）は4 HBFです。左右のANDを必要とする信号と、届いただけで親を立てられる信号を分けます。",
"verification/subtr/marq/indexed.h　｜　Trigger::MarkIndexed　｜　perf_lut/marq/bench.cpp",
flow(("T0","39組の両端","各組でAND","ORしてG0"),("FTOF","70組の両端","各組でAND","ORしてG1"),("RPC","1,280本","両端判定を省く","直接G2へOR"),("最終段","G1 OR G2","G0とAND","発火を抽出")),
"Direct16-windowはFEMとチャンネルの索引から行き先を引きます。時刻ごとに32ビットの整数が並ぶので、隣の2個を64ビットの一つの値として同じ位置に印を付けられます。長さ31なら15回の2ビン処理と最後の1ビンです。先頭側で短くなった窓は通常の処理に戻ります。",
flow(("中心63","48～78が有効","31ビン","1件のヒット"),("Direct16-window","48と49を一緒に","50と51を一緒に","最後は78のみ"),("C-mask","48～63の16ビット","64～78の15ビット","2ワードへOR"),("WordLut","配線から位置計算","2ワードへOR","登録後に一括AND")),
"C-maskは索引を使い、時間方向に詰めた1～2ワードに窓を書きます。WordLutはFEMの配置を利用し、組番号と左右から配列の位置を計算します。境界を越えない場合も2番目に0をORできるよう、配列の端に1ワード余白を持ちます。",
"ここでのWordLutは全ヒットの登録後に左右を照合します。図07のWordLUTは登録のたびに相手を探しました。以下ではこの二つを入力条件で区別します。")

page("MARQ相当・CPU","WordLut, WordLut8, WordExpr","34",
"三つの実装で窓の登録は共通です。変える場所は、複数の組を親へまとめるところと、親から最終結果を作るところです。",
"perf_lut/marq/bench.cpp　WordLut::collect, decide",
flow(("WordLut","128ビンを1本","親を集約","表から判定"),("WordLut8","128ビンを8本","親を集約","表から判定"),("WordExpr","128ビンを1本","親を集約","固定式を演算")),
"WordLut8の8は、組を順番に調べるループの中で、部分結果を同時にいくつ持つかです。各ベクトルには128ビン入ります。最終表はWordLutもWordLut8も3親を入力とする8要素です。",
bars("WordLut　128ビンを16バイトに分け、同じ位置を拾う",[("バイト","0 1 2 … 15"),("1回目","*t0 *t8 *t16 … *t120"),("2回目","*t1 *t9 *t17 … *t121"),("8回目","*t7 *t15 *t23 … *t127")]),
"例えば1回目は各バイトの最下位のビットを取ります。三つの親から1, 2, 4の重みで16個の番地を作り、NEONのTBL命令で16件を一緒に参照します。結果を元のビット位置に戻します。この操作を8回繰り返すと128ビン分の判定です。",
"WordExprは、親のビット列に対してG0 AND (G1 OR G2)をそのまま計算します。比較相手は集約幅が同じWordLutです。時刻列を返すまでの中央値はWordLutが883.88、WordExprが853.52 µs/TFでした。各入力で差を取った中央値は27.37 µs/TFです。表の参照だけでなく番地の組み立てと結果を戻す時間も含みます。")

page("CUDA・登録と集約","axisとtwo_lut　1本の軸を選ぶ","234",
"GPUでは1件のヒットを1本のスレッドが受け持ちます。ヒットが同じ場所に重なるとき、別のスレッドが書いたビットを消さないように、読んでORして戻す一連の処理をatomicOrで行います。1件のヒットが何回の更新を要するかを数えます。",
"cuda/device.cu　mark, collect, pairs　｜　gpu/gpu.cu　votePacked　｜　marq_gpu/compare.cu",
flow(("時間軸 axis","1本の32ビン","左右をワードAND","親を横に保持"),("2段 two_lut","1ビンの32本","8ビットずつ表引き","寄与をOR"),("旧 packed","1ビンの32本","隣接ビットをAND","寄与をOR")),
"旧資料の16組共有は32ビットに16組を詰めるという意味です。packedでは1ビットずらして隣同士をANDします。two_lutは同じ向きに詰めても、4組ずつ256要素の表を引きます。式Aでは40本を8本ずつ5回です。",
bars("中心が31の窓。1マスは図に記した連続ビン",[("範囲","0～15 16～31 32～46 47～63"),("ヒット","空 *16ビン *15ビン 空"),("axis","空 *ORを1回 *ORを1回 空"),("two_lut","空 *ORを16回 *ORを15回 空")]),
"MARQ相当ではT0とFTOFの両端218本を、1ビンあたり7ワードに格納します。前段の表は各ワード4回、計28回引きます。組0～38はT0、組39～108はFTOFへORします。RPCは両方式とも時間方向に直接ORします。",
"Graphを使わず、転送を除いて工程別に測ると、集約と判定はaxisが35.840、two_lutが33.792 µs/TFでした。ところがMarkは31.744と191.488 µs/TFです。1件ずつ窓を書いたときの差が、判定で得た短縮を上回ります。これは表引き1回の所要時間の比較ではありません。")

page("CUDA・発火時刻の抽出","baselineとballot　時刻順に詰める","345",
"親の値から最終表を引いても、まだ各ビンの答えがあるだけです。次の仕事は、0から1への変化だけを集め、短い時刻列を作ることです。",
"cuda/device.cu　scanGPU　｜　perf_lut/gpu/gpu.cu　voteWords, compactWords",
flow(("baseline","親をビン別に展開","隣と比べ印を付ける","全ビンの累積和"),("ballot","各ビンで表引き","32回答を1ワードに","ワードで比較")),
"baselineは1ビンずつ立ち上がりの印を持ち、前に印がいくつあるかを全ビンで求めます。ballotを使う時間軸方式では、各親の同じ時刻にあるビットを一つずつ抜き、最終表の番地を作ります。ballotは一緒に実行する32スレッドの答えを1ビットずつ集める命令です。131,072ビンの判定が4,096ワードになります。",
grid("図02の発火をビット列で取り出す",[("今回 F","0000110000"),("直前の F","1000011000"),("今回1かつ直前0","0000100000")]),
"直前の列の先頭は意図的に1です。HBFの先頭を発火に数えないためです。次のワードでは前のワードの最終ビットを引き継ぎます。境界を越えて1が続いても二重に数えません。",
bars("別の例　各担当の書き込み開始位置を先に決める",[("担当順","A B C D"),("発火数","*2 0 *1 *2"),("自分より前の合計","0 2 2 3"),("時刻列の添字","*0と1 なし *2 *3と4")]),
"1スレッドの担当は連続する4ワード、つまり128ビンです。自分より前の件数だけを合計すると、例のCは添字2から書けます。各担当が早い時刻から書けば、どの担当が先に終了しても時刻順です。MARQ相当では4 HBFの列を最後に順につなぎます。")

page("CUDA・起動と転送","packetとGraph　何をまとめるか","056",
"計算を終えたGPUから、CPUへ時刻列を戻します。時刻がいくつあるかは計算が終わるまで分かりません。ここで何回待つかが変わります。",
"perf_lut/gpu/gpu.cu　receive, runGPU　｜　marq_gpu/compare.cu　execute, receive",
flow(("ballot","件数を受信","待って長さを決定","時刻列を受信"),("packet","件数と先頭15件分","64 Bを受信","不足時のみ追加"),("MARQの例","件数と8191件分","32 KiBを受信","不足時のみ追加")),
"件数も時刻も1個4バイトです。図02なら、件数1と時刻4を合わせて8バイトです。packetは64バイトを受け取り、使うのは先頭の8バイトだけです。多めに送る代わりに待ちを1回にします。16件以上なら続きも受け取ります。",
flow(("通常起動","初期化を指示","各計算を順に指示","結果を受信"),("Graph準備","一連の指示を記録","実行用に準備","計測の外"),("Graph使用時","新しい入力を転送","登録した手順を再生","結果を受信")),
"CUDA Graphが再利用するのは計算の手順です。ヒットも判定結果も毎回新しくなります。今回のGraphに含めたのは初期化から時刻抽出までで、入力と結果の転送はその外です。",
"40チャンネルでの呼び名　　時間軸方式のpacketにGraphを付けるとgraphです。前段にも表を使うtwo_lutに付けるとtwo_lut_graphです。各16ヒット、1発火での転送込み時間は18.795と18.865 µs/HBFです。",
"MARQ相当では4,763～4,956発火です。初回32 KiBなら全例で1回です。Graphを使った転送込み時間は時間軸が167.04、2段LUTが328.59 µs/TFでした。受信の工夫をそろえても、図14の窓の更新の差が残ります。")

page("引き比べる","コードに戻るときの早見図","0123456",
"横に同じ仕事を並べました。『いつ親を作るか』『何を1ワードにするか』『最後に表を使うか』の三つに注目すると、似た名前でも区別できます。",
"計測記録　｜　logicfilter-metal 306991b 内の perf_lut 以下。前冊の比較表と同じデータ",
flow(("CPU 40本","登録する単位","親を作る時点","最終判定"),("Direct16","各ビンの各入力","登録後に前段LUT","LUT"),("ByteSkip","各ビンの1バイト","登録中に前段LUT","LUT"),("C_onepass","64ビンのマスク","登録後にAND","ビット演算"),("WordLUT","64ビンのマスク","登録中にAND","LUT"),("RowLUT","64ビンのマスク","登録後にAND","LUT")),
"最初は図02のビン4だけを追ってください。Direct16は入力を全部積んだあと、空の組も含めて表を引きます。ByteSkipはch3が来た時点で、親の番地が3になります。WordLUTは同じタイミングで、重なった時刻を横方向に拾って3にします。",
flow(("MARQ CPU","WordLut","親を作った後","表か固定式か"),("CUDA","axis と two_lut","窓を登録する時点","横か縦か"),("GPUの出口","ballot と packet","時刻を返すとき","集約と受信"),("起動","Graph","次の入力が来たら","指示の再利用")),
"同じ最終LUTを残す場合でも、その前に行うANDやORは横方向に並列化できます。さらに、窓を登録するときにも同じ並べ方が効きます。ここがC方式の考え方をLUT方式にも持ち込める場所です。",
"数字の読み方　　式Aは101入力、MARQ相当は50入力を各3回処理した中央値です。CPUはApple M1 Proの1スレッド、CUDAはRyzen 7 5800XとRTX 3070 Tiです。模擬入力であり、機種、処理単位、計時範囲の違う表どうしで倍率は求めていません。")

stages=['初期化','行き先','窓を登録','親を作る','式を判定','時刻抽出','受信']
def tex(x):
    return x.replace('_',r'\_').replace('µs',r'$\mu\mathrm{s}$').replace('→',r'$\to$').replace('～',r'〜').replace('×',r'$\times$')
def box(x,y,width,height,txt,bg='ice',fg='ink',size=r'\small'):
    content=tex(txt)
    return (r'\path[fill='+bg+r',rounded corners=1.1pt] ('+f'{x:.3f},{y:.3f}'+') rectangle ('+f'{x+width:.3f},{y+height:.3f}'+');\n'
            +r'\node[text='+fg+r',font={\sffamily '+size+r'},inner sep=0pt] at ('+f'{x+width/2:.3f},{y+height/2:.3f}'+') {'+content+'};\n')
def picture(code):
    return r'''\par\smallskip\noindent\resizebox{\linewidth}{!}{%
\begin{tikzpicture}[x=1mm,y=-1mm]
'''+code+r'''\end{tikzpicture}%
}\par\smallskip
'''
def ribbon(focus):
    code='';ht='<div class="stage" aria-label="処理の流れ">'
    for i,txt in enumerate(stages):
        hit=str(i) in focus
        code+=box(i*23,0,22,7,txt,'teal' if hit else 'ice','white' if hit else 'ink',r'\footnotesize\bfseries')
        ht+='<span class="'+('hit' if hit else '')+'">'+txt+'</span>'
    return picture(code),ht+'</div>'
def draw(block):
    if isinstance(block,str):
        return tex(block)+'\n\n','<p>'+h(block)+'</p>'
    kind,args=block
    code='';cap=''
    if kind=='flow':
        frag='<div class="flows">'
        for i,row in enumerate(args):
            y=i*9
            code+=box(0,y,32,8,row[0],'ink','white',r'\footnotesize\bfseries')
            frag+='<div class="flow"><b>'+h(row[0])+'</b>'
            for k,v in enumerate(row[1:]):
                x=33+k*44
                code+=box(x,y,39,8,v,'mint' if k==2 else 'ice','ink',r'\footnotesize')
                if k<2:
                    code+=r'\draw[->,color=teal,thick] ('+str(x+39.3)+','+str(y+4)+') -- ('+str(x+43.7)+','+str(y+4)+');\n'
                frag+='<span>'+h(v)+'</span>'
            frag+='</div>'
        frag+='</div>'
    else:
        caption,rows=args
        if kind=='grid':
            rows=[('ビン',list('0123456789'))]+[(name,list(bits)) for name,bits in rows]
        else:rows=[(name,bits.split()) for name,bits in rows]
        count=len(rows[0][1])
        cap=r'\par\smallskip{\small\bfseries '+tex(caption)+r'}\par\nopagebreak'+'\n'
        frag='<div class="memory"><strong>'+h(caption)+'</strong><div class="scroll"><table>'
        for i,(key,cols) in enumerate(rows):
            assert len(cols)==count
            code+=box(0,i*7.5,37,6.9,key,'ink','white',r'\footnotesize')
            frag+='<tr><th>'+h(key)+'</th>'
            for j,txt in enumerate(cols):
                on=(kind=='grid' and i>0 and txt!='0') or txt.startswith('*')
                bg='teal' if on else 'ice'
                if kind=='grid' and i>0 and txt=='3':bg='navy'
                if kind=='grid' and i==0: bg='mint'
                code+=box(38+122*j/count,i*7.5,122/count-.6,6.9,txt.lstrip('*'),bg,'white' if on else 'ink',r'\footnotesize')
                frag+='<td class="'+bg+'">'+h(txt.lstrip('*'))+'</td>'
            frag+='</tr>'
        frag+='</table></div></div>'
    return cap+picture(code),frag
preamble=r'''% !TEX TS-program = XeLaTeX
% !TEX encoding = UTF-8 Unicode
\ifdefined\XeTeXversion%
  \documentclass[a4paper,xelatex,ja=standard]{bxjsarticle}
  \setCJKmonofont{HaranoAjiGothic-Medium.otf}
\else
  \documentclass[a4paper,dvipdfmx]{jsarticle}
\fi
\usepackage{amsmath,tikz,url}
\definecolor{ink}{HTML}{1B324C}
\definecolor{navy}{HTML}{285695}
\definecolor{ice}{HTML}{EDF2F6}
\definecolor{mint}{HTML}{DAEFEA}
\definecolor{teal}{HTML}{00685F}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0.37em}
\raggedbottom%
\begin{document}
'''
book=preamble
nav=[];body=[]
for idx,(group,title,focus,question,src,blocks) in enumerate(pages,1):
    no=f'{idx:02}'
    nav.append(f'<a href="#s{no}"><span>{no}</span>{h(title)}</a>')
    if idx>1:book+='\\clearpage\n'
    book+=r'{\small\bfseries\color{teal}LogicFilter の実装を追う\quad / \quad 図'+no+r'\qquad '+tex(group)+r'}\par'+'\n'
    book+=r'{\Large\bfseries\color{ink}'+tex(title)+r'}\par'+'\n'
    ht=f'<article id="s{no}"><div class="eyebrow">図 {no}　 /　 {h(group)}</div><h2>{h(title)}</h2>'
    t,f=ribbon(focus)
    book+=t+tex(question)+'\n\n';ht+=f+'<p class="lead">'+h(question)+'</p>'
    for b in blocks:
        t,f=draw(b);book+=t;ht+=f
    if idx==2:ht+=r'''
<div class="demo">
<div class="eyebrow">手を動かす　 /　 同じ入力を4方式で追う</div>
<h3>何件目で親が決まる？</h3>
<p>「初期化」を押し、左から順に4件を追加してください。入力バイトは4本を詰めた十進値です。最後に更新した範囲に下線を付けます。</p>
<div class="buttons" role="group" aria-label="登録済みのヒット数">
<button type="button" data-n="0">初期化</button>
<button type="button" data-n="1">1　ch0</button>
<button type="button" data-n="2">2　ch1</button>
<button type="button" data-n="3">3　ch2</button>
<button type="button" data-n="4">4　ch3</button>
</div>
<strong>全ビン　｜　ByteLUT</strong><div class="scroll"><table id="trace"></table></div>
<div id="note" aria-live="polite"></div>
<p>上の表の下2行は途中の状態で判定したらどうなるかを示す検算です。実装では全件を登録してから発火を決めます。図05でバイトの内訳を確認できます。</p>
<strong>ビン4だけを取り出す　｜　登録直後のメモリ</strong>
<div class="scroll"><table id="parallel"></table></div>
<p>「未集約」は後のScanで計算する場所です。4件目で、どの経路も最終的に親の番地3を得ます。WordLUTとRowLUTはこのビンを64ビットの一部として保持します。</p>
<noscript>下の図05と上の完成例はスクリプトなしでも読めます。</noscript>
</div>
'''
    book+=r'\par\smallskip\hrule\smallskip{\footnotesize\color{ink}'+tex(src)+r'}\par'+'\n'
    ht+='<footer>'+h(src)+'</footer></article>'
    body.append(ht)
book+=r'\end{document}'+'\n'
(out/'implementation.tex').write_text(book)
template=r'''
<!doctype html><html lang="ja"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>LogicFilter の実装を追う　4ヒットから1件の発火まで</title>
<style>
*{box-sizing:border-box}html{scroll-padding-top:18px}body{margin:0;background:#f3f5f7;color:#192f46;font:16px/1.85 -apple-system,BlinkMacSystemFont,"Hiragino Kaku Gothic ProN",sans-serif}
main{max-width:1220px;display:grid;grid-template-columns:285px minmax(0,1fr);gap:32px;margin:auto;padding:22px}
aside{position:sticky;top:14px;align-self:start;max-height:96vh;overflow:auto;padding:12px 0}nav{display:grid;gap:4px}nav a,.top{color:inherit;text-decoration:none;display:flex;gap:8px;font-size:13px;line-height:1.5;padding:7px 9px;border-radius:5px}nav span{color:#007368;font-weight:bold;font-variant-numeric:tabular-nums}a:hover,a:focus-visible,nav a.current{background:#d9ede9}aside strong{font-size:13px;letter-spacing:.15em;color:#00685f;padding:8px}
header,article{padding:clamp(18px,4vw,46px);background:white;border:1px solid #e2e9ee;border-radius:12px;margin-bottom:22px}
header{background:#162f49;color:white}header p{margin-bottom:0;color:#e0edf9}h1,h2,h3{line-height:1.47;margin:.4em 0 .7em;letter-spacing:.02em}h1{font-size:clamp(23px,3.2vw,36px)}h2{font-size:clamp(21px,2.5vw,28px)}
.eyebrow{font-size:13px;letter-spacing:.095em;font-weight:bold;color:#00685f}header .eyebrow{color:#8ae1d0}.lead{font-weight:500;font-size:1.045em}p{margin:1.15em 0}
.stage{display:grid;grid-template-columns:repeat(7,1fr);gap:3px}.stage span{background:#edf2f6;padding:7px 0;text-align:center;font-size:13px;color:#465d70;border-radius:4px;font-weight:bold}.stage .hit,.teal,.buttons button[aria-pressed=true]{background:#00685f;color:white}
.flows,.memory{margin:24px 0}.flow{display:grid;grid-template-columns:1fr repeat(3,minmax(0,1.32fr));gap:16px;text-align:center;align-items:stretch;margin:5px 0;font-size:14px;line-height:1.45}.flow>*{border-radius:4px;padding:11px 2px;display:flex;align-items:center;justify-content:center;position:relative;overflow-wrap:anywhere}
.flow b,th{background:#193550;color:white;font-weight:600}.flow span,.ice{background:#edf2f6}.flow span:last-child,.mint{background:#daf0eb}.flow span+span:before{position:absolute;content:'→';width:16px;left:-16px;color:#00685f}
.memory strong{font-size:14px}.scroll{overflow:auto;margin-top:6px}table{border-spacing:3px;width:100%;table-layout:fixed;min-width:505px}td,th{padding:6px 0;line-height:1.5;border-radius:3px;font-size:14px;font-variant-numeric:tabular-nums;text-align:center}th{width:21%}.navy{background:#285695;color:white}
footer{font:12px/1.7 ui-monospace,monospace;overflow-wrap:anywhere;color:#51667a;padding-top:16px;border-top:1px solid #dfe6ec}
.demo{border:1px solid #9ecdc5;border-radius:8px;padding:18px;background:#f7fcfb;margin-bottom:24px}.demo p{font-size:14px}.buttons{display:flex;flex-wrap:wrap;gap:6px}button{font:inherit;background:white;color:inherit;border-radius:6px;border:1px solid #96b4bc;font-size:14px;cursor:pointer;padding:6px 13px}.buttons{margin-bottom:14px}#parallel td{padding:7px 4px}#parallel td:last-child{width:18%}.new{box-shadow:inset 0 -4px #ef9d39}#note{font-weight:bold;color:#005c54;margin-top:8px}.top{font-weight:600}
@media(max-width:960px){main{display:block;max-width:870px;padding:12px}aside{position:static;max-height:none;padding-top:0}nav{grid-template-columns:1fr 1fr}nav a{font-size:12px;padding:3px 5px}}
#openmenu{display:none} @media(max-width:620px){.stage span{font-size:11px;line-height:1.35}.flow{gap:11px;font-size:11px}.flow span+span:before{left:-11px;width:11px}.demo{padding:9px}nav{display:none}aside.open nav{display:block}aside strong{display:none}aside .top{display:inline-flex}#openmenu{display:inline-block;float:right}aside{overflow:visible}nav{clear:both}table{min-width:420px}td,th{font-size:12px}}
@media print{main{display:block;padding:0}aside,.demo{display:none}header,article{border:none;padding:0;background:white;color:black}header p,header .eyebrow{color:black}article{break-before:page;font-size:10pt}body{background:white}*{print-color-adjust:exact}}
</style></head>
<body><main><aside id="index"><a class="top" href="#s01">LogicFilter　実装図解</a><button id="openmenu" type="button" aria-controls="toc" aria-expanded="false">図を選ぶ</button><strong>工程から探す</strong><nav id="toc">NAVGOES</nav></aside>
<div><header><div class="eyebrow">LogicFilter　 /　 方式別の図解</div>
<h1>4ヒットから1件の発火まで</h1>
<p>緑の帯は、その図で注目する工程です。最初は図02で入力を1件ずつ進めてください。次に図03, 05, 07を比べると、同じ親マスクがいつ、どうやってできるかを追えます。</p></header>
BODYGOES</div></main>
<script>
function simulate(n){
  const centers=[3,5,4,6], a=Array(10).fill(0), m=Array(10).fill(0);
  const first=Array.from({length:256},(_,x)=>[0,1,2,3].reduce((v,j)=>v|(((x>>(2*j))&3)===3?1<<j:0),0));
  for(let ch=0;ch<n;ch++)for(let t=centers[ch]-2;t<=centers[ch]+2;t++){
    a[t]|=1<<ch;
    m[t]|=first[a[t]];
  }
  const f=m.map(v=>Number((v&3)===3||(v&12)===12)),e=f.map((x,t)=>Number(t>0&&x&&!f[t-1]));
  return {a,m,f,e,center:centers[n-1]};
}
function draw(n){
 const {a,m,f,e,center}=simulate(n);
 const row=(label,v,mark=false)=>'<tr><th>'+label+'</th>'+v.map((x,t)=>'<td class="'+(x?'teal':'ice')+(mark&&Math.abs(center-t)<=2?' new':'')+'">'+x+'</td>').join('')+'</tr>';
 document.getElementById('trace').innerHTML=row('ビン',Array.from({length:10},(_,i)=>String(i)))+row('入力バイト',a,true)+row('親の番地',m)+row('仮の判定',f)+row('仮の発火',e);
 const vals=Array.from({length:4},(_,i)=>(a[4]>>i)&1).join(' ');
 const lines=[['方式','保持する値','今の処理','親の番地'],
 ['Direct16','0x'+(65535-a[4]).toString(16).toUpperCase(),n?'該当ビットを消す':'1で初期化','未集約'],
 ['ByteSkip','10進で '+a[4],n<1?'0で初期化':n===1?'表引きを省く':'表の'+a[4]+'番をOR',m[4]],
 ['WordLUT',vals,n<1?'印を消す':n%2?'相手なし':'相手とAND',m[4]],
 ['RowLUT',vals,n?'窓のみ登録':'0で初期化','未集約']];
 document.getElementById('parallel').innerHTML=lines.map(([l,...xs],i)=>'<tr><th>'+l+'</th>'+xs.map((x,k)=>'<td class="'+(!i?'mint':k===2&&typeof x==='number'?'teal':'ice')+'">'+x+'</td>').join('')+'</tr>').join('');
 document.getElementById('note').textContent=['全ビンが空です。','ch0だけでは両端がそろいません。','ビン3～5で組0がそろい、親の番地が1になります。','ビン4の入力値は7です。ch2に相手がいないので親の番地は1のままです。','ビン4と5で親の番地は3です。時刻列に残るのは4だけです。'][n];
 document.querySelectorAll('[data-n]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.n===n)));
}
document.querySelectorAll('[data-n]').forEach(b=>b.onclick=()=>draw(+b.dataset.n));draw(4);
const menu=document.getElementById('openmenu');
function toggleMenu(b){document.getElementById('index').classList.toggle('open',b);menu.setAttribute('aria-expanded',String(b))}
menu.onclick=()=>toggleMenu(menu.getAttribute('aria-expanded')!=='true');
document.querySelectorAll('nav a').forEach(a=>a.onclick=()=>toggleMenu(false));
if('IntersectionObserver' in window){
 const o=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting)document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('current',a.hash==='#'+e.target.id))}),{rootMargin:'-5% 0px -70% 0px'});
 document.querySelectorAll('article').forEach(a=>o.observe(a));
}
</script></body></html>
'''
(out/'implementation.html').write_text(template.replace('NAVGOES', '\n'.join(nav)).replace('BODYGOES','\n'.join(body)))
