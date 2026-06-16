"""
SCOPE: Auto-discovers career/team pages on any company website via Playwright.
Non-overlap: Only people listed on company career/team pages.
Dynamically crawls any company website -- no hardcoded URL list.
"""

import re
import logging
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

from shared.utils import clean_email

logger = logging.getLogger(__name__)

CAREER_KEYWORDS = ["career", "jobs", "join", "team", "about", "people"]


def _find_career_page_url(base_url: str) -> str | None:
    """Crawl one company homepage, find career/team page URL."""
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(base_url, timeout=15000)
            page.wait_for_load_state("domcontentloaded")
            links = page.eval_on_selector_all(
                "a[href]",
                "els => els.map(e => ({href: e.href, text: e.innerText.toLowerCase()}))",
            )
            browser.close()

        for link in links:
            text = link.get("text", "")
            href = link.get("href", "")
            if any(kw in text or kw in href.lower() for kw in CAREER_KEYWORDS):
                return href

        from urllib.parse import urljoin

        return urljoin(base_url, "/careers")
    except Exception as e:
        logger.warning(f"Failed to crawl {base_url}: {e}")
        return None


def _scrape_page_for_people(url: str) -> list[dict]:
    """Scrape a career/team page for names and emails."""
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(url, timeout=15000)
            page.wait_for_load_state("domcontentloaded")
            html = page.content()
            browser.close()

        soup = BeautifulSoup(html, "lxml")
        text = soup.get_text()

        emails = set()
        for match in re.findall(
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,7}\b', text
        ):
            cleaned = clean_email(match)
            if cleaned:
                emails.add(cleaned)

        names = []
        for tag in soup.select(
            "h2, h3, h4, .name, .member-name, .team-member, .employee-name"
        ):
            t = tag.get_text(strip=True)
            if t and len(t.split()) >= 2 and len(t) < 60:
                names.append(t)

        return [
            {"full_name": n, "email": list(emails)[0] if emails else ""}
            for n in names[:10]
        ]
    except Exception as e:
        logger.warning(f"Failed to scrape {url}: {e}")
        return []


def discover(limit: int = 50) -> list[dict]:
    """Discover senior devs from company career pages.

    Reads company list from config.py KNOWN_AI_COMPANIES_BANGALORE.
    Auto-discovers career/team page URL for each company.
    """
    from config import KNOWN_AI_COMPANIES_BANGALORE

    results = []
    for company in KNOWN_AI_COMPANIES_BANGALORE:
        if len(results) >= limit:
            break
        name = company.get("name", "")
        website = company.get("website", "")
        if not website:
            continue
        logger.info(f"[career] {name}")
        career_url = _find_career_page_url(website)
        if not career_url:
            continue
        people = _scrape_page_for_people(career_url)
        for p in people:
            p["company"] = name
            p["role"] = "Senior Engineer"
            p["expertise_tags"] = ""
            p["tier"] = 2
            p["source"] = "career_page"
            p["profile_url"] = career_url
            results.append(p)

    return results
