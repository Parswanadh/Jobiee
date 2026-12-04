"""Jobiee dashboard: profile, jobs, tailor, dev pipeline."""

import asyncio
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Query, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, StreamingResponse

PROGRESS_FILE = os.environ.get(
    "PIPELINE_PROGRESS_FILE",
    os.path.join(tempfile.gettempdir(), "pipeline_progress.jsonl"),
)

DB_PATH = Path(__file__).parent.parent / "data" / "outreach.db"

app = FastAPI(title="Jobiee")


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


@app.get("/api/stats")
def stats():
    try:
        conn = _db()
        dev_count = conn.execute("SELECT COUNT(*) FROM devs").fetchone()[0]
        inc_count = conn.execute("SELECT COUNT(*) FROM incubators").fetchone()[0]
        tier_counts = dict(conn.execute(
            "SELECT tier, COUNT(*) FROM devs WHERE outreach_status='pending' GROUP BY tier"
        ).fetchall() or [])
        last_scraped = conn.execute(
            "SELECT MAX(scraped_at) FROM (SELECT scraped_at FROM devs UNION SELECT scraped_at FROM incubators)"
        ).fetchone()[0] or "never"
        conn.close()
    except Exception:
        return {
            "dev_count": 0,
            "incubator_count": 0,
            "tier_counts": {"1": 0, "2": 0, "3": 0},
            "last_run": "never",
        }
    return {
        "dev_count": dev_count,
        "incubator_count": inc_count,
        "tier_counts": {"1": tier_counts.get(1, 0), "2": tier_counts.get(2, 0), "3": tier_counts.get(3, 0)},
        "last_run": last_scraped,
    }


@app.get("/api/devs")
def list_devs(
    tier: int = Query(None, description="Filter by tier (1-3)"),
    q: str = Query("", description="Search name, company, or email"),
    limit: int = Query(100, ge=1, le=500),
):
    try:
        conn = _db()
        sql = "SELECT * FROM devs WHERE 1=1"
        params = []
        if tier:
            sql += " AND tier=?"
            params.append(tier)
        if q:
            sql += " AND (full_name LIKE ? OR company LIKE ? OR email LIKE ?)"
            like = f"%{q}%"
            params.extend([like, like, like])
        sql += " ORDER BY tier, full_name LIMIT ?"
        params.append(limit)
        rows = conn.execute(sql, params).fetchall()
        conn.close()
        return [dict(r) for r in rows]
    except Exception:
        # Zero-keys story: missing DB / locked DB / any outage -> empty list (200), never traceback.
        return []


@app.get("/api/incubators")
def list_incubators(
    type: str = Query(None, alias="type"),
    limit: int = Query(100, ge=1, le=500),
):
    try:
        conn = _db()
        sql = "SELECT * FROM incubators WHERE 1=1"
        params = []
        if type:
            sql += " AND type=?"
            params.append(type)
        sql += " ORDER BY name LIMIT ?"
        params.append(limit)
        rows = conn.execute(sql, params).fetchall()
        conn.close()
        return [dict(r) for r in rows]
    except Exception:
        # Zero-keys story: missing DB / locked DB / any outage -> empty list (200), never traceback.
        return []


