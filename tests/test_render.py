"""Tests for the matplotlib-backed renderer.

The tests verify file-output mechanics (path, PNG header, non-empty bytes)
rather than pixel-level visual correctness.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from schedule_visualizer import render
from schedule_visualizer.render import render_timeline
from schedule_visualizer.stepper import step_schedule
from schedule_visualizer.timeline import ScheduleTimeline

PNG_HEADER = b"\x89PNG\r\n\x1a\n"


@pytest.mark.integration
def test_render_writes_png_with_correct_header(tmp_path: Path) -> None:
    tl = step_schedule("FI 10s", duration_s=30.0)
    out = tmp_path / "fi.png"
    written = render_timeline(tl, out)
    assert written == out
    assert out.exists()
    assert out.stat().st_size > 0
    with out.open("rb") as fh:
        assert fh.read(8) == PNG_HEADER


@pytest.mark.integration
def test_render_compound_schedule(tmp_path: Path) -> None:
    tl = step_schedule("Conc(FI 30s, FI 60s)", duration_s=120.0)
    out = tmp_path / "conc.png"
    render_timeline(tl, out)
    assert out.exists()
    assert out.stat().st_size > 0


@pytest.mark.integration
def test_render_handles_empty_timeline(tmp_path: Path) -> None:
    tl = ScheduleTimeline(duration_s=60.0, schedule_str="(empty)")
    out = tmp_path / "empty.png"
    written = render_timeline(tl, out)
    assert written.exists()
    assert written.stat().st_size > 0


@pytest.mark.integration
def test_render_response_dependent_schedule(tmp_path: Path) -> None:
    tl = step_schedule("FR 5", duration_s=60.0)
    out = tmp_path / "fr.png"
    render_timeline(tl, out)
    assert out.exists()


@pytest.mark.integration
def test_render_extinction(tmp_path: Path) -> None:
    tl = step_schedule("EXT", duration_s=60.0)
    out = tmp_path / "ext.png"
    render_timeline(tl, out)
    assert out.exists()


@pytest.mark.integration
def test_render_accepts_string_path(tmp_path: Path) -> None:
    tl = step_schedule("FI 10s", duration_s=20.0)
    out = tmp_path / "via_string.png"
    written = render_timeline(tl, str(out))
    assert isinstance(written, Path)
    assert written.exists()


@pytest.mark.integration
def test_render_raises_for_missing_directory(tmp_path: Path) -> None:
    tl = step_schedule("FI 10s", duration_s=20.0)
    out = tmp_path / "does_not_exist" / "x.png"
    with pytest.raises(FileNotFoundError):
        render_timeline(tl, out)


@pytest.mark.integration
@pytest.mark.parametrize(
    "schedule",
    [
        "FI 30-s",
        "Conc(FI 30-s, VI 30-s)",
        "Mult(Conc(VI 30-s, VI 60-s), Chain(FR 5, FI 30-s), EXT)",
        "Chain(Conc(VI 30-s, VI 60-s), Mult(Conc(FI 30-s, FI 60-s), Conc(FT 20-s, VT 45-s)), EXT)",
    ],
)
def test_lane_names_and_title_stay_clear_of_the_frame(
    schedule: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    figures = []
    monkeypatch.setattr(render.plt, "close", figures.append)
    timeline = step_schedule(schedule, duration_s=300.0, seed=3)
    render_timeline(timeline, tmp_path / "out.png")
    monkeypatch.undo()
    (fig,) = figures
    (ax,) = fig.axes
    fig.canvas.draw()  # savefig measured the text at its own resolution
    frame = ax.get_window_extent()
    names = [t for t in ax.get_yticklabels() if t.get_text()]
    written = [t.get_text().replace("\n", " ") for t in names]
    assert written == [c or schedule for c in timeline.components()]
    for name in names:
        box = name.get_window_extent()
        assert box.x1 < frame.x0, f"{name.get_text()} reaches into the frame"
        assert box.x0 >= 0, f"{name.get_text()} is cut off"
    boxes = [name.get_window_extent() for name in names]
    assert all(low.y1 < high.y0 for low, high in zip(boxes, boxes[1:], strict=False))
    title = ax.title.get_window_extent()
    assert title.x0 >= 0
    assert title.x1 <= fig.bbox.width
    assert title.y1 <= fig.bbox.height
    render.plt.close(fig)
