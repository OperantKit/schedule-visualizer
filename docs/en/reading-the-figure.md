# Reading the figure

:jp: [日本語版](../ja/reading-the-figure.md)

| Schedule | On the timeline |
|---|---|
| `FI t`, `FT t` | A marker at t, 2t, 3t, … |
| `VI t`, `VT t` | Markers at the times contingency-py's `VI` / `VT` with mean t delivers a reinforcer (Fleshler–Hoffman intervals; `seed` fixes them) |
| `RI t`, `RT t` | Markers at the times contingency-py's `RI` / `RT` with mean t delivers a reinforcer (`seed` fixes them) |
| `FR n`, `VR n`, `RR n`, `CRF` | A label (`rf_after_response_n=n`), because the reinforcer depends on responses |
| `EXT` | A label "no reinforcement" |
| `Conc(...)`, `Mult(...)`, `Chain(...)`, `Tand(...)`, `Alt(...)`, `Mix(...)`, `Conj(...)` | One lane per component |

The string is read with contingency-dsl-py, so it is written in contingency-dsl notation: times take the units `s`, `ms`, or `min`, with or without a space or hyphen (`FI 30s`, `FI30s`, `FI 30-s`, `VI 2min`), and a changeover delay or ratio (`COD=2s`, `FRCO=2`) is accepted and does not change the lanes. Family and combinator names are case-sensitive (`FI`, `Conc`). Anything else raises `ScheduleParseError`.

## What the marks assume

- **It is not a simulation.** There is no subject and no responding. Each FI marker assumes the reinforcer is collected the moment it becomes available; in a session the next interval starts after delivery, so real times come later. To see responding and delivered reinforcers, run the schedule with contingency-py and a virtual subject from [experiment-io](https://github.com/OperantKit/experiment-io), or with [operantkit-cli](https://github.com/OperantKit/operantkit-cli).
- **VI, VT, RI, and RT marks lie on a grid.** They are the times contingency-py's schedule with the same seed delivers a reinforcer when it is stepped every `time_step_s` (default 0.1 s) with one response per step (VI, RI) or none (VT, RT), so a mark is the first step at or after the moment the reinforcer becomes available. The stochastic components take `seed`, `seed + 1`, … from left to right, as contingency-py's `from_dsl` does for `@algorithm(seed=…)`. In a session, responding comes later than every step, so the reinforcers and the intervals after them come later.
- **The `Mult`, `Chain`, `Tand`, `Alt`, `Mix`, and `Conj` lanes are not a sequence or a joint requirement.** Each component is laid out over the whole duration, not in the order the components would be presented or combined.
- **Only part of the contingency-dsl notation can be drawn.** Limited holds (`LH`), DRL / DRH / DRO, progressive ratios (`PR`), second-order, trial-based and aversive schedules, and multi-phase designs are read by contingency-dsl-py but raise `ScheduleParseError` saying they cannot be drawn. Annotations (`@reinforcer(...)`) are rejected. `RR n` is read as a mean ratio n; a fractional ratio value, such as the probability form `RR 0.2` that schedule-writer writes, is rejected with an error.

## Reference

Fleshler, M., & Hoffman, H. S. (1962). A progression for generating variable-interval schedules. *Journal of the Experimental Analysis of Behavior, 5*(4), 529–530. https://doi.org/10.1901/jeab.1962.5-529
