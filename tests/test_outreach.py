from __future__ import annotations

from types import SimpleNamespace


def _full_profile_dict() -> dict:
    return {
        "full_name": "Ada Lovelace",
        "email": "ada@example.com",
        "target_roles": ["AI Intern"],
        "skills": ["python", "pytorch"],
        "interests": ["llms"],
        "location": "Bengaluru",
        "remote_ok": True,
        "experience_years": 1.0,
        "resume_text": "",
        "projects": ["Auto-Git"],
        "college": "Amrita Vishwa Vidyapeetham",
        "major": "Electronics and Computer Engineering",
        "phone": "+91 9000000000",
        "github_url": "https://github.com/ada",
        "linkedin_url": "https://www.linkedin.com/in/ada/",
    }


def test_full_profile_renders_zero_brackets():
    from outreach import render_outreach

    res = render_outreach(
        _full_profile_dict(), "Sarvam AI", "Hiring Team", "AI Intern", "Python PyTorch LLM"
    )
    assert res["subject"] and res["body"]
    assert "[" not in res["subject"] and "]" not in res["subject"]
    assert "[" not in res["body"] and "]" not in res["body"]
    assert res["placeholders"] == []


def test_empty_profile_lists_needed_fields():
    from outreach import render_outreach

    res = render_outreach({}, "Acme", "Hiring Team", "AI Intern")
    assert "[" in res["body"]
    assert len(res["placeholders"]) > 0
    blob = res["body"].lower() + " ".join(res["placeholders"]).lower()
    assert any(
        k in blob
        for k in ["college", "major", "phone", "github", "linkedin", "your name", "skills"]
    )


def test_cli_end_to_end_to_temp_out_file(tmp_path, monkeypatch):
    monkeypatch.setenv("JOBIEE_HOME", str(tmp_path))
    from profile_store import Profile, save_profile

    p = Profile.from_dict(_full_profile_dict())
    save_profile(p)

    out = tmp_path / "custom-out.md"
    from jobiee import cmd_outreach

    rc = cmd_outreach(
        SimpleNamespace(
            company="Sarvam AI", to="Hiring Team", role="AI Intern", jd="", out=str(out)
        )
    )
    assert rc == 0
    text = out.read_text(encoding="utf-8")
    assert "Sarvam AI" in text
    assert "Ada Lovelace" in text
    assert "[" not in text


def test_cli_default_out_sanitized(tmp_path, monkeypatch):
    monkeypatch.setenv("JOBIEE_HOME", str(tmp_path))
    from profile_store import Profile, save_profile

    save_profile(Profile.from_dict(_full_profile_dict()))
    monkeypatch.chdir(tmp_path)
    from jobiee import cmd_outreach

    rc = cmd_outreach(
        SimpleNamespace(company="Sarvam AI", to="Hiring Team", role="AI Intern", jd="", out="")
    )
    assert rc == 0
    assert (tmp_path / "outreach-sarvam-ai.md").exists()
