# LogicFilter の CPU 7方式を読む

[行番号付きの読解ガイド](index.html) をブラウザで開くと、付録の4ヒットの例に沿って処理を追える。
最初に [Test::run](source/perf_lut/cpu/main.cpp) の63〜115行を見ると、各方式の初期化、登録、判定が対応する。

| 読む順 | 測定コードの変数 | 実装を開く | 注目する箇所 |
|---|---|---|---|
| 1. Direct16 | direct | [Trigger.cxx](source/nestdaq-user-impl/LogicFilter/Trigger.cxx) → [PackedSubTR.h](source/nestdaq-user-impl/LogicFilter/PackedSubTR.h) | MarkImpl の606行でビットを下ろし、directLookup で親を得る |
| 2. D16_index | indexed | [Trigger.cxx](source/nestdaq-user-impl/LogicFilter/Trigger.cxx) 391〜418行 → [MarkIndex.h](source/nestdaq-user-impl/LogicFilter/MarkIndex.h) 15〜26行 | 入力を1回走査し、FEMとチャンネル番号から書き込み先を引く |
| 3. Sparse16_index | sparse | [Trigger.cxx](source/nestdaq-user-impl/LogicFilter/Trigger.cxx) 432〜436行 → 79〜87行 → 676〜712行 → 219〜232行 | fTouched で入力窓のビンを記録し、Scan と次の Reset に使う |
| 4. ByteSkip | skip | [trigger.hpp](source/perf_lut/cpu/trigger.hpp) 59〜95行 | ByteLUT の SkipEmpty が真のときに省く処理 |
| 5. C_onepass | fast | [main.cpp](source/perf_lut/cpu/main.cpp) 87〜92行 → [candidates.h](source/verification/subtr/candidates.h) → [time-axis.h](source/verification/subtr/time-axis.h) → [expression.h](source/verification/subtr/expression.h) | collect の Dense 経路と、finish で式の演算列を実行する箇所 |
| 6. WordLUT | word | [trigger.hpp](source/perf_lut/cpu/trigger.hpp) 99〜124行 | update で相手の時間列とANDする箇所 |
| 7. RowLUT | rows | [trigger.hpp](source/perf_lut/cpu/trigger.hpp) 160〜184行 | collect で40チャンネルを1行ずつ読む箇所 |

最初の3方式は [main.cpp](source/perf_lut/cpu/main.cpp) の48〜49行でモードを選び、57〜58行で後ろの2方式に索引を設定する。
[足跡の比較図](index.html#footprints) では、Sparse16_index が前段LUTを引く8ビンと、ByteSkip が親マスクを読む4ビンを比べられる。

ByteSkip, WordLUT, RowLUT は同じ [Parents](source/perf_lut/cpu/trigger.hpp) の14〜55行で親マスクを記録し、最終LUTを引く。
付録での測定条件と処理時間は [実験設定](../../../src/subfiles/10-5-lut-7-experiment.tex) と [CPUの比較](../../../src/subfiles/10-5-lut-8-cpu.tex) を参照。

## 4ヒットで動作を確かめる

Apple Silicon と clang++ がある環境で、このフォルダから `sh run.sh` を実行する。
時間方向の実装と同じヘッダにNEON用のコードがあり、コンパイルには `arm_neon.h` が必要になる。
別リポジトリのチェックアウトは不要。生成物は一時ディレクトリに置き、終了時に削除する。

[run.sh](run.sh) は測定用 main の直前までを一時ヘッダに取り込み、[demo.cpp](demo.cpp) を入口にする。
元の Test::run が全10方式を参照実装と照合し、デモでは対象の7方式について先頭10ビンの親マスクを表示する。
各行は `0 0 0 1 3 3 2 0 0 0` となり、発火はビン4の1回。続けて空のHBFも検査する。
このデモは動作確認用で、処理時間の比較には使わない。

## ソースの出典

`source/` 以下は、元の測定用 main.cpp とコンパイルに必要なファイル、およびライセンスを変更せずに収録した。
比較対象の他の方式も同じファイル内にある。読解ガイドでは該当する行だけを抜粋し、字下げを調整した。

| 収録先 | 元リポジトリ | 照合したコミット |
|---|---|---|
| source/perf_lut/cpu | logicfilter-metal | `306991b1a1a1f140ac1adfc3d085dd20a17924a5` |
| source/verification/subtr | logicfilter-bugfix | `b941ce0a4df07411615888a9f18149ddccd39e10` |
| source/nestdaq-user-impl | nestdaq-user-impl | `a273ddb4e408c0d9f67c7f535ea34f9408f9cf40` |

nestdaq-user-impl の [MIT License](source/nestdaq-user-impl/LICENSE) を同梱した。
