# Senior Dev Outreach + Incubator Discovery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend existing bangalore_ai_scraper pipeline to support senior-dev networking (GitHub/conference/career-page sourced) and incubator/resource-program discovery. Existing intern outreach pipeline unchanged.

**Architecture:** Dual-track. New `dev_discovery/` and `incubator_discovery/` modules write to SQLite (`data/outreach.db`). `shared/validation/` provides Pydantic-based zero-hallucination mail generation. `env_loader.py` auto-detects alive Gemini keys. NIM Mistral 675B for structured gen.

**Tech Stack:** Python 3.11+, SQLite (stdlib), Pydantic v2, tenacity, Playwright, requests, BeautifulSoup, `google-genai` (key health check only), OpenAI SDK (NIM calls).

---

## File Map

### New files
| File | Purpose |
|------|---------|
| `data/outreach.db` | SQLite database (created at runtime) |
| `db.py` | DB class wrapping sqlite3, parameterized queries |
| `shared/validation/models.py` | Pydantic models for all mail types |
| `shared/validation/verifier.py` | `generate_verified()` with tenacity retry |
| `dev_discovery/__init__.py` | Package init |
| `dev_discovery/orchestrator.py` | Entry point, runs all sources → scorer → dedup → DB |
| `dev_discovery/sources/github.py` | GitHub public API search by topic |
| `dev_discovery/sources/conferences.py` | arXiv / Semantic Scholar author extraction |
| `dev_discovery/sources/career_pages.py` | Playwright crawl company team pages |
| `dev_discovery/scorer.py` | 3-tier classifier via NIM |
| `dev_discovery/dedup.py` | Normalise names, dedup by email |
| `incubator_discovery/__init__.py` | Package init |
| `incubator_discovery/sources.py` | Scrape YC, Startup India, DPIIT, AWS Activate |

### Modified files
| File | Change |
|------|--------|
| `env_loader.py` | ✅ Already done — key health check + auto-filter dead keys |
| `cold_mail_automation.py` | Import `generate_verified`, replace ad-hoc JSON parsing in critical path |
| `global_company_scraper.py` | Replace Windows path with `pathlib.Path.home()` |
| `remote_job_scraper.py` | Replace Windows path with `pathlib.Path.home()` |
| `requirements.txt` | Add `pydantic`, `tenacity`, `playwright` |
| `.gitignore` | Add `data/`, `*.db` |

---

### Task 1: DB Module + Schema

**Files:**
- Create: `db.py`
- Create: `data/` directory (gitkeep)

- [ ] **Step 1: Write `db.py`**

