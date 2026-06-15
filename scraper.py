"""
Parallel web scraper for Bangalore AI companies.
All scraping sources fire simultaneously using ThreadPoolExecutor.
"""

import sys
import time
import random
import traceback
import requests
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from bs4 import BeautifulSoup
from urllib.parse import quote_plus
from fake_useragent import UserAgent
from colorama import Fore, init
from config import KNOWN_AI_COMPANIES_BANGALORE, REQUEST_DELAY_MIN, REQUEST_DELAY_MAX

init(autoreset=True)

ua = UserAgent()
SCRAPED_COMPANIES = {}  # key = normalized name, value = company dict
_lock = threading.Lock()

_print_lock = threading.Lock()
def tprint(*args, **kwargs):
    with _print_lock:
        print(*args, **kwargs)


def get_headers():
    return {
        "User-Agent": ua.random,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
    }


def safe_get(url: str, timeout: int = 12) -> requests.Response | None:
    for attempt in range(2):
        try:
            resp = requests.get(url, headers=get_headers(), timeout=timeout)
            if resp.status_code == 200:
                return resp
            elif resp.status_code == 429:
                time.sleep(10)
        except Exception:
            tprint(Fore.RED + f"  [Scraper Error] {traceback.format_exc()}")
    return None


def normalize_name(name: str) -> str:
    return name.lower().strip().replace("  ", " ")


