"""Search GitHub users by topic keywords. Public API, no auth needed for rate-limited search."""

import requests
import time
import logging
from typing import Optional

logger = logging.getLogger(__name__)

GITHUB_TOPICS = [
    "langgraph", "rtl-design", "verilog", "pytorch",
    "llm-agents", "edge-ai", "silicon-design", "computer-vision",
]


def search_users_by_topic(topic: str, per_page: int = 30, max_pages: int = 2) -> list[dict]:
    users = []
    for page in range(1, max_pages + 1):
        try:
            resp = requests.get(
                "https://api.github.com/search/users",
                params={"q": topic, "per_page": per_page, "page": page},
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
                detail = _fetch_user_detail(item["login"])
                if detail:
                    users.append(detail)
            time.sleep(1)
        except Exception as e:
            logger.error(f"GitHub search failed for topic={topic}: {e}")
            break
    return users


def _fetch_user_detail(login: str) -> Optional[dict]:
    try:
        resp = requests.get(
            f"https://api.github.com/users/{login}",
            headers={"Accept": "application/vnd.github.v3+json"},
            timeout=10,
        )
        if resp.status_code != 200:
            return None
        data = resp.json()
        return {
            "full_name": data.get("name") or login,
            "email": data.get("email") or "",
            "company": data.get("company") or "",
            "role": "GitHub Developer",
            "expertise_tags": ", ".join(GITHUB_TOPICS),
            "tier": 3,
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
        logger.info(f"Searching GitHub topic: {topic}")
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
