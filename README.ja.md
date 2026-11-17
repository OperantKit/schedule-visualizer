# schedule-visualizer

:gb: [English README](README.md)

schedule-visualizer は、`Conc(FI 30s, VI 60s)` のようなスケジュールの式から、各成分がいつ強化子を利用可能にするかを時間軸の図にします。実験の設計やスケジュールの授業に使うもので、何も走らせる前に強化の利用可能になる間隔を目で確かめられます。[OperantKit](https://github.com/OperantKit) の中では、[schedule-writer](https://github.com/OperantKit/schedule-writer) が組み立て [contingency-py](https://github.com/OperantKit/contingency-py) が実行する式を、前もって見せる役目を持ちます。

- **文字列から図まで 2 回の呼び出し。** 成分ごとに 1 本のレーンです。
- **作り話の時刻を置かない。** 比率スケジュールは反応に依存するので、時間軸に置かずに注記で示します。
- **同じ `seed` なら毎回同じ図。**

## インストール

Python 3.11 以上。schedule-visualizer はまだ PyPI に公開されていません。スケジュールの文字列は [contingency-dsl-py](https://github.com/OperantKit/contingency-dsl-py) で読み、VI・VT・RI・RT の時刻は [contingency-py](https://github.com/OperantKit/contingency-py) のスケジュールから取ります。どちらもまだ PyPI にありません。これらを GitHub から依存の解決なしでまとめて入れ、matplotlib は PyPI から入れます。

```bash
pip install matplotlib
# PyPI に公開されるまでは、OperantKit の依存と一緒に GitHub から入れる。
G=git+https://github.com/OperantKit
pip install --no-deps $G/contingency-dsl-py $G/contingency-py $G/schedule-visualizer
```

contingency-py のスケジュールのクラスには、拡張モジュール `contingency_core` (contingency-rs のエンジン) も要ります。これもパッケージ索引にありません。contingency-py の `core/` ディレクトリから [maturin](https://www.maturin.rs/) と Rust の道具で wheel を作り、入れてください (手順は contingency-py の README の「Rust engine wheel」の節)。入っていないと、VI・VT・RI・RT の成分を描くときに contingency-py の `ScheduleConfigError` になり、そのメッセージに入れ方が書かれています。

`--no-deps` が要るのは、GitHub から作ったパッケージには開発版の版番号が付き、互いの版の範囲を満たさないため、そのままの `pip install` が `ResolutionImpossible` で止まるからです。同じ理由で `pip check` は OperantKit のパッケージの版の食い違いを報告しますが、下の例には影響しません。

## 例

`Conc(FI 30s, VI 60s)` の各成分が最初の 2 分間に強化子を利用可能にする時刻を並べ、時間軸の図を描きます。

```python
from schedule_visualizer.render import render_timeline
from schedule_visualizer.stepper import step_schedule

timeline = step_schedule("Conc(FI 30s, VI 60s)", duration_s=120.0, seed=7)
for event in timeline.events():
    if event.event_type == "rf_available":
        print(round(event.timestamp, 1), event.component)
# 30.0 comp1: FI 30s
# 60.0 comp1: FI 30s
# 90.0 comp1: FI 30s
# 94.6 comp2: VI 60s
# 120.0 comp1: FI 30s
render_timeline(timeline, "conc.png")  # 成分ごとに 1 本のレーン
```

コマンドラインでは次のとおりです。

```bash
schedule-visualizer visualize "Conc(FI 30s, VI 60s)" --duration 120 --seed 7 --output conc.png
```

## 何が描かれるか

| スケジュール | 時間軸での表示 |
|---|---|
| `FI t`、`FT t` | t、2t、3t、… に印 |
| `VI t`、`VT t` | 平均 t の contingency-py の `VI`・`VT` が強化子を出す時刻に印 (Fleshler–Hoffman の間隔。`seed` で固定されます) |
| `RI t`、`RT t` | 平均 t の contingency-py の `RI`・`RT` が強化子を出す時刻に印 (`seed` で固定されます) |
| `FR n`、`VR n`、`RR n`、`CRF` | 注記 (`rf_after_response_n=n`)。強化子が反応に依存するため |
| `EXT` | 「強化なし」の注記 |
| `Conc(...)`、`Mult(...)`、`Chain(...)`、`Tand(...)`、`Alt(...)`、`Mix(...)`、`Conj(...)` | 成分ごとに 1 本のレーン |

文字列は contingency-dsl-py で読むので、contingency-dsl の書き方で書きます。時間の単位は `s`、`ms`、`min` で、空白やハイフンは有っても無くても構いません (`FI 30s`、`FI30s`、`VI 30-s`、`VI 2min`)。切り替え遅延・切替比率 (`COD=2s`、`FRCO=2`) は受け付け、レーンは変わりません。スケジュールと組み合わせの名前は大文字と小文字を区別します (`FI`、`Conc`)。それ以外は `ScheduleParseError` になります。

## 制限

- **シミュレーションではありません。** 被験体も反応もありません。FI の印は、強化子が利用可能になった瞬間に受け取られたとみなした時刻です。実際のセッションでは強化子の提示の後に次の間隔が始まるので、実際の時刻はこれより遅れます。反応と提示された強化子を見るには、contingency-py と [experiment-io](https://github.com/OperantKit/experiment-io) の仮想被験体、または [operantkit-cli](https://github.com/OperantKit/operantkit-cli) でスケジュールを走らせてください。
- **VI・VT・RI・RT の印は格子の上に乗ります。** 同じ seed の contingency-py のスケジュールを `time_step_s` (既定 0.1 秒) ごとに進め、VI・RI には毎回 1 反応、VT・RT には反応なしを当てたときに強化子が出た時刻です。つまり印は、強化子が利用可能になった瞬間以後の最初の刻みです。確率的な成分には左から順に `seed`、`seed + 1`、… を渡します (contingency-py の `from_dsl` が `@algorithm(seed=…)` に対して行う割り当てと同じ)。実際のセッションでは反応が毎回の刻みより遅れるので、強化子とその後の間隔はこれより遅れます。
- **`Mult`、`Chain`、`Tand`、`Alt`、`Mix`、`Conj` のレーンは、順序も組み合わせの条件も表しません。** どの成分も全区間にわたって並べており、成分が提示される順や組み合わさり方にはなっていません。
- **描けるのは contingency-dsl の書き方の一部だけです。** 制限時間 (`LH`)、DRL・DRH・DRO、累進比率 (`PR`)、二次スケジュール、試行型・嫌悪制御のスケジュール、複数の段階からなる実験計画は、contingency-dsl-py では読めますが、描けないと書かれた `ScheduleParseError` になります。注釈 (`@reinforcer(...)`) は拒否されます。`RR n` は平均比率 n として読みます。比率の値が整数でないもの (schedule-writer が書く確率の形 `RR 0.2` など) はエラーとして拒否されます。

## AI のコーディングエージェント向け

AI のコーディングエージェント向けの案内は [AGENTS.md](AGENTS.md) にあります。

## 開発

```bash
git clone https://github.com/OperantKit/schedule-visualizer && cd schedule-visualizer
python -m venv .venv
.venv/bin/python -m pip install matplotlib pytest pytest-cov hypothesis mypy ruff
.venv/bin/python -m pip install --no-deps git+https://github.com/OperantKit/contingency-dsl-py git+https://github.com/OperantKit/contingency-py -e .
# その後、contingency_core の wheel を作って入れる（インストールの節）。
.venv/bin/pytest
```

両方の README の `python` ブロックはすべて `tests/test_readme_examples.py` が実行します。

## 参考文献

Fleshler, M., & Hoffman, H. S. (1962). A progression for generating variable-interval schedules. *Journal of the Experimental Analysis of Behavior, 5*(4), 529–530. https://doi.org/10.1901/jeab.1962.5-529

## ライセンス

MIT です。[LICENSE](LICENSE) を参照してください。