def clean_email(email):
    """Clean, sanitize, and validate scraped email addresses against honeypot checks."""
    if not email:
        return ""
    email_lower = email.lower().strip().rstrip('.,;:-_()[]{}<> ')
    
    # Strip common sentence junk appended to email domain due to raw text scraping
    for suffix in ['.com', '.in', '.co', '.ai', '.org', '.net', '.io', '.tech']:
        for junk in ['or', 'and', 'to', 'for', 'at', 'is', 'the', 'with']:
            target = suffix + junk
            if email_lower.endswith(target):
                email_lower = email_lower.split(target)[0] + suffix
                break
                
    if not re.match(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,7}$', email_lower):
        return ""
        
    username_part = email_lower.split('@')[0]
    domain_part = email_lower.split('@')[-1]
    
    # Filter static assets or libraries mistaken for emails
    if any(domain_part.endswith(ext) or ext in domain_part for ext in ['.js', '.css', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.pdf', '.zip', '.tar', '.html', '.xml', 'min.js', 'min.css']):
        return ""
        
    # Filter out known "Jane Doe" / placeholder names intentionally kept as honeypots
    honeypots = ['jane.doe', 'john.doe', 'jane', 'john', 'j.doe', 'j-d', 'yourname', 'your.name', 'you', 'email', 'mail', 'test', 'temp', 'first.last', 'firstlast', 'placeholder', 'dummy', 'adminhead', 'academichead', 'trademarks']
    if username_part in honeypots or any(h == username_part for h in honeypots):
        return ""
        
    # Filter out placeholder domains
    if any(k in domain_part for k in ['wix', 'sentry', 'example', 'yourcompany', 'yourdomain', 'website', 'squarespace', 'shopify', 'wpengine', 'bootstrap']):
        return ""
        
    return email_lower


def add_company(name, website="", linkedin="", description="",
                company_type="", source="", ai_tags="", email=""):
    if not name or len(name.strip()) < 3:
        return
    cleaned_email = clean_email(email) if email else ""
    key = normalize_name(name)
    with _lock:
        if key not in SCRAPED_COMPANIES:
            SCRAPED_COMPANIES[key] = {
                "Company Name": name,
                "Type": company_type,
                "Description": description,
                "Website": website,
                "LinkedIn URL": linkedin,
                "Location": "India",
                "AI Domain / Tags": ai_tags,
                "Email (if found)": cleaned_email,
                "Internship / Jobs Link": "",
                "Notes / Cold Mail Status": "",
                "Source": source,
            }
        else:
            c = SCRAPED_COMPANIES[key]
            if website and not c["Website"]:       c["Website"]      = website
            if linkedin and not c["LinkedIn URL"]: c["LinkedIn URL"] = linkedin
            if description and not c["Description"]: c["Description"] = description
            if company_type and not c["Type"]:     c["Type"]         = company_type
            if cleaned_email and not c["Email (if found)"]: c["Email (if found)"] = cleaned_email
            if source:
                c["Source"] = (c["Source"] + f", {source}") if c["Source"] and source not in c["Source"] else (c["Source"] or source)



# ─── Source 1: Curated List ───────────────────────────────────────────────────
def _load_curated() -> int:
    for company in KNOWN_AI_COMPANIES_BANGALORE:
        add_company(
            name=company.get("name", ""),
            website=company.get("website", ""),
            linkedin=company.get("linkedin", ""),
            description=company.get("description", ""),
            company_type=company.get("type", ""),
            source="Curated List",
        )
    return len(KNOWN_AI_COMPANIES_BANGALORE)


# ─── Source 2: DuckDuckGo Search (Google Search Fallback) ──────────────────────
GOOGLE_QUERIES = [
    "AI startup India site:linkedin.com/company",
    "machine learning company India 2026",
    "generative AI startup India",
    "artificial intelligence company India site:wellfound.com",
    "top AI companies India list",
    '"India" "artificial intelligence" startup company',
]

def _scrape_google_single(query: str) -> int:
    # Use DuckDuckGo HTML search as a reliable, rate-limit-free fallback
    url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
    resp = safe_get(url)
    count = 0
    if not resp:
        return 0
    soup = BeautifulSoup(resp.text, "lxml")
    for div in soup.select("div.result"):
        try:
            a_el = div.select_one("a.result__url")
            snippet_el = div.select_one("a.result__snippet")
            if not a_el:
                continue
            title = a_el.get_text(strip=True)
            snippet = snippet_el.get_text(strip=True) if snippet_el else ""
            href = a_el["href"]
            
            # Resolve DuckDuckGo redirection link
            real_link = href
            if "uddg=" in href:
                from urllib.parse import urlparse, parse_qs, unquote
                parsed_qs = parse_qs(urlparse(href).query)
                real_link = parsed_qs.get("uddg", [""])[0]
                real_link = unquote(real_link)
                
            combined = (title + snippet).lower()
            if any(k in combined for k in ["ai", "artificial intelligence", "machine learning", "nlp", "computer vision", "generative ai"]):
                name = title.split(" - ")[0].split(" | ")[0].split(" : ")[0].split("...")[0].strip()
                # Clean up domain name suffixes from company name
                for suffix in [".com", ".in", ".co", ".ai", ".org", ".net", ".io", ".tech"]:
                    if name.lower().endswith(suffix):
                        name = name[:-len(suffix)].strip()
                if name and len(name) > 2 and not any(x in name.lower() for x in ["duckduckgo", "search", "results", "how to"]):
                    add_company(
                        name=name[:80],
                        website=real_link if real_link.startswith("http") else "",
                        linkedin=real_link if "linkedin.com/company" in real_link else "",
                        description=snippet[:200],
                        source="Google Search (via DDG)",
                    )
                    count += 1
        except Exception:
            tprint(Fore.RED + f"  [Scraper Error] {traceback.format_exc()}")
    return count

def _scrape_google_parallel(max_workers: int = 6) -> int:
    total = 0
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(_scrape_google_single, q) for q in GOOGLE_QUERIES]
        for f in as_completed(futures):
            try: total += f.result()
            except Exception:
                tprint(Fore.RED + f"  [Scraper Error] {traceback.format_exc()}")
    return total


# ─── Source 3: Internshala ────────────────────────────────────────────────────
INTERNSHALA_URLS = [
    "https://internshala.com/internships/artificial-intelligence-internship",
    "https://internshala.com/internships/machine-learning-internship",
    "https://internshala.com/internships/data-science-internship",
    "https://internshala.com/internships/deep-learning-internship",
]

def _scrape_internshala_single(url: str) -> int:
    resp = safe_get(url)
    count = 0
    if not resp:
        return 0
    soup = BeautifulSoup(resp.text, "lxml")
    for item in soup.select("div.individual_internship, div.internship_meta"):
        company_el = item.select_one("div.company_name, [class*='company_name']")
        link_el    = item.select_one("a[href*='/detail/'], a[href*='/internship/']")
        if company_el:
            raw_name = company_el.get_text(strip=True)
            name = raw_name.replace("Actively hiring", "").strip()
            
            role = ""
            link = ""
            if link_el:
                role = link_el.get_text(strip=True)
                link = "https://internshala.com" + link_el["href"]
                
            if name and len(name) > 2:
                add_company(name=name, ai_tags=role, source="Internshala")
                key = normalize_name(name)
                with _lock:
                    if key in SCRAPED_COMPANIES and not SCRAPED_COMPANIES[key]["Internship / Jobs Link"] and link:
                        SCRAPED_COMPANIES[key]["Internship / Jobs Link"] = link
                count += 1
    return count

def _scrape_internshala_parallel(max_workers: int = 4) -> int:
    total = 0
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(_scrape_internshala_single, u) for u in INTERNSHALA_URLS]
        for f in as_completed(futures):
            try: total += f.result()
            except Exception:
                tprint(Fore.RED + f"  [Scraper Error] {traceback.format_exc()}")
    return total


# ─── Source 4: Tracxn ────────────────────────────────────────────────────────
TRACXN_URLS = [
    "https://tracxn.com/d/geographical-hubs/ai-startups-in-india",
    "https://tracxn.com/d/geographical-hubs/machine-learning-startups-in-india",
    "https://tracxn.com/explore/artificial-intelligence-startups-in-india",
]

