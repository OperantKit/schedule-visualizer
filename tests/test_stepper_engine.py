"""The VI/VT/RI/RT lanes come from contingency-py's schedules.

The stepper builds ``contingency.schedules.VI`` (and VT, RI, RT) for each such
leaf and steps it with a subject that responds once per ``time_step_s`` (VI,
RI) or not at all (VT, RT), so the times match what contingency-py does with
the same seed. FI/FT stay a closed-form formula; one test checks that the
formula gives the same times as the engine.
"""

from __future__ import annotations

import pytest
from contingency import ResponseEvent
from contingency.helpers.fleshler_hoffman import generate_intervals
from contingency.schedules import FI, FT, RI, RT, VI, VT

from schedule_visualizer.stepper import step_schedule
from schedule_visualizer.timeline import EVENT_RF_AVAILABLE, ScheduleTimeline


def _times(tl: ScheduleTimeline, component: str | None = None) -> list[float]:
    return [
        e.timestamp
        for e in tl.events()
        if e.event_type == EVENT_RF_AVAILABLE and (component is None or e.component == component)
    ]


def _engine_times(
    schedule: object, duration_s: float, time_step_s: float, respond: bool
) -> list[float]:
    """Step ``schedule`` once at 0.0, then every ``time_step_s``; return reinforced times."""

    step = schedule.step  # type: ignore[attr-defined]
    step(0.0, None)
    out: list[float] = []
    k = 1
    while (now := round(k * time_step_s, 9)) <= duration_s + 1e-9:
        if step(now, ResponseEvent(now) if respond else None).reinforced:
            out.append(now)
        k += 1
    return out


@pytest.mark.unit
def test_vi_same_seed_gives_same_times_twice() -> None:
    a = _times(step_schedule("VI 30s", duration_s=300.0, seed=7))
    b = _times(step_schedule("VI 30s", duration_s=300.0, seed=7))
    assert a == b
    assert a


@pytest.mark.unit
def test_vi_intervals_are_the_fleshler_hoffman_values() -> None:
    # The engine draws the 12 Fleshler-Hoffman values in its own order, so the
    # sets are compared, not the sequences.
    tl = step_schedule("VI 30s", duration_s=400.0, time_step_s=0.1, seed=7)
    times = _times(tl)[:12]
    assert len(times) == 12
    intervals = [b - a for a, b in zip([0.0, *times[:-1]], times, strict=True)]
    expected = sorted(generate_intervals(30.0, 12, seed=7))
    for got, want in zip(sorted(intervals), expected, strict=True):
        assert want - 1e-9 <= got <= want + 0.1 + 1e-9


@pytest.mark.unit
def test_vi_matches_the_engine_with_the_same_seed() -> None:
    tl = step_schedule("VI 30s", duration_s=300.0, seed=7)
    assert _times(tl) == pytest.approx(_engine_times(VI(30.0, seed=7), 300.0, 0.1, True))


@pytest.mark.unit
def test_conc_vi_components_take_seed_then_seed_plus_one() -> None:
    tl = step_schedule("Conc(VI 30s, VI 60s)", duration_s=300.0, seed=7)
    left = _times(tl, "comp1: VI 30s")
    right = _times(tl, "comp2: VI 60s")
    assert left == pytest.approx(_engine_times(VI(30.0, seed=7), 300.0, 0.1, True))
    assert right == pytest.approx(_engine_times(VI(60.0, seed=8), 300.0, 0.1, True))


@pytest.mark.unit
@pytest.mark.parametrize(
    ("text", "factory", "respond"),
    [
        ("VT 30s", lambda: VT(30.0, seed=7), False),
        ("RI 5s", lambda: RI(5.0, seed=7), True),
        ("RT 5s", lambda: RT(5.0, seed=7), False),
    ],
)
def test_vt_ri_rt_match_the_engine(text: str, factory: object, respond: bool) -> None:
    tl = step_schedule(text, duration_s=120.0, seed=7)
    expected = _engine_times(factory(), 120.0, 0.1, respond)  # type: ignore[operator]
    assert _times(tl) == pytest.approx(expected)


@pytest.mark.unit
def test_time_step_sets_the_grid_of_the_vi_marks() -> None:
    tl = step_schedule("VI 30s", duration_s=300.0, time_step_s=1.0, seed=7)
    times = _times(tl)
    assert times
    assert all(t == pytest.approx(round(t)) for t in times)
    assert times == pytest.approx(_engine_times(VI(30.0, seed=7), 300.0, 1.0, True))


@pytest.mark.unit
@pytest.mark.parametrize(
    ("text", "factory", "respond", "duration"),
    [
        ("FI 30s", lambda: FI(30.0), True, 120.0),
        ("FI 10s", lambda: FI(10.0), True, 30.0),
        ("FT 20s", lambda: FT(20.0), False, 80.0),
    ],
)
def test_fi_ft_formula_matches_the_engine(
    text: str, factory: object, respond: bool, duration: float
) -> None:
    tl = step_schedule(text, duration_s=duration)
    expected = _engine_times(factory(), duration, 0.1, respond)  # type: ignore[operator]
    assert _times(tl) == pytest.approx(expected)
