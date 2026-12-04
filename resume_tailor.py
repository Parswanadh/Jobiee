"""Resume tailor: profile + JD -> tailored markdown + score. Works offline.

Uses LLMClient when keys exist, else deterministic fallback so the
product never bricks for a new user without API keys.
"""

from __future__ import annotations

import re


def compose_resume_prompt(profile: dict, jd_text: str) -> str:
    from job_matcher import strip_html

    clean_jd = strip_html(jd_text, max_chars=4000)
    skills = ", ".join(profile.get("skills", [])[:30])
    projects = "; ".join(profile.get("projects", [])[:5]) or "N/A"
    return (
        "You are an expert resume writer for Indian tech internships.\n"
        f"Candidate: {profile.get('full_name', '')} | Target: {profile.get('target_roles', [])}\n"
        f"Skills: {skills}\nProjects: {projects}\n\n"
        f"Job description:\n{clean_jd}\n\n"
        "Return STRICT JSON with keys: professional_summary (2-3 lines), "
        "tailored_projects (1-3 items with title/description), "
        "tailored_skills (list), match_score (0-100), missing_skills (list). "
        "Do not invent employers, degrees, or URLs. ONLY JSON."
    )


def _fallback_tailor(profile: dict, jd_text: str) -> dict:
    name = profile.get("full_name", "Candidate") or "Candidate"
    roles = ", ".join(profile.get("target_roles", [])[:3]) or "Software role"
    skills = profile.get("skills", [])[:15]
    projects = profile.get("projects", [])[:3]
    jd_low = jd_text.lower()
    matched = [s for s in skills if str(s).lower() in jd_low]
    score = int(100 * len(matched) / max(1, len(skills))) if skills else 40
    score = max(35, min(85, score))
    lines = [f"# {name} — Tailored Resume", "", f"Target: {roles}", ""]
    lines.append("## Professional Summary")
    lines.append(
        f"Motivated candidate targeting {roles}. "
        f"Key strengths: {', '.join(skills[:8]) or 'core CS fundamentals'}."
    )
    lines.append("")
    lines.append("## Skills")
    lines.append(", ".join(skills) or "Python, Git, Linux")
    lines.append("")
    if projects:
        lines.append("## Selected Projects (tailored to JD)")
        for p in projects:
            lines.append(f"- **{p}** — reframed toward: {jd_text[:120].strip()}...")
        lines.append("")
    # missing = JD tokens not in profile
    prof_blob = " ".join(skills).lower()
    tokens = sorted(
        set(re.findall(r"[a-z0-9+#.]{2,}", jd_low)) - set(re.findall(r"[a-z0-9+#.]{2,}", prof_blob))
    )
    stop = {"and", "the", "for", "with", "you", "our", "will", "have", "from", "role"}
    missing = [t for t in tokens if t not in stop][:15]
    return {
        "markdown": "\n".join(lines),
        "match_score": score,
        "missing_skills": missing,
        "mode": "fallback",
    }


def _has_any_key() -> bool:
    """True if any LLM key is configured. Avoids slow doomed network calls offline."""
    try:
        from pipeline.env_loader import (
            get_deepseek_api_key,
            get_gemini_key,
            get_nvidia_api_key,
        )

        return bool(get_gemini_key() or get_nvidia_api_key() or get_deepseek_api_key())
    except Exception:
        return False


def tailor_resume(profile: dict, jd_text: str, model: str = "nim") -> dict:
    """Return {markdown, match_score, missing_skills, mode}."""
    if not jd_text.strip():
        raise ValueError("JD text is empty")
    # Route via zero-keys router first (caps: score 300, tailor 1200). Falls back offline.
    try:
        from model_router import cap_for_task, generate

        raw, mode = generate(compose_resume_prompt(profile, jd_text), task="tailor", model=model)
        _cap = cap_for_task("tailor")
        from shared.utils import parse_json

        data = parse_json(raw)
        if isinstance(data, dict) and (data.get("professional_summary") or data.get("markdown")):
            md = data.get("markdown") or (
                f"# {profile.get('full_name', 'Candidate')}\n\n"
                f"{data.get('professional_summary', '')}\n\n"
                f"Skills: {', '.join(data.get('tailored_skills', []) or profile.get('skills', [])[:15])}"
            )
            return {
                "markdown": str(md)[:12000],
                "match_score": int(data.get("match_score", 60)),
                "missing_skills": list(data.get("missing_skills", []))[:15],
                "mode": f"llm:{mode}",
            }
    except Exception:
        pass
    if not _has_any_key():
        # No keys configured: skip the doomed network call (was ~8s hang), go straight to fallback.
        return _fallback_tailor(profile, jd_text)
    try:
        from pipeline.llm import get_client
        from shared.utils import parse_json

        client = get_client()
        raw = client.generate(compose_resume_prompt(profile, jd_text), model=model, max_tokens=1200)
        data = parse_json(raw)
        if isinstance(data, dict) and (data.get("professional_summary") or data.get("markdown")):
            md = data.get("markdown") or (
                f"# {profile.get('full_name', 'Candidate')}\n\n"
                f"{data.get('professional_summary', '')}\n\n"
                f"Skills: {', '.join(data.get('tailored_skills', []) or profile.get('skills', [])[:15])}"
            )
            return {
                "markdown": str(md)[:12000],
                "match_score": int(data.get("match_score", 60)),
                "missing_skills": list(data.get("missing_skills", []))[:15],
                "mode": "llm",
            }
    except Exception:
        pass
    return _fallback_tailor(profile, jd_text)
