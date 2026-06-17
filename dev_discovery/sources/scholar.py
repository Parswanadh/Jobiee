"""
SCOPE: Academic researchers via Semantic Scholar API.
Finds authors by paper keyword search, extracts emails + affiliations + citation counts.
Non-overlap: Only academics/researchers with published papers.
Semantic Scholar free API: 1 req/s, no key required for low volume.
"""

import logging
import time

import requests

logger = logging.getLogger(__name__)

SCHOLAR_KEYWORDS = [
    "edge AI accelerator", "RTL design", "LLM agent",
    "silicon compiler", "hardware-software co-design",
    "ternary quantization", "attention mechanism hardware",
    "generative AI systems", "neuromorphic computing",
]

BASE_URL = "https://api.semanticscholar.org/graph/v1"


def search_papers(keyword: str, limit: int = 20, retries: int = 3) -> list[dict]:
    """Search papers by keyword, return author details. Retries on 429 with backoff."""
    authors_seen = {}
    for attempt in range(retries):
        try:
            resp = requests.get(
                f"{BASE_URL}/paper/search",
                params={"query": keyword, "limit": min(limit, 100), "fields": "title,authors"},
                timeout=15,
            )
            if resp.status_code == 429:
                wait = 10 * (attempt + 1)
                logger.warning(f"[scholar] 429 for {keyword}, waiting {wait}s (attempt {attempt+1}/{retries})")
                time.sleep(wait)
                continue
            if resp.status_code != 200:
                logger.warning(f"Semantic Scholar API error {resp.status_code} for {keyword}")
                return list(authors_seen.values())

            papers = resp.json().get("data", [])
            for paper in papers:
                for author in paper.get("authors", []):
                    author_id = author.get("authorId")
                    if not author_id or author_id in authors_seen:
                        continue
                    detail = _fetch_author_detail(author_id, keyword)
                    if detail:
                        authors_seen[author_id] = detail
                time.sleep(1.1)  # intra-paper rate limit
            break  # success, exit retry loop
        except Exception as e:
            logger.error(f"Semantic Scholar search failed for {keyword}: {e}")
            break

    return list(authors_seen.values())


def _fetch_author_detail(author_id: str, keyword: str) -> dict | None:
    """Fetch full author profile with email, affiliation, citation stats."""
    try:
        resp = requests.get(
            f"{BASE_URL}/author/{author_id}",
            params={
                "fields": "name,affiliation,email,homepage,citationCount,hIndex,paperCount",
            },
            timeout=10,
        )
        if resp.status_code != 200:
            return None
        data = resp.json()
        name = data.get("name", "")
        if not name:
            return None
        # Determine seniority from citation count
        citations = data.get("citationCount", 0) or 0
        tier = 1 if citations > 1000 else 2 if citations > 100 else 3
        return {
            "full_name": name,
            "email": data.get("email") or "",
            "company": data.get("affiliation") or "",
            "role": "Researcher",
            "expertise_tags": keyword,
            "tier": tier,
            "source": "semantic_scholar",
            "profile_url": f"https://www.semanticscholar.org/author/{author_id}",
            "social_blog": data.get("homepage") or "",
        }
    except Exception as e:
        logger.error(f"Failed to fetch author {author_id}: {e}")
        return None


def discover(limit: int = 50) -> list[dict]:
    """Search Semantic Scholar by all keywords. 3s delay between keywords for rate limiting."""
    results = []
    seen_emails = set()
    for kw in SCHOLAR_KEYWORDS:
        if len(results) >= limit:
            break
        logger.info(f"[scholar] keyword={kw}")
        if len(results) >= limit:
            break
        for author in search_papers(kw):
            email = author.get("email", "").lower()
            if email and email in seen_emails:
                continue
            if email:
                seen_emails.add(email)
            results.append(author)
            if len(results) >= limit:
                break
        time.sleep(3)
    return results
