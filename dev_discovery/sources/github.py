"""
SCOPE: Independent senior engineers by tech topic on GitHub.
Finds capable-but-not-famous devs (followers 50-500) with senior titles in bio.
Non-overlap: Only people discoverable via GitHub repo topic search.
Does NOT look at company org membership (handled by github_orgs.py).
"""

import logging
import re
import time
from typing import Optional

import requests

logger = logging.getLogger(__name__)

SENIOR_SIGNALS = [
    "senior", "staff", "principal", "distinguished", "fellow",
    "head of", "vp ", "vice president", "director", "cto",
    "chief", "founder", "co-founder", "lead", "architect",
    "manager", "technical lead",
]

GITHUB_TOPICS = [
    "langgraph", "rtl-design", "verilog", "pytorch",
    "llm-agents", "edge-ai", "silicon-design", "computer-vision",
]


def _headers() -> dict:
    headers = {"Accept": "application/vnd.github.v3+json"}
    token = None
    try:
        from pipeline.env_loader import get_github_token
        token = get_github_token()
    except Exception:
        pass
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _is_senior(data: dict) -> bool:
    bio = (data.get("bio") or "").lower()
    company = (data.get("company") or "").lower()
    combined = f"{bio} {company}"
    return (
        any(t in combined for t in SENIOR_SIGNALS)
        and data.get("followers", 0) >= 50
        and data.get("followers", 0) <= 500
        and data.get("public_repos", 0) >= 3
    )


def _extract_role(data: dict) -> str:
    bio = data.get("bio") or ""
    for prefix in [
        "Chief ", "VP ", "Vice President ", "Director ", "Head of ",
        "Principal ", "Distinguished ", "Staff ", "Senior ", "Founder ",
        "CTO ", "Co-founder ", "Lead ", "Architect ",
    ]:
        if prefix.lower() in bio.lower():
            m = re.search(rf'{prefix}[^,\n.]*', bio, re.IGNORECASE)
            if m:
                return m.group().strip()
    company = data.get("company") or ""
    return f"Senior Engineer{' at ' + company if company else ''}"


def search_users_by_topic(topic: str, per_page: int = 30, max_pages: int = 2) -> list[dict]:
    """Search GitHub for users with senior signals + topic expertise. Returns detailed profiles."""
    users = []
    qualifiers = "followers:50..500 repos:>3"
    for page in range(1, max_pages + 1):
        try:
            resp = requests.get(
                "https://api.github.com/search/users",
                params={"q": f"{topic} {qualifiers}", "per_page": per_page, "page": page},
                headers=_headers(),
                timeout=10,
            )
            if resp.status_code != 200:
                logger.warning(f"GitHub API error {resp.status_code} for topic={topic}")
                break
            items = resp.json().get("items", [])
            if not items:
                break
            for item in items:
                detail = _fetch_user_detail(item["login"], topic)
                if detail:
                    users.append(detail)
            time.sleep(0.5)
        except Exception as e:
            logger.error(f"GitHub search failed for topic={topic}: {e}")
            break
    return users


def _fetch_user_detail(login: str, topic: str = "") -> Optional[dict]:
    try:
        resp = requests.get(
            f"https://api.github.com/users/{login}",
            headers=_headers(),
            timeout=10,
        )
        if resp.status_code != 200:
            return None
        data = resp.json()
        # ponytail: filter org accounts, only real people
        if data.get("type") != "User":
            return None
        if not _is_senior(data):
            return None
        return {
            "full_name": data.get("name") or login,
            "email": data.get("email") or "",
            "company": data.get("company") or "",
            "role": _extract_role(data),
            "expertise_tags": topic,
            "tier": 3,
            "source": "github",
            "profile_url": data["html_url"],
            "social_blog": data.get("blog") or "",
            "social_twitter": data.get("twitter_username") or "",
        }
    except Exception as e:
        logger.error(f"Failed to fetch {login}: {e}")
        return None


def discover(limit: int = 100) -> list[dict]:
    seen = set()
    results = []
    for topic in GITHUB_TOPICS:
        if len(results) >= limit:
            break
        logger.info(f"[github] topic={topic} followers=50..500")
        for dev in search_users_by_topic(topic):
            email = dev.get("email", "")
            if email and email in seen:
                continue
            if email:
                seen.add(email)
            results.append(dev)
            if len(results) >= limit:
                break
    return results
