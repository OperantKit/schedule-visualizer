"""Schedule stepper: parse a schedule string into a ``ScheduleTimeline``.

Scope
-----
This module implements **only** the dry-run availability semantics described
in the package docstring. It walks the time axis from ``0`` to
``duration_s`` and emits ``rf_available`` events at the times reinforcement
would become available under each supported schedule.

Supported syntax (contingency-dsl notation, e.g. ``FI 30s``, ``FI 30-s``, ``FI30s``):

    Atomic (time-domain, units accepted: ``s``/``ms``/``min``):
        FI t   - fixed interval, RF available at t, 2t, 3t, ...
        FT t   - fixed time, same as FI for availability purposes
        VI t   - variable interval (mean t), contingency-py's VI
        VT t   - variable time (mean t), contingency-py's VT
        RI t   - random interval (mean t), contingency-py's RI
        RT t   - random time (mean t), contingency-py's RT

    VI/VT/RI/RT build the schedule class of ``contingency.schedules`` with the
    leaf's seed and step it once at 0 and then every ``time_step_s``: VI and
    RI with one response per step, VT and RT with none. A mark is the first
    step at or after the moment the reinforcer becomes available, so it lies
    on the ``time_step_s`` grid. FI/FT are the closed-form times.

    Atomic (ratio-domain, response-dependent — annotated, not placed):
        FR n   - fixed ratio, annotated as rf_after_response_n=n
        VR n   - variable ratio (mean n), annotated as response-dependent
        RR n   - random ratio (mean n), annotated as response-dependent
        CRF    - continuous reinforcement, annotated as response-dependent
        EXT    - extinction, no events emitted

    Compound (one lane per component):
        Conc(s1, s2, ...)   - concurrent (COD=, FRCO= are accepted and ignored)
        Mult(s1, s2, ...)   - multiple
        Chain(s1, s2, ...)  - chained
        Tand / Alt / Mix / Conj (s1, s2, ...)

The string is read by ``contingency_dsl.parse`` and ``contingency_dsl.analyze``
and the syntax tree is converted here. Constructs that contingency-dsl reads
but that have no dry-run timeline (limited hold, DRL/DRH/DRO, PR, second-order,
trial-based, aversive, multi-phase) raise ``ScheduleParseError``, and so do
annotations, because no annotation registry is passed.

Headless safety: the matplotlib ``Agg`` backend is selected at import time so
that callers running on CI / headless servers do not need to set
``MPLBACKEND`` themselves.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import contingency_dsl as dsl
import matplotlib
from contingency import ResponseEvent, Schedule
from contingency.schedules import RI, RT, VI, VT

# Force a non-interactive backend before any pyplot import elsewhere in the
# process. This makes the package safe to import on headless CI runners.
matplotlib.use("Agg", force=False)

from schedule_visualizer.timeline import (
    EVENT_NO_RF,
    EVENT_RF_AFTER_RESPONSE,
    EVENT_RF_AVAILABLE,
    ScheduleTimeline,
    TimelineEvent,
)


class ScheduleParseError(ValueError):
    """Raised for schedule strings outside the supported subset."""


# ---------------------------------------------------------------------------
# AST
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class _Atomic:
    family: str  # upper-case: FR, VR, RR, FI, VI, RI, FT, VT, RT, CRF, EXT
    parameter: float | None  # None for CRF/EXT, ratio count for FR/VR/RR (int-valued)
    raw: str


@dataclass(frozen=True)
class _Compound:
    combinator: str  # upper-case: CONC, MULT, CHAIN, TAND, ALT, MIX, CONJ
    children: tuple[_Atomic | _Compound, ...]
    raw: str


_Node = _Atomic | _Compound


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

_RATIO_DOMAIN_FAMILIES = frozenset({"FR", "VR", "RR"})

# Combinators drawn as one lane per component. Conc runs its components side
# by side; for the sequential and alternating combinators each lane shows the
# component over the whole duration (the lanes are not a sequence).
_LANE_COMBINATORS = frozenset(
    {
        dsl.Combinator.CONC,
        dsl.Combinator.MULT,
        dsl.Combinator.CHAIN,
        dsl.Combinator.TAND,
        dsl.Combinator.ALT,
        dsl.Combinator.MIX,
        dsl.Combinator.CONJ,
    }
)

_TIME_UNIT_TO_SECONDS = {None: 1.0, "s": 1.0, "ms": 0.001, "min": 60.0}


def _format_number(value: float) -> str:
    return str(int(value)) if value.is_integer() else str(value)


def _not_drawable(text: str, what: str) -> ScheduleParseError:
    return ScheduleParseError(
        f"contingency-dsl reads {text!r} as {what}, but schedule-visualizer cannot draw it: "
        "only atomic schedules (FR, VR, RR, FI, VI, RI, FT, VT, RT, CRF, EXT) and "
        "Conc, Mult, Chain, Tand, Alt, Mix, Conj of them have a dry-run timeline"
    )


def _convert_atomic(node: dsl.Atomic) -> _Atomic:
    family = node.schedule_type.distribution.value + node.schedule_type.domain.value
    value = node.value
    unit = node.time_unit
    raw = f"{family} {_format_number(value)}{unit or ''}"

    if family in _RATIO_DOMAIN_FAMILIES:
        # contingency-dsl's parser and analyzer accept these two forms, so the
        # checks stay here.
        if unit is not None:
            raise ScheduleParseError(
                f"{family} is a ratio schedule and does not take a time unit ({unit!r})"
            )
        # The ratio value is a response count (RR n is a mean ratio with
        # per-response probability 1/n, not the probability itself), so a
        # fractional value is rejected rather than truncated by int().
        if not value.is_integer():
            raise ScheduleParseError(
                f"{family} parameter must be an integer response count, "
                f"got {_format_number(value)}"
            )
        return _Atomic(family=family, parameter=value, raw=raw)

    if unit not in _TIME_UNIT_TO_SECONDS:
        raise ScheduleParseError(f"Unsupported time unit {unit!r} in {raw!r}")
    return _Atomic(family=family, parameter=value * _TIME_UNIT_TO_SECONDS[unit], raw=raw)


def _convert(node: object, text: str) -> _Node:
    """Turn a contingency-dsl schedule node into the stepper's ``_Atomic`` / ``_Compound``.

    Compound parameters such as ``COD=2s`` and ``FRCO=2`` do not change when a
    component makes a reinforcer available, so they are not carried over.
    """

    if isinstance(node, dsl.Atomic):
        return _convert_atomic(node)
    if isinstance(node, dsl.Special):
        return _Atomic(family=node.kind, parameter=None, raw=node.kind)
    if isinstance(node, dsl.Compound):
        if node.combinator not in _LANE_COMBINATORS:
            raise _not_drawable(text, f"a {node.combinator.value} compound")
        children = tuple(_convert(child, text) for child in node.components)
        raw = f"{node.combinator.value}({', '.join(child.raw for child in children)})"
        return _Compound(combinator=node.combinator.value.upper(), children=children, raw=raw)
    raise _not_drawable(text, f"a {type(node).__name__} schedule")


def _parse(text: str) -> _Node:
    """Read ``text`` with contingency-dsl and convert it for the stepper.

    No annotation registry is passed, so annotations (``@reinforcer(...)``)
    are rejected by the parser.
    """

    if not text.strip():
        raise ScheduleParseError("Empty schedule string")
    try:
        # contingency-dsl leaves analyze() unannotated.
        result: dsl.AnalysisResult = dsl.analyze(dsl.parse(text))  # type: ignore[no-untyped-call]
    except dsl.DslError as exc:
        raise ScheduleParseError(f"Could not parse schedule {text!r}: {exc}") from exc
    program = result.program
    if not isinstance(program, dsl.Program):
        raise _not_drawable(text, f"a {type(program).__name__}")
    return _convert(program.schedule, text)


# ---------------------------------------------------------------------------
# Stepping
# ---------------------------------------------------------------------------


def _component_label(node: _Node, index: int) -> str:
    """Compact label used for compound-schedule lanes ("comp1: FI 30s")."""

    return f"comp{index + 1}: {node.raw.strip()}"


def _step_atomic(
    node: _Atomic,
    timeline: ScheduleTimeline,
    component: str,
    seed: int | None,
) -> None:
    family = node.family
    duration = timeline.duration_s

    if family == "EXT":
        timeline.add_event(
            TimelineEvent(
                timestamp=0.0,
                event_type=EVENT_NO_RF,
                label="EXT (extinction): no reinforcement",
                component=component,
            )
        )
        return

    if family == "CRF":
        timeline.add_event(
            TimelineEvent(
                timestamp=0.0,
                event_type=EVENT_RF_AFTER_RESPONSE,
                label="CRF: rf_after_response_n=1 (response-dependent)",
                component=component,
            )
        )
        return

    if family in _RATIO_DOMAIN_FAMILIES:
        assert node.parameter is not None
        n = node.parameter
        if family == "FR":
            label = f"FR {int(n)}: rf_after_response_n={int(n)} (response-dependent)"
        elif family == "VR":
            label = f"VR {int(n)}: rf_after_response_n~mean={int(n)} (response-dependent)"
        else:  # RR
            label = (
                f"RR {int(n)}: rf_after_response_n~Bernoulli(1/{int(n)}) "
                "(response-dependent)"
            )
        timeline.add_event(
            TimelineEvent(
                timestamp=0.0,
                event_type=EVENT_RF_AFTER_RESPONSE,
                label=label,
                component=component,
            )
        )
        return

    # Time-domain families
    assert node.parameter is not None
    interval = node.parameter
    if interval <= 0:
        raise ScheduleParseError(f"{family} parameter must be positive, got {interval}")

    if family in {"FI", "FT"}:
        t = interval
        while t <= duration + 1e-9:
            timeline.add_event(
                TimelineEvent(
                    timestamp=t,
                    event_type=EVENT_RF_AVAILABLE,
                    label=f"{family} {interval}s",
                    component=component,
                )
            )
            t += interval
        return

    # VI / VT / RI / RT: contingency-py's schedule with this leaf's seed.
    for t in _engine_times(family, interval, seed, duration, timeline.time_step_s):
        timeline.add_event(
            TimelineEvent(
                timestamp=t,
                event_type=EVENT_RF_AVAILABLE,
                label=f"{family} mean={interval}s",
                component=component,
            )
        )


def _engine_times(
    family: str,
    mean_s: float,
    seed: int | None,
    duration_s: float,
    time_step_s: float,
) -> list[float]:
    """Reinforced times of contingency-py's VI/VT/RI/RT under a fixed subject.

    The schedule is stepped once at ``0.0`` and then every ``time_step_s``.
    VI and RI get one response on every step, VT and RT none, so each time is
    the first step at or after the moment the reinforcer becomes available
    (the marks lie on the ``time_step_s`` grid).
    """

    schedule = _ENGINE_FACTORIES[family](mean_s, seed)
    respond = family in _RESPONSE_DEPENDENT_TIME_FAMILIES
    schedule.step(0.0, None)
    times: list[float] = []
    k = 1
    while (now := round(k * time_step_s, 9)) <= duration_s + 1e-9:
        event = ResponseEvent(now) if respond else None
        if schedule.step(now, event).reinforced:
            times.append(now)
        k += 1
    return times


_ENGINE_FACTORIES: dict[str, Callable[[float, int | None], Schedule]] = {
    "VI": lambda mean, seed: VI(mean, seed=seed),
    "VT": lambda mean, seed: VT(mean, seed=seed),
    "RI": lambda mean, seed: RI(mean, seed=seed),
    "RT": lambda mean, seed: RT(mean, seed=seed),
}
_RESPONSE_DEPENDENT_TIME_FAMILIES = frozenset({"VI", "RI"})


class _Seeds:
    """Hands ``seed``, ``seed + 1``, ... to the stochastic leaves, left to right.

    This is the assignment contingency-py's ``from_dsl`` makes for
    ``@algorithm(seed=S)``: VR and RR leaves take a seed too, although the
    stepper draws nothing for them. With ``seed=None`` every leaf gets
    ``None`` (a fresh sequence on each call).
    """

    def __init__(self, seed: int | None) -> None:
        self._next = seed

    def take(self) -> int | None:
        value = self._next
        if value is not None:
            self._next = value + 1
        return value


_STOCHASTIC_FAMILIES = frozenset({"VR", "RR", "VI", "VT", "RI", "RT"})


def _step_node(
    node: _Node,
    timeline: ScheduleTimeline,
    component: str,
    seeds: _Seeds,
) -> None:
    if isinstance(node, _Atomic):
        timeline.add_component(component)
        seed = seeds.take() if node.family in _STOCHASTIC_FAMILIES else None
        _step_atomic(node, timeline, component, seed)
        return

    # Compound: each child gets its own component lane.
    for idx, child in enumerate(node.children):
        child_label = _component_label(child, idx)
        if component:
            child_label = f"{component} / {child_label}"
        _step_node(child, timeline, child_label, seeds)


def step_schedule(
    schedule_str: str,
    duration_s: float,
    time_step_s: float = 0.1,
    seed: int | None = None,
) -> ScheduleTimeline:
    """Parse ``schedule_str`` and produce a dry-run availability timeline.

    Parameters
    ----------
    schedule_str
        Schedule expression in the supported subset (see module docstring).
    duration_s
        Length of the dry-run window, in seconds. Must be positive.
    time_step_s
        Step of the fixed subject that contingency-py's VI/VT/RI/RT are
        stepped with; their marks lie on this grid. FI/FT marks are the
        closed-form times and do not depend on it.
    seed
        Seed for the stochastic leaves (VR, RR, VI, VT, RI, RT), given left
        to right as ``seed``, ``seed + 1``, ... as contingency-py's
        ``from_dsl`` does. When ``None``, each call draws a fresh sequence.

    Returns
    -------
    ScheduleTimeline
        Sorted by ``(timestamp, event_type)`` via ``events()``.

    Notes
    -----
    Ratio schedules (FR/VR/RR/CRF) are response-dependent. Because the
    visualizer is dry-run only — there is no virtual subject — these are
    rendered as annotations at ``t=0`` with an ``rf_after_response_n``
    label, *not* as time-located ``rf_available`` markers. Use the sibling
    ``behavior-simulator`` package for response-conditional simulations.
    """

    if duration_s <= 0:
        raise ValueError(f"duration_s must be positive, got {duration_s}")
    if time_step_s <= 0:
        raise ValueError(f"time_step_s must be positive, got {time_step_s}")

    node = _parse(schedule_str)
    timeline = ScheduleTimeline(
        duration_s=duration_s,
        time_step_s=time_step_s,
        schedule_str=schedule_str,
    )
    _step_node(node, timeline, component="", seeds=_Seeds(seed))
    return timeline