def _scrape_tracxn_single(url: str) -> int:
    resp = safe_get(url)
    if not resp:
        return 0
    soup = BeautifulSoup(resp.text, "lxml")
    count = 0
    for sel in ["a.company-name", "h3.company-name", "td a[href*='/company/']", "a[href*='/company/']"]:
        for el in soup.select(sel):
            name = el.get_text(strip=True)
            if name and len(name) > 2:
                add_company(name=name, source="Tracxn")
                count += 1
    return count

def _scrape_tracxn_parallel(max_workers: int = 3) -> int:
    total = 0
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(_scrape_tracxn_single, u) for u in TRACXN_URLS]
        for f in as_completed(futures):
            try: total += f.result()
            except Exception:
                tprint(Fore.RED + f"  [Scraper Error] {traceback.format_exc()}")
    return total


# ─── Source 5: Wellfound ─────────────────────────────────────────────────────
WELLFOUND_URLS = [
    "https://wellfound.com/location/india/jobs?role=engineer&skills=artificial-intelligence",
    "https://wellfound.com/companies?locations[]=India&markets[]=Artificial+Intelligence",
    "https://wellfound.com/role/l/india/artificial-intelligence",
]

def _scrape_wellfound_single(url: str) -> int:
    resp = safe_get(url)
    if not resp:
        return 0
    soup = BeautifulSoup(resp.text, "lxml")
    count = 0
    for el in soup.select("a[href*='/company/'], h2 a, h3 a"):
        name = el.get_text(strip=True)
        href = el.get("href", "")
        if name and 3 < len(name) < 80:
            add_company(name=name,
                        website=urljoin("https://wellfound.com", href) if "wellfound.com/company" in href else "",
                        source="Wellfound")
            count += 1
    return count

def _scrape_wellfound_parallel(max_workers: int = 3) -> int:
    total = 0
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(_scrape_wellfound_single, u) for u in WELLFOUND_URLS]
        for f in as_completed(futures):
            try: total += f.result()
            except Exception:
                tprint(Fore.RED + f"  [Scraper Error] {traceback.format_exc()}")
    return total


# ─── Source 6: YourStory ─────────────────────────────────────────────────────
YOURSTORY_URLS = [
    "https://yourstory.com/search?q=AI+startup+India",
    "https://yourstory.com/topic/artificial-intelligence",
    "https://yourstory.com/companies?q=AI&country=India",
]

def _scrape_yourstory_single(url: str) -> int:
    resp = safe_get(url)
    if not resp:
        return 0
    soup = BeautifulSoup(resp.text, "lxml")
    count = 0
    seen = set()
    for el in soup.select("h1, h2, h3, h4, a[href*='/company/'], a[href*='/startups/']"):
        text = el.get_text(strip=True)
        href = el.get("href", "")
        for pattern in [
            r"^([A-Z][a-zA-Z0-9\.\-\s]{2,40})\s+(raises|launches|expands|bags|secures)",
            r"^([A-Z][a-zA-Z0-9\.\-\s]{2,30})(?:\s+\(|\,|\:)",
        ]:
            m = re.match(pattern, text)
            if m:
                name = m.group(1).strip()
                if name not in seen:
                    seen.add(name)
                    add_company(name=name,
                                website=urljoin("https://yourstory.com", href) if href else "",
                                source="YourStory")
                    count += 1
    return count

def _scrape_yourstory_parallel(max_workers: int = 3) -> int:
    total = 0
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(_scrape_yourstory_single, u) for u in YOURSTORY_URLS]
        for f in as_completed(futures):
            try: total += f.result()
            except Exception:
                tprint(Fore.RED + f"  [Scraper Error] {traceback.format_exc()}")
    return total


# ─── Main: All sources in parallel ────────────────────────────────────────────
def run_all_scrapers():
    """Run ALL scraping sources simultaneously."""
    tprint(Fore.CYAN + "\n[Scraper] Firing all sources in parallel on 22-core CPU...")

    sources = {
        "Curated List":  lambda: _load_curated(),
        "Google Search": lambda: _scrape_google_parallel(6),
        "Internshala":   lambda: _scrape_internshala_parallel(4),
        "Tracxn":        lambda: _scrape_tracxn_parallel(3),
        "Wellfound":     lambda: _scrape_wellfound_parallel(3),
        "YourStory":     lambda: _scrape_yourstory_parallel(3),
    }

    with ThreadPoolExecutor(max_workers=len(sources)) as pool:
        futures = {pool.submit(fn): name for name, fn in sources.items()}
        for future in as_completed(futures):
            source_name = futures[future]
            try:
                count = future.result()
                tprint(Fore.GREEN + f"  [OK] {source_name:<20} -> {count} entries")
            except Exception as e:
                tprint(Fore.RED + f"  [ERR] {source_name}: {e}")

    tprint(Fore.CYAN + f"\n  Scraping done: {len(SCRAPED_COMPANIES)} unique companies")
