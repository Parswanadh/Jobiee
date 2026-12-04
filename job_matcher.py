"""Job matching: profile -> ranked jobs. Pure functions, no network, no globals."""

from __future__ import annotations

import re


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9+#.]{2,}", text.lower()))


def score_job(profile: dict, job: dict) -> tuple[int, list[str]]:
    """Score 0-100. Returns (score, matched_keywords)."""
    skills = [str(s).lower() for s in (profile.get("skills") or [])]
    roles = [str(r).lower() for r in (profile.get("target_roles") or [])]
    interests = [str(i).lower() for i in (profile.get("interests") or [])]
    keywords = [k for k in skills + roles + interests if k.strip()]
    if not keywords:
        return 0, []
    blob = " ".join(
        [
            str(job.get("title", "")),
            str(job.get("company", "")),
            str(job.get("description", "")),
            str(job.get("tags", "")),
        ]
    ).lower()
    matched = sorted({k for k in keywords if k and k in blob})
    # coverage of profile keywords + title bonus
    base = int(100 * len(matched) / max(1, len(set(keywords))))
    title = str(job.get("title", "")).lower()
    bonus = 0
    for r in roles:
        if r and r.split()[0] in title:
            bonus = 10
            break
    return min(100, base + bonus), matched


def rank_jobs(profile: dict, jobs: list[dict], top_n: int = 20) -> list[dict]:
    scored = []
    for j in jobs:
        score, matched = score_job(profile, j)
        scored.append({**j, "match_score": score, "matched": matched})
    scored.sort(key=lambda x: x["match_score"], reverse=True)
    return scored[:top_n]


def missing_skills(profile: dict, jd_text: str) -> list[str]:
    """Skills mentioned in JD but absent from profile."""
    prof_blob = " ".join([str(s) for s in (profile.get("skills") or [])]).lower()
    tokens = sorted(_tokens(jd_text) - _tokens(prof_blob))
    # keep plausible skill-like tokens
    common = {"and", "the", "for", "with", "you", "our", "will", "have", "from"}
    return [t for t in tokens if t not in common][:20]