```python
"""SQLite database for Track B (devs, incubators, company mapping)."""

import sqlite3
import os
from datetime import datetime
from pathlib import Path

DB_DIR = Path(__file__).parent / "data"
DB_PATH = DB_DIR / "outreach.db"


def _ensure_db():
    DB_DIR.mkdir(exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


class DB:
    def __init__(self):
        self.conn = _ensure_db()
        self._init_tables()

    def _init_tables(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS devs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE,
                company TEXT,
                role TEXT,
                expertise_tags TEXT,
                tier INTEGER CHECK(tier IN (1,2,3)),
                source TEXT,
                profile_url TEXT,
                scraped_at TEXT,
                outreach_status TEXT DEFAULT 'pending',
                notes TEXT
            );
            CREATE TABLE IF NOT EXISTS incubators (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                type TEXT,
                eligibility TEXT,
                application_url TEXT,
                benefits TEXT,
                deadline TEXT,
                source TEXT,
                scraped_at TEXT
            );
            CREATE TABLE IF NOT EXISTS dev_company_map (
                dev_id INTEGER REFERENCES devs(id),
                company_name TEXT,
                UNIQUE(dev_id, company_name)
            );
        """)
        self.conn.commit()

    def upsert_dev(self, dev: dict) -> int:
        now = datetime.now().isoformat()
        cur = self.conn.execute("""
            INSERT INTO devs(full_name, email, company, role, expertise_tags,
                             tier, source, profile_url, scraped_at)
            VALUES(?,?,?,?,?,?,?,?,?)
            ON CONFLICT(email) DO UPDATE SET
                company=excluded.company,
                role=excluded.role,
                expertise_tags=excluded.expertise_tags,
                tier=excluded.tier,
                scraped_at=excluded.scraped_at
        """, (
            dev["full_name"], dev.get("email", ""), dev.get("company", ""),
            dev.get("role", ""), dev.get("expertise_tags", ""),
            dev.get("tier"), dev.get("source", ""),
            dev.get("profile_url", ""), now,
        ))
        self.conn.commit()
        return cur.lastrowid

    def upsert_incubator(self, inc: dict) -> int:
        now = datetime.now().isoformat()
        cur = self.conn.execute("""
            INSERT INTO incubators(name, type, eligibility, application_url,
                                   benefits, deadline, source, scraped_at)
            VALUES(?,?,?,?,?,?,?,?)
            ON CONFLICT(name) DO UPDATE SET
                type=excluded.type, eligibility=excluded.eligibility,
                benefits=excluded.benefits, deadline=excluded.deadline,
                scraped_at=excluded.scraped_at
        """, (
            inc["name"], inc.get("type", ""), inc.get("eligibility", ""),
            inc.get("application_url", ""), inc.get("benefits", ""),
            inc.get("deadline", ""), inc.get("source", ""), now,
        ))
        self.conn.commit()
        return cur.lastrowid

    def link_dev_to_company(self, dev_id: int, company_name: str):
        self.conn.execute("""
            INSERT OR IGNORE INTO dev_company_map(dev_id, company_name)
            VALUES(?,?)
        """, (dev_id, company_name))
        self.conn.commit()

    def get_pending_devs(self, tier: int = None, limit: int = 50) -> list[dict]:
        sql = "SELECT * FROM devs WHERE outreach_status='pending'"
        params = []
        if tier:
            sql += " AND tier=?"
            params.append(tier)
        sql += " ORDER BY scraped_at DESC LIMIT ?"
        params.append(limit)
        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def update_outreach_status(self, dev_id: int, status: str, notes: str = ""):
        self.conn.execute(
            "UPDATE devs SET outreach_status=?, notes=? WHERE id=?",
            (status, notes, dev_id),
        )
        self.conn.commit()

    def close(self):
        self.conn.close()
```

- [ ] **Step 2: Create `data/` directory + gitkeep**

```bash
mkdir -p data
touch data/.gitkeep
```

- [ ] **Step 3: Add to `.gitignore`**

```
data/*.db
```

- [ ] **Step 4: Commit**

```bash
git add db.py data/.gitkeep .gitignore
git commit -m "feat: add SQLite DB module for dev/incubator track"
```

---

### Task 2: Pydantic Models + Verifier

**Files:**
- Create: `shared/validation/__init__.py`
- Create: `shared/validation/models.py`
- Create: `shared/validation/verifier.py`

- [ ] **Step 1: Create `shared/validation/__init__.py`**

```python
```

- [ ] **Step 2: Create `shared/validation/models.py`**

```python
from pydantic import BaseModel, Field


class SeniorDevMail(BaseModel):
    recipient_name: str
    subject: str = Field(max_length=80)
    body: str = Field(min_length=80, max_length=700)
    projects_matched: list[str] = Field(max_length=2)
    personalization_detail: str


class IncubatorMail(BaseModel):
    recipient_name: str
    subject: str = Field(max_length=80)
    body: str = Field(min_length=80, max_length=700)
    program_name: str


class InternMail(BaseModel):
    recipient_name: str
    subject: str = Field(max_length=80)
    body: str = Field(min_length=80, max_length=700)
    projects_matched: list[str] = Field(max_length=2)


class DevProfile(BaseModel):
    full_name: str
    email: str = ""
    company: str = ""
    role: str = ""
    expertise_tags: str = ""
    tier: int = Field(default=3, ge=1, le=3)
    source: str = ""
    profile_url: str = ""


class IncubatorProfile(BaseModel):
    name: str
    type: str = ""
    eligibility: str = ""
    application_url: str = ""
    benefits: str = ""
    deadline: str = ""
    source: str = ""
```

- [ ] **Step 3: Create `shared/validation/verifier.py`**

