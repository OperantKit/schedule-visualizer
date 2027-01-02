# schedule-visualizer

:gb: [English README](README.md)

**FI 30 秒と VI 30 秒は、どこが違うのか。1 枚で見えます。** スケジュールの式から、強化子が用意される時刻を時間軸に描く道具です。

<p align="center"><img src="docs/assets/fi-vi-seed3.png" width="820" alt="300 秒の時間軸。FI 30-s の段は印が 30 秒ごとに等間隔で並び、VI 30-s の段は印が固まったり空いたりしている"></p>

```bash
operantkit-timeline visualize "Conc(FI 30-s, VI 30-s)" --duration 300 --seed 3 --output fi-vi.png
```

平均はどちらも 30 秒。下の FI は 30 秒ごとに刻み、上の VI は 1 秒あまりしか空かないことも、1 分待たせることもあります。

- **走らせる前に見えます。** 被験体もセッションも要りません。式 1 行で図になります。
- **描くのは、実際に使われる値です。** VI の間隔は、contingency-py が使うのと同じ Fleshler–Hoffman の数列から取ります。
- **種が同じなら、図も同じです。** 論文や講義の図を、いつでも作り直せます。
- **成分ごとに 1 段。** 並立も連鎖も多元も、中身を並べて比べられます。

```bash
pip install git+https://github.com/OperantKit/schedule-visualizer
```

Python 3.11 以上で使えます。PyPI にはありません。

## 値を決める前に、いちばん長い待ち時間を見る

同じ VI 30 秒でも、乱数の種が違えば並び方は変わります。種を 1 にすると、79 秒から 183 秒まで印が 1 つもありません。

<p align="center"><img src="docs/assets/fi-vi-seed1.png" width="820" alt="同じスケジュールを種 1 で描いた図。VI 30-s の段は 79 秒から 183 秒まで印がない"></p>

短いセッションなら、この空白だけで結果が変わりかねません。時刻は Python からも読めるので、候補を数字で比べられます。

```python
from schedule_visualizer.stepper import step_schedule

for seed in (1, 3):
    timeline = step_schedule("VI 30-s", duration_s=300.0, seed=seed)
    times = [e.timestamp for e in timeline.events() if e.event_type == "rf_available"]
    waits = [b - a for a, b in zip([0.0, *times], times)]
    print(seed, len(times), round(max(waits), 1))
# 1 8 104.6
# 3 10 63.0
```

左から、種、300 秒の間に用意される強化子の数、最も長い間隔 (秒) です。

## 描かれるもの

| スケジュール | 時間軸での表示 |
|---|---|
| `FI 30-s`、`VI 60-s`、`FT 30-s` | 強化子が用意される時刻ごとに印 |
| `FR 5`、`VR 20` | 注記。時刻が反応しだいで変わるため |
| `Conc(...)`、`Chain(...)`、`Mult(...)` | 成分ごとに 1 段 |

[図の読み方 →](docs/ja/reading-the-figure.md)

## 前と後

| 工程 | パッケージ |
|---|---|
| 式をブロックで組み立てる | [schedule-writer →](https://github.com/OperantKit/schedule-writer) |
| 決めたスケジュールを、被験体を相手に走らせる | [operantkit-cli →](https://github.com/OperantKit/operantkit-cli) |

## 知っておくこと

- 用意された強化子が、すぐ受け取られたものとして印を置きます。実際のセッションでは反応を待つぶん、これより遅くなります。
- `Chain`・`Mult`・`Tand` の段は、どれも 0 秒から始まります。成分が現れる順番は表しません。
- DRL・DRO・制限時間・累進比率・離散試行のスケジュールは、描けないことを知らせるエラーで止まります。

[AI のコーディングエージェント向けの案内](AGENTS.md)

開発するときは、clone した中で `pip install -e ".[dev]"` と `pytest` を実行します。

MIT ライセンスです。[LICENSE](LICENSE) を参照してください。
