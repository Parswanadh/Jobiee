"""
SCOPE: Auto-discovers career/team pages on any company website via Playwright.
Non-overlap: Only people listed on company career/team pages.
Dynamically discovers companies from 3 sources in parallel each run:
  1. config.py KNOWN_AI_COMPANIES_BANGALORE (curated list, 70+)
  2. SQLite dev_company_map + incubators (from GitHub org discovery)
  3. Web search (DuckDuckGo) for new AI/hardware companies
"""

import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote_plus, urljoin

import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

from shared.utils import clean_email

logger = logging.getLogger(__name__)

CAREER_KEYWORDS = ["career", "jobs", "join", "team", "about", "people"]
COMPANY_SEARCH_QUERIES = [
    "AI startup India site:linkedin.com/company",
    "generative AI company India careers",
    "machine learning startup India jobs",
    "AI hardware startup India careers",
    "deep learning company India team",
    "RTL design company India careers",
]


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
            {
                "full_name": n,
                "email": list(emails)[0] if emails else "",
                "_contact_note": "email is page-level, not guaranteed per-person",
            }
            for n in names[:10]
        ]
    except Exception as e:
        logger.warning(f"Failed to scrape {url}: {e}")
        return []


# ── Company discovery sources ────────────────────────────────────────────


def _known_companies() -> list[dict]:
    """Companies from config.py curated list."""
    from pipeline.config import KNOWN_AI_COMPANIES_BANGALORE
    return [{"name": c["name"], "website": c.get("website", "")}
            for c in KNOWN_AI_COMPANIES_BANGALORE if c.get("website")]


def _db_companies() -> list[dict]:
    """Companies from SQLite dev_company_map + incubators."""
    try:
        from pipeline.db import DB
        db = DB()
        rows = db.conn.execute(
            "SELECT DISTINCT company_name FROM dev_company_map WHERE company_name != ''"
        ).fetchall()
        inc_rows = db.conn.execute(
            "SELECT name, application_url FROM incubators"
        ).fetchall()
        db.close()

        companies = []
        for r in rows:
            name = r[0]
            companies.append({"name": name, "website": f"https://www.{name.lower().replace(' ', '')}.com"})
        for r in inc_rows:
            name = r[0]
            url = r[1] or ""
            companies.append({"name": name, "website": url})
        return companies
    except Exception as e:
        logger.warning(f"DB company discovery failed: {e}")
        return []


def _web_search_companies() -> list[dict]:
    """Discover new companies via DuckDuckGo search."""
    companies = []
    seen_names = set()
    for query in COMPANY_SEARCH_QUERIES:
        try:
            url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
            resp = requests.get(url, timeout=10)
            if resp.status_code != 200:
                continue
            soup = BeautifulSoup(resp.text, "lxml")
            for div in soup.select("div.result"):
                try:
                    a_el = div.select_one("a.result__url")
                    if not a_el:
                        continue
                    title = a_el.get_text(strip=True)
                    href = a_el["href"]
                    # Extract company name from title (before first - | :)
                    name = title.split(" - ")[0].split(" | ")[0].split(" : ")[0].strip()
                    # Clean domain suffixes
                    for suf in [".com", ".in", ".ai", ".org", ".io", ".tech"]:
                        if name.lower().endswith(suf):
                            name = name[: -len(suf)].strip()
                    if not name or len(name) < 3 or name.lower() in seen_names:
                        continue
                    # Resolve DuckDuckGo redirect
                    real_link = href
                    if "uddg=" in href:
                        from urllib.parse import parse_qs, unquote, urlparse
                        qs = parse_qs(urlparse(href).query)
                        real_link = unquote(qs.get("uddg", [""])[0])
                    seen_names.add(name.lower())
                    companies.append({"name": name[:60], "website": real_link if real_link.startswith("http") else ""})
                except Exception:
                    pass
        except Exception as e:
            logger.warning(f"Web search failed for {query}: {e}")
    return companies


# ── Orchestrator ─────────────────────────────────────────────────────────


def discover(limit: int = 50) -> list[dict]:
    """Discover senior devs from company career pages.

    Runs 3 company discovery sources in parallel:
      1. config.py KNOWN_AI_COMPANIES_BANGALORE (curated)
      2. SQLite DB (from GitHub org discovery)
      3. DuckDuckGo web search (new companies)
    """
    logger.info("[career] Discovering companies from 3 parallel sources...")

    all_companies = []

    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {
            pool.submit(_known_companies): "known",
            pool.submit(_db_companies): "db",
            pool.submit(_web_search_companies): "web",
        }
        for future in as_completed(futures):
            src = futures[future]
            try:
                result = future.result()
                logger.info(f"[career] {src}: {len(result)} companies")
                all_companies.extend(result)
            except Exception as e:
                logger.warning(f"[career] {src} failed: {e}")

    # Dedup by website
    seen_websites = set()
    deduped = []
    for c in all_companies:
        w = c.get("website", "").strip().rstrip("/")
        if w and w not in seen_websites:
            seen_websites.add(w)
            deduped.append(c)

    logger.info(f"[career] Total unique companies: {len(deduped)} (from {len(all_companies)} raw)")

    # ponytail: Playwright crawl is slow — limit to 10 per run
    import random
    random.shuffle(deduped)
    to_crawl = deduped[:min(10, limit)]

    results = []
    for company in to_crawl:
        if len(results) >= limit:
            break
        name = company.get("name", "Unknown")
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