```python
"""Generic zero-hallucination verifier: Pydantic + tenacity retry."""

import logging
from pydantic import BaseModel, ValidationError
from tenacity import retry, stop_after_attempt, retry_if_exception_type, before_sleep_log

logger = logging.getLogger(__name__)


def call_nim(prompt: str, model: str = "mistralai/mistral-large-3-675b-instruct-2512") -> str:
    """Single NIM call. Import lazily to avoid startup deps."""
    from openai import OpenAI
    from env_loader import get_nvidia_api_key, get_nvidia_base_url
    client = OpenAI(base_url=get_nvidia_base_url(), api_key=get_nvidia_api_key())
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=2048,
        temperature=0.3,
    )
    return resp.choices[0].message.content.strip()


@retry(
    stop=stop_after_attempt(3),
    retry=retry_if_exception_type(ValidationError),
    before_sleep=before_sleep_log(logger, logging.WARNING),
)
def generate_verified(prompt: str, model_class: type[BaseModel]) -> BaseModel:
    """Call NIM with prompt, parse result into Pydantic model, retry on failure."""
    raw = call_nim(prompt)
    return model_class.model_validate_json(raw)
```

- [ ] **Step 4: Add deps to `requirements.txt`**

```
pydantic>=2.0
tenacity>=8.0
playwright>=1.40
```

- [ ] **Step 5: Commit**

```bash
git add shared/ shared/validation/requirements.txt
git commit -m "feat: add Pydantic models + tenacity verifier for zero-hallucination mail gen"
```

---

### Task 3: GitHub Dev Source

**Files:**
- Create: `dev_discovery/__init__.py`
- Create: `dev_discovery/sources/__init__.py`
- Create: `dev_discovery/sources/github.py`

- [ ] **Step 1: Create package inits**

```bash
mkdir -p dev_discovery/sources
touch dev_discovery/__init__.py
touch dev_discovery/sources/__init__.py
```

- [ ] **Step 2: Create `dev_discovery/sources/github.py`**

```python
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
    """Search GitHub users whose repos mention a topic."""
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
            # Fetch full profile for each user
            for item in items:
                detail = _fetch_user_detail(item["login"])
                if detail:
                    users.append(detail)
            time.sleep(1)  # rate limit courtesy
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
            "expertise_tags": ", ".join(GITHUB_TOPICS),  # will be refined by scorer
            "tier": 3,  # default, scorer upgrades
            "source": "github",
            "profile_url": data["html_url"],
        }
    except Exception as e:
        logger.error(f"Failed to fetch user detail for {login}: {e}")
        return None


def discover(limit: int = 100) -> list[dict]:
    """Run all topic searches, dedup by email, return up to `limit` devs."""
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
```

- [ ] **Step 3: Commit**

```bash
git add dev_discovery/ dev_discovery/sources/github.py
git commit -m "feat: add GitHub dev source by topic search"
```

---

### Task 4: Conference / Paper Dev Source

**Files:**
- Create: `dev_discovery/sources/conferences.py`

- [ ] **Step 1: Create `dev_discovery/sources/conferences.py`**

```python
"""Extract authors from arXiv / Semantic Scholar by keyword."""

import requests
import logging
from typing import Optional

logger = logging.getLogger(__name__)

ARXIV_KEYWORDS = [
    "edge AI accelerator", "RTL design", "LLM agent",
    "silicon compiler", "hardware-software co-design",
    "ternary quantization", "attention mechanism hardware",
]


def search_arxiv(keyword: str, max_results: int = 20) -> list[dict]:
    """Search arXiv, return author details."""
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
        # Parse XML for authors
        import re
        authors = re.findall(r"<author>.*?<name>(.*?)</name>.*?</author>", resp.text, re.DOTALL)
        titles = re.findall(r"<title>(.*?)</title>", resp.text, re.DOTALL)
        # Take first 5 unique authors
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
                    "profile_url": f"https://arxiv.org/search/?query={keyword}&searchtype=all",
                })
                if len(devs) >= 5:
                    break
        time.sleep(3)  # arXiv rate limit
    except Exception as e:
        logger.error(f"arXiv search failed for {keyword}: {e}")
    return devs


def discover(limit: int = 50) -> list[dict]:
    """Run arXiv searches for all keywords."""
    import time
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
    return results
```

