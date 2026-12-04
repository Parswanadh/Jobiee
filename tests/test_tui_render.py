"""Headless TUI render tests — App via opentui test renderer, no TTY.

Uses ``jobiee_tui.build_app`` + ``opentui.test_render`` (no real terminal,
no ``render()`` call), asserting the shipped component tree shows the
profile name and both job titles.
"""

from __future__ import annotations

import asyncio

import pytest

opentui = pytest.importorskip("opentui")

import jobiee_tui  # noqa: E402 — after pytest.importorskip guard

PROFILE = {"full_name": "Ada Lovelace"}

SAMPLE_JOBS = [
    {"title": "AI/ML Intern", "company": "Sarvam AI", "match_score": 90, "matched": ["llm"]},
    {"title": "Backend Engineer", "company": "Acme", "match_score": 80, "matched": ["python"]},
]


def _render_frame(app, width: int = 120, height: int = 24) -> str:
    """Render one headless frame and return its plain text."""

    async def _main() -> str:
        setup = await opentui.test_render(app, {"width": width, "height": height})
        try:
            return setup.capture_char_frame()
        finally:
            setup.destroy()

    return asyncio.run(_main())


def test_app_renders_header_and_job_titles(monkeypatch):
    """Headless run path: no TTY, real render() never called."""
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    monkeypatch.setattr(
        opentui,
        "render",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("real render() must not run")),
    )
    app, _state = jobiee_tui.build_app(PROFILE, SAMPLE_JOBS)
    frame = _render_frame(app)
    assert PROFILE["full_name"] in frame
    for job in SAMPLE_JOBS:
        assert job["title"] in frame


def test_app_header_shows_approved_count():
    app, _state = jobiee_tui.build_app(PROFILE, SAMPLE_JOBS)
    frame = _render_frame(app)
    assert "0/2 approved" in frame
