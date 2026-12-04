"""Measured token harness: 10 JDs, offline, deterministic.

Estimates tokens as chars/4 (standard rough factor). Measures:
- strip_html shrink on HTML-heavy JDs (target -70%)
- prompt IN sizes for score (cap 300) and tailor (cap 1200) paths
- fallback tailor OUT sizes
- dedupe effect on a duplicated list

Run: python scripts/measure_tokens.py
"""

from __future__ import annotations

import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from job_matcher import dedupe_jobs, score_job, strip_html  # noqa: E402
from resume_tailor import _fallback_tailor, compose_resume_prompt  # noqa: E402

PROFILE = {
    "full_name": "Measure User",
    "target_roles": ["AI/ML Intern", "Backend Intern"],
    "skills": ["python", "pytorch", "llm", "nlp", "fastapi", "docker", "git", "linux"],
    "projects": ["chatbot", "vision-kit"],
    "interests": ["llm"],
}

PLAIN_JDS = [
    "AI/ML Intern needed in Bengaluru. Must know Python and PyTorch for LLM fine-tuning. Stipend provided.",
    "Backend Intern (FastAPI, Docker, Postgres) for API platform. Remote friendly. 6 months.",
    "Computer Vision Intern: OpenCV, edge cameras, Python. Onsite Bengaluru.",
    "Data Science Intern: Pandas, SQL, ML models for retail analytics. Mumbai.",
    "RTL Design Intern: Verilog, embedded C, robotics hardware. Bengaluru.",
]

_CSS = ".x{color:red}" + ".y{margin:0}" * 60
_JSONLD = '{"@context":"https://schema.org","x":"y"},' * 40
_HTML_HEAD = (
    "<html><head><title>__T__ Jobs</title><style>" + _CSS + "</style>"
    '<script type="application/ld+json">' + _JSONLD + "</script>"
    "<script>var x=1;track();analytics();</script></head>"
    "<body><nav>Home|Jobs|About|Contact|Login|Signup|Pricing|Blog|Help</nav><header>Site header ads banner</header>"
    "<main><h1>__T__</h1><p>__D__</p></main>"
    "<aside>Recommended jobs widget links widget links</aside><footer>copyright privacy terms cookies</footer></body></html>"
)


def _html(t: str, d: str) -> str:
    return _HTML_HEAD.replace("__T__", t).replace("__D__", d)

HTML_JDS = [
    _html("ML Intern", "Python PyTorch LLM internship in Bengaluru with stipend. " * 20),
    _html("Backend", "FastAPI Docker Postgres API role, remote friendly. " * 20),
    _html("Vision", "OpenCV edge cameras Python onsite Bengaluru. " * 20),
]

LONG_JDS = [
    "Senior AI Engineer role. " + "Python PyTorch Kubernetes AWS GCP responsibilities. " * 80,
    "Full-stack JD. " + "React FastAPI Postgres Docker CI requirements and benefits. " * 80,
]

JDS = PLAIN_JDS + HTML_JDS + LONG_JDS
assert len(JDS) == 10


def est(chars: int) -> int:
    return chars // 4


def main() -> int:
    print(f"{'jd':>3} {'raw':>6} {'stripped':>8} {'shrink%':>7} {'scoreIN':>7} {'tailorIN':>8} {'tailorOUT':>9} {'score':>5}")
    rows = []
    for i, jd in enumerate(JDS):
        stripped = strip_html(jd)
        shrink = 100.0 * (1 - len(stripped) / max(1, len(jd)))
        score_prompt = f"Rate 0-100 fit: {stripped[:1500]}"
        tailor_prompt = compose_resume_prompt(PROFILE, jd)
        out = _fallback_tailor(PROFILE, jd)
        s, _ = score_job(PROFILE, {"title": f"job{i}", "company": "c", "description": jd, "tags": ""})
        rows.append({
            "raw": len(jd), "stripped": len(stripped), "shrink": shrink,
            "score_in": len(score_prompt), "tailor_in": len(tailor_prompt),
            "tailor_out": len(out["markdown"]), "score": s,
        })
        print(f"{i:>3} {len(jd):>6} {len(stripped):>8} {shrink:>6.1f}% {len(score_prompt):>7} {len(tailor_prompt):>8} {len(out['markdown']):>9} {s:>5}")

    html_shrink = statistics.mean(r["shrink"] for r in rows[5:8])
    print(f"\nHTML-heavy mean shrink: {html_shrink:.1f}% (target >=70%)")
    print(f"score IN est tokens: mean {est(int(statistics.mean(r['score_in'] for r in rows)))} max {est(max(r['score_in'] for r in rows))} (cap 300)")
    print(f"tailor IN est tokens: mean {est(int(statistics.mean(r['tailor_in'] for r in rows)))} max {est(max(r['tailor_in'] for r in rows))} (cap 1200)")
    print(f"tailor OUT est tokens: mean {est(int(statistics.mean(r['tailor_out'] for r in rows)))} max {est(max(r['tailor_out'] for r in rows))}")

    dupes = [{"title": "AI/ML Intern!!", "company": "Sarvam AI", "url": "https://x.ai/j?utm_source=y", "description": d} for d in JDS[:5]]
    dupes += [{"title": "ai ml intern", "company": "sarvam-ai", "url": "https://x.ai/j", "description": d} for d in JDS[:5]]
    print(f"dedupe: {len(dupes)} -> {len(dedupe_jobs(dupes))} (duplicates never hit LLM)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
