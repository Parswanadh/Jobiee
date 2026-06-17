"""FastAPI dashboard for bangalore_ai_scraper pipeline data."""

import os, sys
import json
import time
import subprocess
import sqlite3
import tempfile
import asyncio
from pathlib import Path
from fastapi import FastAPI, Query, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse

PROGRESS_FILE = os.environ.get(
    "PIPELINE_PROGRESS_FILE",
    os.path.join(tempfile.gettempdir(), "pipeline_progress.jsonl"),
)

DB_PATH = Path(__file__).parent.parent / "data" / "outreach.db"

app = FastAPI(title="Bangalore AI Scraper Dashboard")


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


@app.get("/api/stats")
def stats():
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


@app.get("/api/incubators")
def list_incubators(
    type: str = Query(None, alias="type"),
    limit: int = Query(100, ge=1, le=500),
):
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
            # ponytail: career_pages is slow (Playwright). Run through CLI for progress tracking.
            [sys.executable, "-m", "core.cli", "--stages", "discover-dev", "--limit", "3"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
        )
        return {"status": "started"}
    except Exception as e:
        return JSONResponse({"status": "error", "detail": str(e)}, status_code=500)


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