- [ ] **Step 2: Commit**

```bash
git add dev_discovery/sources/conferences.py
git commit -m "feat: add arXiv paper author source"
```

---

### Task 5: Career Pages Dev Source (Playwright)

**Files:**
- Create: `dev_discovery/sources/career_pages.py`

- [ ] **Step 1: Create `dev_discovery/sources/career_pages.py`**

```python
"""Crawl company career/team pages for senior dev names + emails."""

import re
import logging
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# Companies with known team pages (seed list from existing curated data)
TARGET_COMPANIES = [
    {"name": "Ati Motors", "team_url": "https://www.atimotors.com/team"},
    {"name": "Sarvam AI", "team_url": "https://www.sarvam.ai/team"},
    {"name": "Yellow.ai", "team_url": "https://yellow.ai/company/"},
]


def _find_emails_in_page(html: str) -> list[str]:
    emails = set()
    for match in re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,7}\b', html):
        # Basic honeypot filter
        if any(k in match.lower() for k in ["jane.doe", "john.doe", "example.com", "yourcompany"]):
            continue
        emails.add(match.lower())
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
    """Scrape one company's team page. Returns dev dicts."""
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
```

- [ ] **Step 2: Commit**

```bash
git add dev_discovery/sources/career_pages.py
git commit -m "feat: add Playwright career page dev source"
```

---

### Task 6: Scorer (3-Tier Classifier)

**Files:**
- Create: `dev_discovery/scorer.py`

- [ ] **Step 1: Create `dev_discovery/scorer.py`**

```python
"""Score discovered devs into 3 tiers using NIM call."""

import logging
from typing import Optional
from shared.validation.verifier import call_nim, generate_verified
from shared.validation.models import DevProfile

logger = logging.getLogger(__name__)

TIER_PROMPT = """You are a tech recruiter scoring senior developer profiles.
Classify this developer into tier 1, 2, or 3:

- Tier 1 (high fame, ~5% reply rate): >5K GitHub stars, >100 paper citations, known founder/VP/C-suite
- Tier 2 (medium fame, ~15-25% reply rate): 500-5K stars, 10-100 citations, senior eng at known AI company
- Tier 3 (low fame high capability, ~30-50% reply rate): <500 stars but strong technical profile

Return ONLY a JSON object: {{"tier": 1|2|3, "reason": "one-line justification"}}

Developer: {name}
Source: {source}
Profile: {profile_url}
Tags: {tags}
"""


def score_dev(dev: dict) -> dict:
    """Call NIM to classify one dev. Returns dev dict with tier set."""
    prompt = TIER_PROMPT.format(
        name=dev.get("full_name", "Unknown"),
        source=dev.get("source", "unknown"),
        profile_url=dev.get("profile_url", ""),
        tags=dev.get("expertise_tags", ""),
    )
    try:
        import json
        raw = call_nim(prompt, model="meta/llama-3.3-70b-instruct")
        data = json.loads(raw)
        dev["tier"] = data.get("tier", 3)
    except Exception as e:
        logger.warning(f"Scorer failed for {dev.get('full_name')}: {e}. Default tier=3.")
        dev["tier"] = 3
    return dev


def score_all(devs: list[dict]) -> list[dict]:
    return [score_dev(d) for d in devs]
```

- [ ] **Step 2: Commit**

```bash
git add dev_discovery/scorer.py
git commit -m "feat: add NIM-based 3-tier dev scorer"
```

---

### Task 7: Dedup + Orchestrator

**Files:**
- Create: `dev_discovery/dedup.py`
- Create: `dev_discovery/orchestrator.py`

- [ ] **Step 1: Create `dev_discovery/dedup.py`**

```python
"""Normalise names, dedup devs by email or normalised name."""

import re


def normalise_name(name: str) -> str:
    name = name.lower().strip()
    name = re.sub(r"\s+", " ", name)
    name = re.sub(r"[^a-z0-9\s]", "", name)
    return name


def dedup(devs: list[dict]) -> list[dict]:
    seen_emails = set()
    seen_names = set()
    result = []
    for d in devs:
        email = d.get("email", "").strip().lower()
        name_key = normalise_name(d.get("full_name", ""))
        if email and email in seen_emails:
            continue
        if name_key and name_key in seen_names:
            continue
        if email:
            seen_emails.add(email)
        if name_key:
            seen_names.add(name_key)
        result.append(d)
    return result
```

