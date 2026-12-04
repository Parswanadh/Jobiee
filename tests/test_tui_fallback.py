"""TUI fallback tests — pure helpers + no-TTY/opentui fallback to cmd_jobs."""

from __future__ import annotations

import types

import jobiee_tui


def test_format_job_row_markers():
    job = {"title": "AI/ML Intern", "company": "Sarvam AI", "match_score": 90, "matched": ["llm"]}
    selected = jobiee_tui.format_job_row(job, selected=True, approved=True)
    assert selected.startswith(">")
    assert "[x]" in selected
    unselected = jobiee_tui.format_job_row(job, selected=False, approved=False)
    assert not unselected.startswith(">")
    assert "[ ]" in unselected


def test_toggle_approved_add_remove():
    assert jobiee_tui.toggle_approved(set(), 2) == {2}
    assert jobiee_tui.toggle_approved({2}, 2) == set()
    # original set unchanged
    start = {1}
    out = jobiee_tui.toggle_approved(start, 2)
    assert out == {1, 2}
    assert start == {1}


def test_cmd_tui_fallback_no_opentui(tmp_path, monkeypatch):
    monkeypatch.setenv("JOBIEE_HOME", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(
        jobiee_tui, "run_tui", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no TTY"))
    )
    from jobiee import cmd_tui

    args = types.SimpleNamespace(top=5, save="")
    assert cmd_tui(args) == 0
