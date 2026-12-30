# schedule-visualizer

:jp: [日本語版 README](README.ja.md)

**What is the difference between FI 30 s and VI 30 s? One figure shows it.** This tool takes a schedule expression and draws the times when reinforcers are set up.

<p align="center"><img src="docs/assets/fi-vi-seed3.png" width="820" alt="A 300-second time axis. The FI 30-s lane has evenly spaced marks every 30 s, and the marks in the VI 30-s lane bunch up and spread out"></p>

```bash
schedule-visualizer visualize "Conc(FI 30-s, VI 30-s)" --duration 300 --seed 3 --output fi-vi.png
```

Both average 30 seconds. FI, below, ticks every 30 seconds. VI, above, sometimes waits just over one second and sometimes a full minute.

- **See it before you run it.** No subject, no session. One expression makes the figure.
- **The values are the ones a session uses.** VI intervals come from the same Fleshler–Hoffman progression as in contingency-py.
- **Same seed, same figure.** You can remake the figure of a paper or a lecture at any time.
- **One lane for each component.** Compare the parts of a concurrent, chained, or multiple schedule side by side.

```bash
pip install git+https://github.com/OperantKit/schedule-visualizer
```

Python 3.11 or newer. The package is not on PyPI.

## Look at the longest wait before you settle on a value

The same VI 30 s comes out differently with another seed. With seed 1, there is not a single mark from 79 to 183 seconds.

<p align="center"><img src="docs/assets/fi-vi-seed1.png" width="820" alt="The same schedule drawn with seed 1. The VI 30-s lane has no marks from 79 to 183 seconds"></p>

In a short session, that gap alone could change your result. You can read the times in Python too, and compare the candidates by number.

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

From the left: the seed, how many reinforcers are set up in 300 seconds, and the longest interval in seconds.

## What is drawn

| Schedule | On the time axis |
|---|---|
| `FI 30-s`, `VI 60-s`, `FT 30-s` | A mark each time a reinforcer is set up |
| `FR 5`, `VR 20` | A label, because the time depends on the responses |
| `Conc(...)`, `Chain(...)`, `Mult(...)` | One lane for each component |

[How to read the figure →](docs/en/reading-the-figure.md)

## Before and after

| Step | Package |
|---|---|
| Build the expression out of blocks | [schedule-writer →](https://github.com/OperantKit/schedule-writer) |
| Run the schedule you chose with a subject | [operantkit-cli →](https://github.com/OperantKit/operantkit-cli) |

## Good to know

- The marks assume that each reinforcer is taken as soon as it is set up. In a session, waiting for a response makes the times later.
- The lanes of `Chain`, `Mult`, and `Tand` all start at 0. They do not show the order in which the components are presented.
- DRL, DRO, limited hold, progressive ratio, and discrete-trial schedules stop with an error that says they cannot be drawn.

[Notes for AI coding agents](AGENTS.md)

To work on this package, run `pip install -e ".[dev]"` and `pytest` in a clone.

MIT License. See [LICENSE](LICENSE).
