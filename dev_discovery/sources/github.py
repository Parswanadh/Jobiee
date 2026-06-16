"""Search GitHub for senior engineers / staff / principal / head / vp / cto by topic."""

import re
import requests
import time
import logging
from typing import Optional

logger = logging.getLogger(__name__)

SENIOR_TITLES = [
    "senior", "staff", "principal", "distinguished", "fellow",
    "head of", "vp", "vice president", "director", "cto",
    "chief", "founder", "co-founder", "lead", "architect",
    "manager", "technical lead",
]

GITHUB_TOPICS = [
    "langgraph", "rtl-design", "verilog", "pytorch",
    "llm-agents", "edge-ai", "silicon-design", "computer-vision",
]


def _is_senior_profile(data: dict) -> bool:
    bio = (data.get("bio") or "").lower()
    company = (data.get("company") or "").lower()
    combined = f"{bio} {company}"
    return any(t in combined for t in SENIOR_TITLES) or data.get("followers", 0) > 100


def _extract_role(data: dict) -> str:
    bio = data.get("bio") or ""
    for t in ["Chief ", "VP ", "Vice President ", "Director ", "Head of ",
              "Principal ", "Distinguished ", "Staff ", "Senior ", "Founder ",
              "CTO ", "Co-founder ", "Lead "]:
        if t.lower() in bio.lower():
            match = re.search(rf'{t}[^,\n.]*', bio, re.IGNORECASE)
            if match:
                return match.group().strip()
    return "Senior Engineer"


def search_users_by_topic(topic: str, per_page: int = 30, max_pages: int = 2) -> list[dict]:
    users = []
    qualifiers = f"followers:>100 repos:>5"
    for page in range(1, max_pages + 1):
        try:
            resp = requests.get(
                "https://api.github.com/search/users",
                params={"q": f"{topic} {qualifiers}", "per_page": per_page, "page": page},
                headers={"Accept": "application/vnd.github.v3+json"},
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
            time.sleep(1)
        except Exception as e:
            logger.error(f"GitHub search failed for topic={topic}: {e}")
            break
    return users


def _fetch_user_detail(login: str, topic: str = "") -> Optional[dict]:
    try:
        resp = requests.get(
            f"https://api.github.com/users/{login}",
            headers={"Accept": "application/vnd.github.v3+json"},
            timeout=10,
        )
        if resp.status_code != 200:
            return None
        data = resp.json()
        if not _is_senior_profile(data):
            return None
        return {
            "full_name": data.get("name") or login,
            "email": data.get("email") or "",
            "company": data.get("company") or "",
            "role": _extract_role(data),
            "expertise_tags": f"{topic}",
            "tier": 2 if data.get("followers", 0) > 500 else 3,
            "source": "github",
            "profile_url": data["html_url"],
        }
    except Exception as e:
        logger.error(f"Failed to fetch user detail for {login}: {e}")
        return None


def discover(limit: int = 100) -> list[dict]:
    seen = set()
    results = []
    for topic in GITHUB_TOPICS:
        if len(results) >= limit:
            break
        logger.info(f"Searching GitHub senior profiles for topic: {topic}")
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
