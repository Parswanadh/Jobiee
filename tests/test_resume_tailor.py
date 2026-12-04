from resume_tailor import tailor_resume


def test_tailor_offline_fallback(monkeypatch):
    import model_router

    # Hermetic offline: no keys, no CLI-detected mode, no network, no subscription spend.
    monkeypatch.setattr(model_router, "resolve_mode", lambda: "offline")
    for k in ["OPENCODE_API_KEY", "DEEPSEEK_API_KEY", "GEMINI_API_KEYS", "NVIDIA_API_KEY"]:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("DEEPSEEK_BASE_URL", "")
    profile = {
        "full_name": "Test User",
        "target_roles": ["AI Intern"],
        "skills": ["python", "pytorch"],
        "projects": ["Project A"],
    }
    jd = "We need Python and PyTorch for LLM internship in Bengaluru"
    res = tailor_resume(profile, jd)
    assert res["markdown"]
    assert 0 <= res["match_score"] <= 100
    assert isinstance(res["missing_skills"], list)


def test_tailor_rejects_empty():
    import pytest

    with pytest.raises(ValueError):
        tailor_resume({"full_name": "x"}, "   ")
