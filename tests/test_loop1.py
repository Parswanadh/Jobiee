from job_matcher import dedupe_jobs, strip_html, two_stage_score
from model_router import cap_for_task, get_session_id, resolve_mode


def test_strip_html_removes_tags_and_shrinks():
    html = "<html><nav>menu</nav><script>x()</script><h1>ML Intern</h1><p>Python PyTorch</p></html>" * 50
    out = strip_html(html)
    assert "<" not in out and "ML Intern" in out
    assert len(out) < 0.3 * len(html)


def test_strip_html_passthrough_truncates():
    assert strip_html("plain JD", 4) == "plai"


def test_dedupe_same_url_utm():
    j = {"title": "A", "company": "C", "url": "https://x.ai/j?utm_source=y", "description": "d"}
    assert len(dedupe_jobs([j, {**j}])) == 1


def test_dedupe_normalized_title_company():
    a = {"title": "AI/ML Intern!!", "company": "Sarvam AI", "url": "", "description": "d"}
    b = {"title": "ai ml intern", "company": "sarvam-ai ", "url": "", "description": "d"}
    assert len(dedupe_jobs([a, b])) == 1


def test_two_stage_llm_only_survivors():
    profile = {"skills": ["python"], "target_roles": [], "interests": []}
    jobs = [
        {"title": "B", "company": "B", "description": "python docker", "tags": "", "url": ""},
        {"title": "A", "company": "A", "description": "tally excel", "tags": "", "url": ""},
    ]
    calls = []
    f = lambda p: (calls.append(p), "85")[1]  # noqa: E731
    ranked = two_stage_score(profile, jobs, llm_fn=f, cheap_min=20, llm_top_k=5)
    assert len(calls) == 1 and "python" in calls[0] and ranked[0]["company"] == "B"


def test_caps():
    assert cap_for_task("score") == 300
    assert cap_for_task("tailor") == 1200
    assert get_session_id() == get_session_id()


def test_router_offline_no_keys(monkeypatch):
    for k in ["OPENCODE_API_KEY", "DEEPSEEK_API_KEY", "GEMINI_API_KEYS", "NVIDIA_API_KEY"]:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("DEEPSEEK_BASE_URL", "")
    monkeypatch.setattr("shutil.which", lambda x: None)
    # no opencode auth file
    monkeypatch.setattr("pathlib.Path.exists", lambda self: False)
    # simulate fresh clone: no keys in env_loader either
    monkeypatch.setattr("pipeline.env_loader.get_gemini_key", lambda: "")
    monkeypatch.setattr("pipeline.env_loader.get_nvidia_api_key", lambda: "")
    assert resolve_mode() == "offline"
    # offline tailor still works
    from resume_tailor import tailor_resume

    res = tailor_resume({"full_name": "T", "target_roles": ["AI"], "skills": ["python"], "projects": []}, "python JD")
    assert res["markdown"] and res["mode"] == "fallback"


def test_tailor_caps_max_tokens(monkeypatch):
    import resume_tailor

    seen = {}

    def fake_generate(prompt, task="default", model=""):
        seen["task"] = task
        from model_router import cap_for_task

        assert cap_for_task(task) <= 1200
        raise RuntimeError("force fallback")

    monkeypatch.setattr("model_router.generate", fake_generate)
    res = resume_tailor.tailor_resume({"full_name": "T", "skills": ["python"], "target_roles": [], "projects": []}, "python role")
    assert seen["task"] == "tailor" and res["mode"] == "fallback"


def test_router_codex_sub_detect_and_exec(monkeypatch):
    import model_router

    for k in ["OPENCODE_API_KEY", "DEEPSEEK_API_KEY", "GEMINI_API_KEYS", "NVIDIA_API_KEY", "OPENAI_API_KEY"]:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("DEEPSEEK_BASE_URL", "")
    # fake codex binary only — no claude, no auth file, no keys
    monkeypatch.setattr("shutil.which", lambda x: "/tmp/fakebin/codex" if x == "codex" else None)
    monkeypatch.setattr("pathlib.Path.exists", lambda self: False)
    monkeypatch.setattr("pipeline.env_loader.get_gemini_key", lambda: "")
    monkeypatch.setattr("pipeline.env_loader.get_nvidia_api_key", lambda: "")
    assert model_router.resolve_mode() == "codex_sub"

    import subprocess

    def fake_run(cmd, **kwargs):
        assert cmd[:3] == ["codex", "exec", "--skip-git-repo-check"]

        class R:
            returncode = 0
            stdout = "CODEX-OK"
            stderr = ""

        return R()

    monkeypatch.setattr(subprocess, "run", fake_run)
    text, mode = model_router.generate("hello", task="score")
    assert mode == "codex_sub" and text == "CODEX-OK"
