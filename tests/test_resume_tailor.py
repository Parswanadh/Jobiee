from resume_tailor import tailor_resume


def test_tailor_offline_fallback():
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
