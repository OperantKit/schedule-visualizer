# 図の読み方

:gb: [English](../en/reading-the-figure.md)

| スケジュール | 時間軸での表示 |
|---|---|
| `FI t`、`FT t` | t、2t、3t、… に印 |
| `VI t`、`VT t` | 平均 t の contingency-py の `VI`・`VT` が強化子を出す時刻に印 (Fleshler–Hoffman の間隔。`seed` で固定されます) |
| `RI t`、`RT t` | 平均 t の contingency-py の `RI`・`RT` が強化子を出す時刻に印 (`seed` で固定されます) |
| `FR n`、`VR n`、`RR n`、`CRF` | 注記 (`rf_after_response_n=n`)。強化子が反応に依存するため |
| `EXT` | 「強化なし」の注記 |
| `Conc(...)`、`Mult(...)`、`Chain(...)`、`Tand(...)`、`Alt(...)`、`Mix(...)`、`Conj(...)` | 成分ごとに 1 本のレーン |

文字列は contingency-dsl-py で読むので、contingency-dsl の書き方で書きます。時間の単位は `s`、`ms`、`min` で、空白やハイフンは有っても無くても構いません (`FI 30s`、`FI30s`、`FI 30-s`、`VI 2min`)。切り替え遅延・切替比率 (`COD=2s`、`FRCO=2`) は受け付け、レーンは変わりません。スケジュールと組み合わせの名前は大文字と小文字を区別します (`FI`、`Conc`)。それ以外は `ScheduleParseError` になります。

## 印が前提にしていること

- **シミュレーションではありません。** 被験体も反応もありません。FI の印は、強化子が利用可能になった瞬間に受け取られたとみなした時刻です。実際のセッションでは強化子の提示の後に次の間隔が始まるので、実際の時刻はこれより遅れます。反応と提示された強化子を見るには、contingency-py と [experiment-io](https://github.com/OperantKit/experiment-io) の仮想被験体、または [operantkit-cli](https://github.com/OperantKit/operantkit-cli) でスケジュールを走らせてください。
- **VI・VT・RI・RT の印は格子の上に乗ります。** 同じ seed の contingency-py のスケジュールを `time_step_s` (既定 0.1 秒) ごとに進め、VI・RI には毎回 1 反応、VT・RT には反応なしを当てたときに強化子が出た時刻です。つまり印は、強化子が利用可能になった瞬間以後の最初の刻みです。確率的な成分には左から順に `seed`、`seed + 1`、… を渡します (contingency-py の `from_dsl` が `@algorithm(seed=…)` に対して行う割り当てと同じ)。実際のセッションでは反応が毎回の刻みより遅れるので、強化子とその後の間隔はこれより遅れます。
- **`Mult`、`Chain`、`Tand`、`Alt`、`Mix`、`Conj` のレーンは、順序も組み合わせの条件も表しません。** どの成分も全区間にわたって並べており、成分が提示される順や組み合わさり方にはなっていません。
- **描けるのは contingency-dsl の書き方の一部だけです。** 制限時間 (`LH`)、DRL・DRH・DRO、累進比率 (`PR`)、二次スケジュール、試行型・嫌悪制御のスケジュール、複数の段階からなる実験計画は、contingency-dsl-py では読めますが、描けないと書かれた `ScheduleParseError` になります。注釈 (`@reinforcer(...)`) は拒否されます。`RR n` は平均比率 n として読みます。比率の値が整数でないもの (schedule-writer が書く確率の形 `RR 0.2` など) はエラーとして拒否されます。

## 参考文献

Fleshler, M., & Hoffman, H. S. (1962). A progression for generating variable-interval schedules. *Journal of the Experimental Analysis of Behavior, 5*(4), 529–530. https://doi.org/10.1901/jeab.1962.5-529
