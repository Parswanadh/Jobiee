from profile_store import Profile


def test_profile_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("JOBIEE_HOME", str(tmp_path))
    from profile_store import load_profile, save_profile

    p = Profile(full_name="Ada", email="a@x.com", target_roles=["AI Intern"], skills=["python"])
    save_profile(p)
    q = load_profile()
    assert q.full_name == "Ada"
    assert "python" in q.skills


def test_legacy_shape():
    from profile_store import Profile

    legacy = {
        "personal_info": {"full_name": "B", "email": "b@x.com"},
        "target_role": "ML Intern",
        "skills": {"languages": ["Python"]},
        "projects": [{"title": "P1"}],
    }
    p = Profile.from_dict(legacy)
    assert p.full_name == "B"
    assert "Python" in p.skills


def test_naive_skills_short_tokens_need_word_boundaries():
    from profile_store import naive_skills_from_text

    # 'c' inside 'basic'/'Chicago', 'go' inside 'Django' must NOT match
    assert "c" not in naive_skills_from_text("Worked on basic logistics in Chicago")
    assert "go" not in naive_skills_from_text("Built APIs with Django and MongoDB")
    # standalone mentions must still match
    found = naive_skills_from_text("C programming with Python and Docker")
    assert "c" in found and "python" in found and "docker" in found
