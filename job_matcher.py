"""Job matching: profile -> ranked jobs. Pure functions, no network, no globals."""

from __future__ import annotations

import html as html_module
import re


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9+#.]{2,}", text.lower()))


def strip_html(html_text: str, max_chars: int = 3500) -> str:
    """HTML -> plain text for LLM. Pure, no network. Target -70% chars."""
    if not html_text:
        return ""
    if "<" not in html_text:
        return re.sub(r"\s+", " ", html_text).strip()[:max_chars]
    try:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html_text, "lxml")
        for tag in soup(["script", "style", "nav", "header", "footer", "aside", "noscript", "svg"]):
            tag.decompose()
        text = soup.get_text(separator=" ")
    except Exception:
        text = re.sub(r"(?s)<script.*?</script>|<style.*?</style>|<!--.*?-->", " ", html_text)
        text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", html_module.unescape(text)).strip()
    return text[:max_chars]


def _norm_text(s: object) -> str:
    s = str(s or "").lower().strip()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _norm_url(u: str) -> str:
    u = str(u or "").lower().split("#")[0].rstrip("/")
    return re.sub(r"[?&](utm_[^=&]*|fbclid|gclid)=[^&]*", "", u).rstrip("?&")


def dedupe_jobs(jobs: list[dict]) -> list[dict]:
    """Dedupe by URL + normalized title+company. Keep first. Run before LLM."""
    seen_urls, seen_keys, out = set(), set(), []
    for j in jobs:
        url_key = _norm_url(str(j.get("url") or ""))
        tc_key = f"{_norm_text(j.get('title'))}|{_norm_text(j.get('company'))}"
        if (url_key and url_key in seen_urls) or (tc_key != "|" and tc_key in seen_keys):
            continue
        if url_key:
            seen_urls.add(url_key)
        if tc_key != "|":
            seen_keys.add(tc_key)
        out.append(j)
    return out


def two_stage_score(
    profile: dict,
    jobs: list[dict],
    llm_fn=None,
    cheap_min: int = 20,
    cheap_top_k: int = 30,
    llm_top_k: int = 10,
) -> list[dict]:
    """Stage1 cheap filter, Stage2 LLM-last on survivors only."""
    uniq = dedupe_jobs([{**j, "description": strip_html(str(j.get("description", "")))} for j in jobs])
    cheap = []
    for j in uniq:
        s, m = score_job(profile, j)
        if s >= cheap_min:
            cheap.append({**j, "match_score": s, "matched": m})
    cheap.sort(key=lambda x: x["match_score"], reverse=True)
    cand = cheap[:cheap_top_k][:llm_top_k]
    if llm_fn is None:
        for j in cand:
            j["final_score"] = j["match_score"]
        return cand + [{**j, "final_score": j["match_score"]} for j in cheap[len(cand):]]
    for j in cand:
        try:
            raw = llm_fn(f"Rate 0-100 fit: {j.get('title','')} {str(j.get('description',''))[:1500]}")
            m = re.search(r"\d+", str(raw))
            j["llm_score"] = int(m.group()) if m else None
        except Exception:
            j["llm_score"] = None
        base = j["llm_score"] if j["llm_score"] is not None else j["match_score"]
        j["final_score"] = round(0.4 * j["match_score"] + 0.6 * base)
    cand.sort(key=lambda x: x["final_score"], reverse=True)
    return cand + [{**j, "final_score": j["match_score"]} for j in cheap[len(cand):]]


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