@app.post("/api/pipeline")
def trigger_pipeline():
    """Trigger dry-run in background with progress file."""
    try:
        # Clear old progress
        with open(PROGRESS_FILE, "w") as f:
            f.write("")
        env = os.environ.copy()
        env["PIPELINE_PROGRESS_FILE"] = PROGRESS_FILE
        subprocess.Popen(
            # ponytail: full pipeline, no limits. Progress shown via SSE.
            [sys.executable, "-m", "core.cli", "--stages", "discover-dev,discover-incubators"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
        )
        return {"status": "started"}
    except Exception as e:
        # Zero-keys story: missing DB / rate limits / missing Playwright must
        # never become a traceback/500 — keep 200 with the existing
        # {"status": ..., "detail": ...} shape plus a friendly note.
        raw = str(e) or e.__class__.__name__
        low = raw.lower()
        if "playwright" in low or "browser" in low:
            msg = "Pipeline needs Playwright/network — Jobiee core (Profile/Jobs/Tailor) works fully offline."
        elif "rate" in low or "429" in raw or "limit" in low or "quota" in low:
            msg = "Pipeline rate-limited — try again later. Jobiee core (Profile/Jobs/Tailor) works fully offline."
        else:
            msg = f"Pipeline unavailable ({raw}) — Jobiee core (Profile/Jobs/Tailor) works fully offline."
        return {"status": "error", "detail": msg, "note": msg}


@app.get("/api/pipeline/events")
async def pipeline_events(request: Request):
    """SSE stream of pipeline progress. Reads JSON lines from progress file."""

    async def event_stream():
        last_size = 0
        sent_idle = False
        while True:
            if await request.is_disconnected():
                break
            try:
                size = os.path.getsize(PROGRESS_FILE)
                if size > last_size:
                    sent_idle = False
                    with open(PROGRESS_FILE) as f:
                        f.seek(last_size)
                        new_data = f.read()
                    last_size = size
                    for line in new_data.strip().split("\n"):
                        if line.strip():
                            yield f"data: {line}\n\n"
                elif not sent_idle:
                    sent_idle = True
                    yield f"data: {json.dumps({'stage': 'pipeline', 'status': 'running', 'message': 'workers active...'})}\n\n"
            except FileNotFoundError:
                if not sent_idle:
                    sent_idle = True
                    yield f"data: {json.dumps({'stage': 'pipeline', 'status': 'running', 'message': 'starting workers...'})}\n\n"
            await asyncio.sleep(3)

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.get("/")
def index():
    return FileResponse(Path(__file__).parent / "index.html")


@app.get("/api/profile")
def get_profile():
    from profile_store import load_profile

    return load_profile().to_dict()


@app.post("/api/profile")
async def save_profile_api(request: Request):
    from profile_store import Profile, save_profile

    data = await request.json()
    p = Profile.from_dict(data)
    save_profile(p)
    return {"status": "saved", "profile": p.to_dict()}


@app.post("/api/upload-resume")
async def upload_resume(file: UploadFile = File(...)):
    import os
    import tempfile

    from profile_store import (
        extract_text_from_pdf,
        load_profile,
        naive_skills_from_text,
        save_profile,
    )

    suffix = Path(file.filename or "resume.pdf").suffix or ".pdf"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        text = extract_text_from_pdf(tmp_path)
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass
    if not text:
        return JSONResponse({"status": "error", "detail": "Could not parse PDF (install pypdf?)"}, status_code=400)
    p = load_profile()
    p.resume_text = text[:15000]
    p.skills = sorted(set(p.skills) | set(naive_skills_from_text(text)))[:40]
    save_profile(p)
    return {"status": "ok", "chars": len(text), "skills": p.skills[:15], "profile": p.to_dict()}


@app.get("/api/jobs/matched")
def matched_jobs(top: int = Query(20, ge=1, le=100)):
    from job_matcher import rank_jobs
    from jobiee import _sample_jobs
    from profile_store import load_profile

    profile = load_profile().to_dict()
    return {"profile": {"full_name": profile.get("full_name", ""), "target_roles": profile.get("target_roles", [])}, "jobs": rank_jobs(profile, _sample_jobs(), top_n=top)}


@app.post("/api/tailor")
async def tailor_api(request: Request):
    from profile_store import load_profile
    from resume_tailor import tailor_resume

    try:
        data = await request.json()
    except Exception:
        return JSONResponse({"status": "error", "detail": "invalid JSON body"}, status_code=400)
    if not isinstance(data, dict):
        return JSONResponse({"status": "error", "detail": "invalid JSON body"}, status_code=400)
    jd = str(data.get("jd", "") or "")
    if not jd.strip():
        return JSONResponse({"status": "error", "detail": "jd required"}, status_code=400)
    try:
        profile = load_profile().to_dict()
    except Exception:
        profile = {}
    if not isinstance(profile, dict):
        profile = {}
    try:
        res = tailor_resume(profile, jd)
    except ValueError as e:
        return JSONResponse({"status": "error", "detail": str(e) or "jd required"}, status_code=400)
    except Exception:
        # Missing/odd profile skills must still return fallback contract, never 500.
        from resume_tailor import _fallback_tailor

        try:
            res = _fallback_tailor(profile, jd)
        except Exception:
            res = {
                "markdown": "# Tailored Resume\n\nUnavailable — try again.",
                "match_score": 40,
                "missing_skills": [],
                "mode": "fallback",
            }
    if not isinstance(res, dict):
        res = {
            "markdown": str(res),
            "match_score": 40,
            "missing_skills": [],
            "mode": "fallback",
        }
    res.setdefault("markdown", "# Tailored Resume\n\nUnavailable — try again.")
    res.setdefault("match_score", 40)
    res.setdefault("missing_skills", [])
    res.setdefault("mode", "fallback")
    return res


@app.get("/api/tailor/download")
def tailor_download(jd: str = Query("", description="JD text (URL-encoded, short)")):
    from profile_store import load_profile
    from resume_tailor import tailor_resume

    if not jd.strip():
        return PlainTextResponse("pass ?jd=...", status_code=400)
    res = tailor_resume(load_profile().to_dict(), jd)
    return PlainTextResponse(res["markdown"], media_type="text/markdown")
