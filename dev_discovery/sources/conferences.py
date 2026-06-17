"""
SCOPE: Research paper authors by arXiv keyword.
Finds active academic/industry researchers in target domains.
Non-overlap: Only people discoverable via paper authorship.
Does NOT look at GitHub profiles (github.py) or company orgs (github_orgs.py).
A paper author who also has a GitHub will be deduped later by email if available.
"""

import logging
import re
import time

import requests

logger = logging.getLogger(__name__)

ARXIV_KEYWORDS = [
    "edge AI accelerator", "RTL design", "LLM agent",
    "silicon compiler", "hardware-software co-design",
    "ternary quantization", "attention mechanism hardware",
]


def search_arxiv(keyword: str, max_results: int = 20) -> list[dict]:
    devs = []
    try:
        resp = requests.get(
            "https://export.arxiv.org/api/query",
            params={
                "search_query": f"all:{keyword}",
                "start": 0,
                "max_results": max_results,
            },
            headers={"Accept": "application/xml"},
            timeout=15,
        )
        if resp.status_code != 200:
            return devs
        authors = re.findall(r"<author>.*?<name>(.*?)</name>.*?</author>", resp.text, re.DOTALL)
        seen = set()
        for author in authors:
            name = author.strip()
            if name and name not in seen:
                seen.add(name)
                devs.append({
                    "full_name": name,
                    "email": "",
                    "company": "",
                    "role": "Researcher",
                    "expertise_tags": keyword,
                    "tier": 2,
                    "source": "arxiv",
                    "profile_url": f"https://arxiv.org/search/?query={keyword.replace(' ', '+')}&searchtype=all",
                })
                if len(devs) >= 5:
                    break
    except Exception as e:
        logger.error(f"arXiv search failed for {keyword}: {e}")
    return devs


def discover(limit: int = 50) -> list[dict]:
    results = []
    seen = set()
    for kw in ARXIV_KEYWORDS:
        if len(results) >= limit:
            break
        for dev in search_arxiv(kw):
            key = dev["full_name"].lower().strip()
            if key in seen:
                continue
            seen.add(key)
            results.append(dev)
            if len(results) >= limit:
                break
        time.sleep(3)  # rate limit between keywords
    return results
