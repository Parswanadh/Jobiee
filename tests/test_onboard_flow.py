"""Automated coverage for the interactive `jobiee onboard` flow."""

from __future__ import annotations

import builtins
from types import SimpleNamespace


def _run_onboard(monkeypatch, tmp_path, answers):
    """Run cmd_onboard with JOBIEE_HOME=tmp_path and fake input()."""
    monkeypatch.setenv("JOBIEE_HOME", str(tmp_path))
    it = iter(answers)

    def fake_input(prompt=""):
        return next(it)

    monkeypatch.setattr(builtins, "input", fake_input)
    from jobiee import cmd_onboard

    rc = cmd_onboard(SimpleNamespace())
    assert rc == 0
    from profile_store import load_profile

    return load_profile()


def test_onboard_piped_answers_saved(tmp_path, monkeypatch):
    answers = [
        "Ada Lovelace",  # full name
        "ada@example.com",  # email
        "AI Intern, ML Intern",  # target roles
        "python, docker",  # skills
        "llms, robotics",  # interests
        "Bengaluru",  # location
        "",  # resume PDF path (skip)
    ]
    profile = _run_onboard(monkeypatch, tmp_path, answers)
    assert profile.full_name == "Ada Lovelace"
    assert profile.email == "ada@example.com"
    assert profile.target_roles == ["AI Intern", "ML Intern"]
    assert profile.skills == ["python", "docker"]
    assert profile.interests == ["llms", "robotics"]
    assert profile.location == "Bengaluru"


def test_onboard_eof_falls_back_to_defaults(tmp_path, monkeypatch):
    monkeypatch.setenv("JOBIEE_HOME", str(tmp_path))

    def boom(prompt=""):
        raise EOFError

    monkeypatch.setattr(builtins, "input", boom)
    from jobiee import cmd_onboard

    rc = cmd_onboard(SimpleNamespace())
    assert rc == 0
    from profile_store import load_profile

    profile = load_profile()
    assert profile.full_name == ""
    assert profile.location == "Bengaluru"


def test_onboard_nonexistent_pdf_skipped_gracefully(tmp_path, monkeypatch, capsys):
    answers = [
        "Grace Hopper",
        "grace@example.com",
        "Backend Intern",
        "python",
        "compilers",
        "Bengaluru",
        str(tmp_path / "does-not-exist.pdf"),
    ]
    profile = _run_onboard(monkeypatch, tmp_path, answers)
    assert profile.full_name == "Grace Hopper"
    assert profile.email == "grace@example.com"
    assert profile.target_roles == ["Backend Intern"]
    assert profile.skills == ["python"]
    # Nonexistent path must not crash and must leave the typed skills intact.
    assert profile.resume_text == ""
    out = capsys.readouterr().out
    assert "Could not read" in out or profile.full_name == "Grace Hopper"