- [ ] **Step 2: Create `dev_discovery/orchestrator.py`**

```python
"""Run all dev discovery sources, score, dedup, write to DB."""

import logging
from db import DB
from dev_discovery.dedup import dedup
from dev_discovery.scorer import score_all
from dev_discovery.sources import github, conferences, career_pages

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def run(limit_per_source: int = 50, dry_run: bool = False) -> int:
    logger.info("Starting dev discovery...")

    all_devs = []
    all_devs.extend(github.discover(limit=limit_per_source))
    all_devs.extend(conferences.discover(limit=limit_per_source))
    all_devs.extend(career_pages.discover(limit=limit_per_source))

    logger.info(f"Raw devs before dedup: {len(all_devs)}")
    all_devs = dedup(all_devs)
    logger.info(f"After dedup: {len(all_devs)}")

    all_devs = score_all(all_devs)

    if dry_run:
        for d in all_devs[:10]:
            logger.info(f"  [{d['tier']}] {d['full_name']} — {d.get('email', 'no email')}")
        logger.info(f"Dry run: {len(all_devs)} devs scored, not writing to DB.")
        return len(all_devs)

    db = DB()
    written = 0
    for d in all_devs:
        dev_id = db.upsert_dev(d)
        if d.get("company"):
            db.link_dev_to_company(dev_id, d["company"])
        written += 1
    db.close()

    logger.info(f"Written {written} devs to DB.")
    return written


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int, default=50)
    args = parser.parse_args()
    run(limit_per_source=args.limit, dry_run=args.dry_run)
```

- [ ] **Step 3: Commit**

```bash
git add dev_discovery/dedup.py dev_discovery/orchestrator.py
git commit -m "feat: add dev discovery orchestrator with dedup"
```

---

### Task 8: Incubator Discovery

**Files:**
- Create: `incubator_discovery/__init__.py`
- Create: `incubator_discovery/sources.py`

- [ ] **Step 1: Create package init**

```bash
mkdir -p incubator_discovery
touch incubator_discovery/__init__.py
```

- [ ] **Step 2: Create `incubator_discovery/sources.py`**

```python
"""Scrape incubator and resource program listings."""

import requests
import logging
from bs4 import BeautifulSoup
from db import DB
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)

INCUBATOR_URLS = [
    {"name": "YC Startup School", "url": "https://www.startupschool.org/", "type": "accelerator"},
    {"name": "Startup India", "url": "https://www.startupindia.gov.in/", "type": "government"},
    {"name": "DPIIT Recognition", "url": "https://www.startupindia.gov.in/content/sih/en/startup-scheme.html", "type": "government"},
    {"name": "AWS Activate", "url": "https://aws.amazon.com/activate/", "type": "compute_credits"},
    {"name": "Google for Startups", "url": "https://startup.google.com/", "type": "accelerator"},
    {"name": "NVIDIA Inception", "url": "https://www.nvidia.com/en-us/startups/", "type": "compute_credits"},
]


def scrape_single(entry: dict) -> dict:
    """Fetch one incubator page, extract description + eligibility."""
    try:
        resp = requests.get(entry["url"], timeout=15)
        soup = BeautifulSoup(resp.text, "lxml")
        text = soup.get_text(separator=" ", strip=True)[:500]
        return {
            "name": entry["name"],
            "type": entry["type"],
            "eligibility": text[:300],
            "application_url": entry["url"],
            "benefits": "",
            "deadline": "",
            "source": entry["url"],
        }
    except Exception as e:
        logger.error(f"Failed to scrape {entry['name']}: {e}")
        return {
            "name": entry["name"],
            "type": entry["type"],
            "eligibility": "",
            "application_url": entry["url"],
            "benefits": "",
            "deadline": "",
            "source": entry["url"],
        }


def discover() -> list[dict]:
    results = []
    with ThreadPoolExecutor(max_workers=len(INCUBATOR_URLS)) as pool:
        futures = {pool.submit(scrape_single, e): e["name"] for e in INCUBATOR_URLS}
        for future in as_completed(futures):
            results.append(future.result())
    return results


def run(dry_run: bool = False):
    logger.info("Starting incubator discovery...")
    incs = discover()
    logger.info(f"Found {len(incs)} incubators/programs")

    if dry_run:
        for i in incs:
            logger.info(f"  {i['name']} ({i['type']})")
        return

    db = DB()
    for inc in incs:
        db.upsert_incubator(inc)
    db.close()
    logger.info(f"Written {len(incs)} incubators to DB.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    run(dry_run=args.dry_run)
```

