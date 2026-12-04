"""
SCOPE: Senior engineers at top AI/hardware companies by GitHub org membership.
Finds Staff/Principal/Senior engineers employed at target company orgs.
Non-overlap with github.py: github.py finds INDEPENDENT devs by repo topic.
This finds EMPLOYEES by org membership. A person at NVIDIA who only has
private repos won't appear in github.py but WILL appear here if org is listed.
"""

import logging
import re
from typing import Optional

import requests

logger = logging.getLogger(__name__)

TARGET_ORGS = [
    "google", "nvidia", "meta", "apple", "microsoft", "amd", "intel",
    "openai", "anthropic", "cohere", "mistralai", "huggingface",
    "qualcomm", "arm", "tenstorrent", "cerebras", "groq",
    "sambanova", "graphcore", "dmatrix-ai",
]

SENIOR_ROLE_SIGNALS = [
    "senior", "staff", "principal", "distinguished", "fellow",
    "lead", "architect", "manager", "head of", "vp ",
]


def _headers() -> dict:
    headers = {"Accept": "application/vnd.github.v3+json"}
    try:
        from pipeline.env_loader import get_github_token
        token = get_github_token()
        if token:
            headers["Authorization"] = f"Bearer {token}"
    except Exception:
        pass
    return headers


def _is_senior_employee(data: dict) -> bool:
    company = (data.get("company") or "").lower()
    bio = (data.get("bio") or "").lower()
    combined = f"{company} {bio}"
    has_senior_role = any(t in combined for t in SENIOR_ROLE_SIGNALS)
    return has_senior_role and data.get("public_repos", 0) >= 2


def _extract_role(data: dict) -> str:
    bio = data.get("bio") or ""
    for prefix in [
        "Senior ", "Staff ", "Principal ", "Distinguished ", "Lead ",
        "Manager ", "Architect ", "Head of ", "VP ", "Director ",
        "CTO ", "Chief ", "Fellow ",
    ]:
        if prefix.lower() in bio.lower():
            m = re.search(rf'{prefix}[^,\n.]*', bio, re.IGNORECASE)
            if m:
                return m.group().strip()
    return "Senior Engineer"


def search_org(org: str, per_page: int = 30) -> list[dict]:
    """Search members of a GitHub org who have senior role signals."""
    members = []
    try:
        resp = requests.get(
            f"https://api.github.com/orgs/{org}/members",
            params={"per_page": per_page},
            headers=_headers(),
            timeout=10,
        )
        if resp.status_code != 200:
            logger.warning(f"GitHub org API error {resp.status_code} for {org}")
            return members
        for member in resp.json():
            detail = _fetch_member_detail(member["login"], org)
            if detail:
                members.append(detail)
    except Exception as e:
        logger.error(f"Failed to search org {org}: {e}")
    return members


def _fetch_member_detail(login: str, org: str) -> Optional[dict]:
    try:
        resp = requests.get(
            f"https://api.github.com/users/{login}",
            headers=_headers(),
            timeout=10,
        )
        if resp.status_code != 200:
            return None
        data = resp.json()
        # ponytail: org members should be real people
        if data.get("type") != "User":
            return None
        if not _is_senior_employee(data):
            return None
        followers = data.get("followers", 0)
        return {
            "full_name": data.get("name") or login,
            "email": data.get("email") or "",
            "company": data.get("company") or org,
            "role": _extract_role(data),
            "expertise_tags": f"org:{org}",
            "tier": 3 if followers < 500 else 2,
            "source": "github_org",
            "profile_url": data["html_url"],
            "social_blog": data.get("blog") or "",
            "social_twitter": data.get("twitter_username") or "",
        }
    except Exception as e:
        logger.error(f"Failed to fetch member {login}@{org}: {e}")
        return None


def discover(limit: int = 100) -> list[dict]:
    results = []
    for org in TARGET_ORGS:
        if len(results) >= limit:
            break
        logger.info(f"[github_org] org={org}")
        for m in search_org(org):
            results.append(m)
            if len(results) >= limit:
                break
    return results
