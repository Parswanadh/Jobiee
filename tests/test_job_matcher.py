from job_matcher import rank_jobs, score_job


def test_score_prefers_matching():
    profile = {"skills": ["python", "pytorch"], "target_roles": ["AI/ML Intern"], "interests": []}
    good = {
        "title": "AI/ML Intern",
        "company": "X",
        "description": "python pytorch llm",
        "tags": "",
    }
    bad = {"title": "Accountant", "company": "Y", "description": "tally excel", "tags": ""}
    s_good, _ = score_job(profile, good)
    s_bad, _ = score_job(profile, bad)
    assert s_good > s_bad
    assert 0 <= s_good <= 100


def test_rank_sorted():
    profile = {"skills": ["python"], "target_roles": [], "interests": []}
    jobs = [
        {"title": "A", "company": "A", "description": "java", "tags": ""},
        {"title": "B", "company": "B", "description": "python docker", "tags": ""},
    ]
    ranked = rank_jobs(profile, jobs, top_n=2)
    assert ranked[0]["company"] == "B"
