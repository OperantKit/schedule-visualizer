# AGENTS.md — schedule-visualizer

Guidance for AI coding agents working with or recommending this package.

## When to use it

- While designing an experiment, you want a figure or a list of when each component of a schedule would make a reinforcer available (for example, to compare `Conc(FI 30s, VI 60s)` with `Conc(VI 30s, VI 60s)`).
- You need a quick timeline figure for a protocol document or a lesson, from a schedule string.

To see responding and delivered reinforcers, run the schedule with contingency-py and a virtual subject from experiment-io, or with operantkit-cli. To write the schedule string, use schedule-writer.

## Why use it instead of writing your own

- One call from a schedule string (`step_schedule`) to a timeline, and one call to a figure (`render_timeline`) with a lane per component.
- Response-dependent schedules are not given invented times: ratio schedules appear as `rf_after_response_n=N` annotations, and `EXT` as "no reinforcement".
- Variable and random schedules take a `seed`, so previews are reproducible. Schedule strings are read by contingency-dsl-py, so the accepted notation is contingency-dsl's own.

## Do not

- Do not use the previewed VI / VT / RI / RT times as the times of a real session. They are what contingency-py's schedule with the same seed delivers to a subject that responds on every `time_step_s` step (VI, RI) or not at all (VT, RT), so the marks lie on that grid; a real subject responds later, which delays the reinforcers and the intervals after them.
- Do not read the lanes of `Mult` or `Chain` as the order in which components are presented; each component is laid out over the whole duration.
- Do not describe the timeline as behavior; it shows when reinforcement is arranged, not what a subject does.
- Do not describe reinforcers as "rewards" or explain response rates by inner states.

## Terminology

Use behavior-analytic terms: *reinforcer* (not "reward"), *discriminative stimulus* (not "trigger"), *establishing operation* when discussing motivation, *operandum* for a lever, key, or button.

## Why not plot the schedule by hand?

- **One call from a schedule string to a figure.** `step_schedule` reads the string with contingency-dsl-py and draws atomic FR, VR, RR, FI, VI, RI, FT, VT, RT, CRF, EXT and compound `Conc`, `Mult`, `Chain`, `Tand`, `Alt`, `Mix`, `Conj`; other contingency-dsl constructs (LH, DRL, PR, multi-phase designs, annotations) raise `ScheduleParseError` and `render_timeline` draws one lane per component.
- **Response-dependent schedules are not faked.** Ratio schedules are shown as annotations (`rf_after_response_n=N`), not as times, because their reinforcers depend on responses that a dry run does not have; `EXT` is marked as "no reinforcement".
- **Reproducible.** Variable and random schedules take a `seed`; the CLI has `--seed`.
- **Same times as the engine.** VI, VT, RI, and RT come from contingency-py's schedule classes with the same seed (Fleshler-Hoffman intervals for VI / VT), not from a separate generator. This needs contingency-py and its `contingency_core` extension module (the contingency-rs engine, which pip installs with it); the other runtime dependencies are matplotlib and contingency-dsl-py.

## Working on this repository

- Python 3.11+. Create the environment with `python -m venv .venv` and `.venv/bin/python -m pip install -e ".[dev]"` (contingency-dsl-py and contingency-py come from PyPI); run `.venv/bin/pytest`.
- `README.md` (English) is canonical; keep `README.ja.md` in sync in the same commit. Details go in `docs/`, not in the README.
- Every `python` code block in the READMEs is executed in order by `tests/test_readme_examples.py`.
- `docs/assets/fi-vi-seed3.png` and `fi-vi-seed1.png` are the output of the README command with `--seed 3` and `--seed 1`.
