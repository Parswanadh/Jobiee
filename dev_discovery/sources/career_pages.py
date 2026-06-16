"""
SCOPE: Company team/career pages via Playwright.
Finds senior engineers listed on specific company websites.
Non-overlap: Only people listed on company career/team pages.
Did not find via GitHub topic search or paper authorship.
"""

import re
import os
import sys
import logging
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from scraper import clean_email

logger = logging.getLogger(__name__)

TARGET_COMPANIES = [
    {"name": "Ati Motors", "team_url": "https://www.atimotors.com/team"},
    {"name": "Sarvam AI", "team_url": "https://www.sarvam.ai/team"},
    {"name": "Yellow.ai", "team_url": "https://yellow.ai/company/"},
]


def _find_emails_in_page(html: str) -> list[str]:
    emails = set()
    for match in re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,7}\b', html):
        cleaned = clean_email(match)
        if cleaned:
            emails.add(cleaned)
    return list(emails)


def _extract_names(html: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    names = []
    for tag in soup.select("h2, h3, h4, .name, .member-name, .team-member"):
        text = tag.get_text(strip=True)
        if text and len(text.split()) >= 2 and len(text) < 60:
            names.append(text)
    return names


def discover_company(company: dict) -> list[dict]:
    team_url = company.get("team_url", "")
    if not team_url:
        return []

    devs = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(team_url, timeout=20000)
            page.wait_for_load_state("networkidle")
            html = page.content()
            browser.close()

        emails = _find_emails_in_page(html)
        names = _extract_names(html)

        for name in names[:10]:
            devs.append({
                "full_name": name,
                "email": emails[0] if emails else "",
                "company": company["name"],
                "role": "Senior Engineer",
                "expertise_tags": "",
                "tier": 2,
                "source": "career_page",
                "profile_url": team_url,
            })
    except Exception as e:
        logger.error(f"Failed to crawl {company['name']}: {e}")
    return devs


def discover(limit: int = 30) -> list[dict]:
    results = []
    for c in TARGET_COMPANIES:
        if len(results) >= limit:
            break
        devs = discover_company(c)
        results.extend(devs)
    return results