- [ ] **Step 3: Commit**

```bash
git add incubator_discovery/
git commit -m "feat: add incubator discovery module"
```

---

### Task 9: Linux Compatibility Fixes

**Files:**
- Modify: `global_company_scraper.py:17`
- Modify: `remote_job_scraper.py:18`

- [ ] **Step 1: Fix `global_company_scraper.py` Windows path**

Change:
```python
ARTIFACT_DIR = r"C:\Users\parshu\.gemini\antigravity-cli\brain\643ab40b-3c0d-4b8f-88bd-1f579c782cc6"
```
To:
```python
ARTIFACT_DIR = os.path.join(os.path.expanduser("~"), ".gemini", "antigravity-cli", "brain", "643ab40b-3c0d-4b8f-88bd-1f579c782cc6")
```

- [ ] **Step 2: Fix `remote_job_scraper.py` Windows path**

Same pattern.

- [ ] **Step 3: Commit**

```bash
git add global_company_scraper.py remote_job_scraper.py
git commit -m "fix: replace hardcoded Windows paths with pathlib for Linux compat"
```

---

### Task 10: Integrate `generate_verified` into `cold_mail_automation.py`

**Files:**
- Modify: `cold_mail_automation.py`

- [ ] **Step 1: Replace ad-hoc JSON parsing with Pydantic verifier**

Find the section in `cold_mail_automation.py` where `parse_llm_json_response` is called after mail generation (around line 122-140 in generate_mail_gemini, line 165 in generate_mail_nim).

Add import at top:
```python
from shared.validation.verifier import generate_verified
from shared.validation.models import InternMail
```

Replace the JSON parse block in `generate_mail_nim`:
```python
# Old:
return parse_llm_json_response(resp.choices[0].message.content.strip())

# New:
from shared.validation.models import InternMail
try:
    verified = generate_verified(prompt, InternMail)
    return {"subject": verified.subject, "body": verified.body, "selected_projects": verified.projects_matched}
except Exception:
    return parse_llm_json_response(resp.choices[0].message.content.strip())
```

- [ ] **Step 2: Commit**

```bash
git add cold_mail_automation.py
git commit -m "feat: integrate Pydantic verifier into cold mail generation"
```

---

### Task 11: Playwright Install + Final Verify

- [ ] **Step 1: Install Playwright browsers**

```bash
playwright install chromium
```

- [ ] **Step 2: Run a dry-run discovery**

```bash
python -m dev_discovery.orchestrator --dry-run --limit 5
```

Expected: logs showing a few devs discovered from GitHub + arXiv.

- [ ] **Step 3: Run incubator discovery dry-run**

```bash
python -m incubator_discovery.sources --dry-run
```

Expected: logs showing incubator entries.

- [ ] **Step 4: Commit any final tweaks**

```bash
git add -A
git commit -m "chore: final adjustments after verification"
```

---

## Spec Coverage Checklist

| Spec Section | Task |
|-------------|------|
| SQLite schema (devs, incubators, dev_company_map) | Task 1 |
| Pydantic models for all mail types | Task 2 |
| `generate_verified()` with tenacity retry | Task 2 |
| GitHub dev source | Task 3 |
| Conference / paper dev source | Task 4 |
| Career page dev source (Playwright) | Task 5 |
| 3-tier scorer | Task 6 |
| Dedup + orchestrator | Task 7 |
| Incubator discovery | Task 8 |
| Linux compat (Windows paths) | Task 9 |
| Integrate Pydantic into cold_mail_automation.py | Task 10 |
| Key health check (env_loader.py) | ✅ Done during brainstorm |
