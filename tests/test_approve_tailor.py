import json
import types

from fastapi.testclient import TestClient

KEYS = ("OPENCODE_API_KEY", "GEMINI_API_KEYS", "NVIDIA_API_KEY", "DEEPSEEK_API_KEY", "OPENAI_API_KEY")


def _isolate(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("JOBFINDER_HOME", str(tmp_path / ".jobfinder"))
    for k in KEYS:
        monkeypatch.delenv(k, raising=False)
    import model_router
    import pipeline.llm as llm

    def _boom(*a, **k):
        raise RuntimeError("offline: zero keys")

    monkeypatch.setattr(model_router, "generate", _boom)
    monkeypatch.setattr(llm, "get_client", _boom)


def _seed():
    from profile_store import Profile, save_profile

    p = Profile(
        full_name="Test Candidate",
        email="test@example.com",
        target_roles=["AI/ML Intern", "Backend Intern"],
        skills=["python", "pytorch", "llm", "nlp", "fastapi", "docker"],
        interests=["llm", "robotics"],
        location="Bengaluru",
        projects=["chatbot"],
    )
    save_profile(p)
    return p.to_dict()


def _jd_for(job):
    # mirrors copyApproved(): title @ company: description, pasted to Tailor tab
    return f"{job['title']} @ {job['company']}: {job.get('description', '')}"[:3000]


def test_cli_approve_tailor(tmp_path, monkeypatch):
    _isolate(tmp_path, monkeypatch)
    profile = _seed()
    from jobfinder import cmd_jobs, cmd_tailor

    out = tmp_path / "ranked.json"
    assert cmd_jobs(types.SimpleNamespace(top=5, live=False, out=str(out))) == 0
    ranked = json.loads(out.read_text(encoding="utf-8"))
    assert len(ranked) == 5
    scores = [j["match_score"] for j in ranked]
    assert scores == sorted(scores, reverse=True)
    top = max(ranked, key=lambda j: j["match_score"])
    jd = _jd_for(top)
    assert jd.strip()
    jd_file = tmp_path / "jd.txt"
    jd_file.write_text(jd, encoding="utf-8")
    md_file = tmp_path / "tailored.md"
    assert cmd_tailor(types.SimpleNamespace(jd=str(jd_file), out=str(md_file))) == 0
    assert md_file.read_text(encoding="utf-8").strip() != ""
    from resume_tailor import tailor_resume

    res = tailor_resume(profile, jd)
    assert res["markdown"].strip() != ""
    assert isinstance(res["match_score"], int)
    assert res["mode"] == "fallback"


def test_api_parity(tmp_path, monkeypatch):
    _isolate(tmp_path, monkeypatch)
    _seed()
    from app.main import app

    c = TestClient(app)
    r = c.get("/api/jobs/matched", params={"top": 5})
    assert r.status_code == 200
    jobs = r.json()["jobs"]
    assert len(jobs) == 5
    top = max(jobs, key=lambda j: j["match_score"])
    jd = _jd_for(top)
    r2 = c.post("/api/tailor", json={"jd": jd})
    assert r2.status_code == 200
    body = r2.json()
    assert body["markdown"].strip() != ""
    assert isinstance(body["match_score"], int)
    assert body["mode"] == "fallback"
