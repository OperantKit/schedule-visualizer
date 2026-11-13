# schedule-visualizer

:jp: [日本語版 README](README.ja.md)

schedule-visualizer draws, from a schedule expression such as `Conc(FI 30s, VI 60s)`, a timeline of when each component would make a reinforcer available. It is for designing an experiment or teaching schedules: you can see the spacing of reinforcer availability before anything is run. Within [OperantKit](https://github.com/OperantKit), it previews the expressions that [schedule-writer](https://github.com/OperantKit/schedule-writer) builds and [contingency-py](https://github.com/OperantKit/contingency-py) runs.

- **From a string to a figure in two calls,** one lane per component.
- **No invented times.** Ratio schedules depend on responses, so they are labeled, not placed on the time axis.
- **Same figure every time** for a given `seed`.

## Installation

Python 3.11 or newer. schedule-visualizer is not on PyPI yet. It reads schedule strings with [contingency-dsl-py](https://github.com/OperantKit/contingency-dsl-py) and takes the VI, VT, RI, and RT times from the schedules of [contingency-py](https://github.com/OperantKit/contingency-py), neither of which is on PyPI; install them from GitHub together, without dependency resolution, and matplotlib from PyPI:

```bash
pip install matplotlib
# Until the PyPI release, install from GitHub together with its OperantKit dependencies.
G=git+https://github.com/OperantKit
pip install --no-deps $G/contingency-dsl-py $G/contingency-py $G/schedule-visualizer
```

The schedule classes of contingency-py also need the `contingency_core` extension module (the contingency-rs engine), which is not on a package index either: build its wheel from the `core/` directory of contingency-py with [maturin](https://www.maturin.rs/) and a Rust toolchain, as described in the "Rust engine wheel" section of the contingency-py README, and install it. Without it, drawing a VI, VT, RI, or RT component raises contingency-py's `ScheduleConfigError`, which says how to install it.

`--no-deps` is needed because the GitHub builds carry development version numbers that do not satisfy each other's version ranges, so plain `pip install` stops with `ResolutionImpossible`. For the same reason `pip check` reports a version mismatch for the OperantKit packages; it does not affect the examples below.

## Example

List the times at which each component of `Conc(FI 30s, VI 60s)` makes a reinforcer available during the first 2 min, and draw the timeline:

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
render_timeline(timeline, "conc.png")  # one lane per component
```

The same from the command line:

```bash
schedule-visualizer visualize "Conc(FI 30s, VI 60s)" --duration 120 --seed 7 --output conc.png
```

## What it shows

| Schedule | On the timeline |
|---|---|
| `FI t`, `FT t` | A marker at t, 2t, 3t, … |
| `VI t`, `VT t` | Markers at the times contingency-py's `VI` / `VT` with mean t delivers a reinforcer (Fleshler–Hoffman intervals; `seed` fixes them) |
| `RI t`, `RT t` | Markers at the times contingency-py's `RI` / `RT` with mean t delivers a reinforcer (`seed` fixes them) |
| `FR n`, `VR n`, `RR n`, `CRF` | A label (`rf_after_response_n=n`), because the reinforcer depends on responses |
| `EXT` | A label "no reinforcement" |
| `Conc(...)`, `Mult(...)`, `Chain(...)`, `Tand(...)`, `Alt(...)`, `Mix(...)`, `Conj(...)` | One lane per component |

The string is read with contingency-dsl-py, so it is written in contingency-dsl notation: times take the units `s`, `ms`, or `min`, with or without a space or hyphen (`FI 30s`, `FI30s`, `VI 30-s`, `VI 2min`), and a changeover delay or ratio (`COD=2s`, `FRCO=2`) is accepted and does not change the lanes. Family and combinator names are case-sensitive (`FI`, `Conc`). Anything else raises `ScheduleParseError`.

## Limitations

- **It is not a simulation.** There is no subject and no responding. Each FI marker assumes the reinforcer is collected the moment it becomes available; in a session the next interval starts after delivery, so real times come later. To see responding and delivered reinforcers, run the schedule with contingency-py and a virtual subject from [experiment-io](https://github.com/OperantKit/experiment-io), or with [operantkit-cli](https://github.com/OperantKit/operantkit-cli).
- **VI, VT, RI, and RT marks lie on a grid.** They are the times contingency-py's schedule with the same seed delivers a reinforcer when it is stepped every `time_step_s` (default 0.1 s) with one response per step (VI, RI) or none (VT, RT), so a mark is the first step at or after the moment the reinforcer becomes available. The stochastic components take `seed`, `seed + 1`, … from left to right, as contingency-py's `from_dsl` does for `@algorithm(seed=…)`. In a session, responding comes later than every step, so the reinforcers and the intervals after them come later.
- **The `Mult`, `Chain`, `Tand`, `Alt`, `Mix`, and `Conj` lanes are not a sequence or a joint requirement.** Each component is laid out over the whole duration, not in the order the components would be presented or combined.
- **Only part of the contingency-dsl notation can be drawn.** Limited holds (`LH`), DRL / DRH / DRO, progressive ratios (`PR`), second-order, trial-based and aversive schedules, and multi-phase designs are read by contingency-dsl-py but raise `ScheduleParseError` saying they cannot be drawn. Annotations (`@reinforcer(...)`) are rejected. `RR n` is read as a mean ratio n; a fractional ratio value, such as the probability form `RR 0.2` that schedule-writer writes, is rejected with an error.

## For AI coding agents

Guidance for AI coding agents is in [AGENTS.md](AGENTS.md).

## Development

```bash
git clone https://github.com/OperantKit/schedule-visualizer && cd schedule-visualizer
python -m venv .venv
.venv/bin/python -m pip install matplotlib pytest pytest-cov hypothesis mypy ruff
.venv/bin/python -m pip install --no-deps git+https://github.com/OperantKit/contingency-dsl-py git+https://github.com/OperantKit/contingency-py -e .
# Then build and install the contingency_core wheel (see Installation).
.venv/bin/pytest
```

Every `python` block in both READMEs is run by `tests/test_readme_examples.py`.

## References

Fleshler, M., & Hoffman, H. S. (1962). A progression for generating variable-interval schedules. *Journal of the Experimental Analysis of Behavior, 5*(4), 529–530. https://doi.org/10.1901/jeab.1962.5-529

## License

MIT. See [LICENSE](LICENSE).
