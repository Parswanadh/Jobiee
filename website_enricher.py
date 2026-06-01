"""
Website Crawler & Email Extractor for India AI Companies.
Crawls the homepages and contact/careers pages of all companies using a high-performance,
dual-phase hybrid crawling system:
1. Phase 1: Fast parallel HTTP crawling using requests (44 concurrent workers for 22-core CPU).
2. Phase 2: Dynamic JS rendering and anti-detection crawling using Scrapling StealthyFetcher (8 concurrent browsers).
Filters out generic placeholder honeypot emails like jane.doe@, john.doe@, info@example.com etc.
Updates both "🏢 All Companies" and "📧 Cold Mail Tracker" sheets of the Excel database in-place.
"""

import os
import sys
import re
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
import openpyxl
from openpyxl.styles import PatternFill, Font
import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from colorama import Fore, Style, init
import urllib3
from scrapling import StealthyFetcher

# Suppress insecure SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

init(autoreset=True)

# File names auto-detection
EXCEL_CANDIDATES = ["bangalore_ai_companies_enriched.xlsx", "india_ai_companies_enriched.xlsx", "bangalore_ai_companies.xlsx", "india_ai_companies.xlsx"]
EXCEL_FILE = None
for candidate in EXCEL_CANDIDATES:
    if os.path.exists(candidate):
        EXCEL_FILE = candidate
        break

if not EXCEL_FILE:
    print(Fore.RED + "[Error] No Excel database file found in the workspace!")
    sys.exit(1)

print(Fore.CYAN + Style.BRIGHT + f"=== TARGET SHEET DETECTED: {EXCEL_FILE} ===")

ua = UserAgent()

EMAIL_REGEX = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b'
INVALID_DOMAINS = ['.js', '.css', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.pdf', '.zip', '.tar', '.html', '.xml', 'min.js', 'min.css']

def get_headers():
    return {
        "User-Agent": ua.random,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Connection": "keep-alive"
    }

def clean_email(email):
    """Clean, sanitize, and validate scraped email addresses against honeypot checks."""
    if not email:
        return None
    email_lower = email.lower().strip().rstrip('.,;:-_()[]{}<> ')
    
    # Strip common sentence junk appended to email domain due to raw text scraping
    # e.g., info@company.comor -> info@company.com
    for suffix in ['.com', '.in', '.co', '.ai', '.org', '.net', '.io', '.tech']:
        for junk in ['or', 'and', 'to', 'for', 'at', 'is', 'the', 'with']:
            target = suffix + junk
            if email_lower.endswith(target):
                email_lower = email_lower.split(target)[0] + suffix
                break
                
    if not re.match(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,7}$', email_lower):
        return None
        
    username_part = email_lower.split('@')[0]
    domain_part = email_lower.split('@')[-1]
    
    # Filter static assets or libraries mistaken for emails
    if any(domain_part.endswith(ext) or ext in domain_part for ext in INVALID_DOMAINS):
        return None
        
    # Filter out known "Jane Doe" / placeholder names intentionally kept as honeypots
    honeypots = ['jane.doe', 'john.doe', 'jane', 'john', 'j.doe', 'j-d', 'yourname', 'your.name', 'you', 'email', 'mail', 'test', 'temp', 'first.last', 'firstlast', 'placeholder', 'dummy', 'adminhead', 'academichead', 'trademarks', 'example']
    if username_part in honeypots or any(h == username_part for h in honeypots):
        return None
        
    # Filter out placeholder domains
    if any(k in domain_part for k in ['wix', 'sentry', 'example', 'yourcompany', 'yourdomain', 'website', 'squarespace', 'shopify', 'wpengine', 'bootstrap']):
        return None
        
    return email_lower

# --- PHASE 1: Fast BeautifulSoup + Requests Crawler ---
def crawl_company_site_requests(name, website):
    """Crawls homepage + contact/career subpages to find emails and job links using requests (fast)"""
    if not website or not isinstance(website, str) or not website.strip():
        return {"email": "", "jobs_link": "", "status": "No URL"}
        
    website = website.strip()
    if not website.startswith("http"):
        website = "https://" + website
        
    emails = set()
    jobs_link = ""
    subpages_to_visit = {}
    
    contact_keywords = ["contact", "about", "reach", "support", "help", "connect", "touch", "team", "info", "contact-us", "about-us"]
    careers_keywords = ["career", "job", "join", "work", "position", "opening", "vacancy"]
    
    try:
        resp = requests.get(website, headers=get_headers(), timeout=10, verify=False)
        if resp.status_code != 200:
            if website.startswith("https://"):
                alt_website = website.replace("https://", "http://")
                resp = requests.get(alt_website, headers=get_headers(), timeout=8, verify=False)
            if resp.status_code != 200:
                return {"email": "", "jobs_link": "", "status": f"HTTP {resp.status_code}"}
                
        soup = BeautifulSoup(resp.text, "lxml")
        
        # 1. Search homepage text for emails
        for match in re.findall(EMAIL_REGEX, resp.text):
            cleaned = clean_email(match)
            if cleaned:
                emails.add(cleaned)
                
        # 2. Extract subpage links & mailto links
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            text = a.get_text(strip=True).lower()
            full_url = urllib.parse.urljoin(website, href)
            
            # Subpage checks
            if any(k in text or k in href.lower() for k in careers_keywords):
                if website in full_url or not full_url.startswith("http"):
                    subpages_to_visit["careers"] = full_url
                    jobs_link = full_url
                    
            if any(k in text or k in href.lower() for k in contact_keywords):
                if website in full_url or not full_url.startswith("http"):
                    subpages_to_visit["contact"] = full_url
                    
            if href.startswith("mailto:"):
                direct_email = href.split("mailto:")[-1].split("?")[0].strip()
                cleaned = clean_email(direct_email)
                if cleaned:
                    emails.add(cleaned)
                    
        # 3. Crawl subpages
        for page_type, sub_url in list(subpages_to_visit.items())[:3]:
            if len(emails) >= 3:
                break
            try:
                sub_resp = requests.get(sub_url, headers=get_headers(), timeout=8, verify=False)
                if sub_resp.status_code == 200:
                    for match in re.findall(EMAIL_REGEX, sub_resp.text):
                        cleaned = clean_email(match)
                        if cleaned:
                            emails.add(cleaned)
                    sub_soup = BeautifulSoup(sub_resp.text, "lxml")
                    for a in sub_soup.find_all("a", href=True):
                        href = a["href"].strip()
                        if href.startswith("mailto:"):
                            direct_email = href.split("mailto:")[-1].split("?")[0].strip()
                            cleaned = clean_email(direct_email)
                            if cleaned:
                                emails.add(cleaned)
            except Exception:
                pass
                
        email_str = ", ".join(emails) if emails else ""
        return {"email": email_str, "jobs_link": jobs_link, "status": "Success" if email_str else "No Email Found"}
        
    except Exception as e:
        return {"email": "", "jobs_link": "", "status": f"Error: {str(e)[:50]}"}

# --- PHASE 2: Dynamic JS Scrapling StealthyFetcher Fallback ---
def crawl_company_site_playwright(name, website):
    """Crawls a website using Scrapling's StealthyFetcher to bypass anti-bot shields and render dynamic JS"""
    if not website or not isinstance(website, str) or not website.strip():
        return {"email": "", "jobs_link": "", "status": "No URL"}
        
    website = website.strip()
    if not website.startswith("http"):
        website = "https://" + website
        
    emails = set()
    jobs_link = ""
    subpage_urls = set()
    
    contact_keywords = ["contact", "about", "reach", "support", "help", "connect", "touch", "team", "info", "contact-us", "about-us"]
    careers_keywords = ["career", "job", "join", "work", "position", "opening", "vacancy"]
    
    try:
        # Initialize StealthyFetcher (uses Patchright & anti-fingerprint headers under the hood)
        with StealthyFetcher(headless=True) as fetcher:
            # Fetch Homepage
            r = fetcher.get(website, timeout=20)
            time.sleep(1.5) # Give dynamic scripts another 1.5s to render
            
            # 1. Search dynamic page content
            html = r.text
            for match in re.findall(EMAIL_REGEX, html):
                cleaned = clean_email(match)
                if cleaned:
                    emails.add(cleaned)
                    
            # 2. Extract subpage links & mailto links using Scrapling's selector APIs
            links = r.css("a[href]")
            for link in links:
                try:
                    href = link.attrib.get("href")
                    if not href:
                        continue
                    href = href.strip()
                    text = link.text.strip().lower()
                    
                    full_url = urllib.parse.urljoin(website, href)
                    
                    if href.startswith("mailto:"):
                        direct_email = href.split("mailto:")[-1].split("?")[0].strip()
                        cleaned = clean_email(direct_email)
                        if cleaned:
                            emails.add(cleaned)
                            
                    if any(k in text or k in href.lower() for k in careers_keywords):
                        if website in full_url or not full_url.startswith("http"):
                            subpage_urls.add(full_url)
                            jobs_link = full_url
                            
                    if any(k in text or k in href.lower() for k in contact_keywords):
                        if website in full_url or not full_url.startswith("http"):
                            subpage_urls.add(full_url)
                except Exception:
                    pass
            
            # 3. Fetch subpages if we haven't found emails yet
            for sub_url in list(subpage_urls)[:3]:
                if len(emails) >= 3:
                    break
                try:
                    sub_r = fetcher.get(sub_url, timeout=15)
                    time.sleep(1)
                    sub_html = sub_r.text
                    for match in re.findall(EMAIL_REGEX, sub_html):
                        cleaned = clean_email(match)
                        if cleaned:
                            emails.add(cleaned)
                            
                    # Extract mailto in subpages
                    sub_links = sub_r.css("a[href]")
                    for slink in sub_links:
                        try:
                            shref = slink.attrib.get("href")
                            if shref and shref.startswith("mailto:"):
                                direct_email = shref.split("mailto:")[-1].split("?")[0].strip()
                                cleaned = clean_email(direct_email)
                                if cleaned:
                                    emails.add(cleaned)
                        except Exception:
                            pass
                except Exception:
                    pass
            
        email_str = ", ".join(emails) if emails else ""
        return {"email": email_str, "jobs_link": jobs_link, "status": "Success" if email_str else "No Email Found"}
        
    except Exception as e:
        return {"email": "", "jobs_link": "", "status": f"Scrapling Error: {str(e)[:50]}"}

# --- Orchestrator ---
def enrich_database_websites():
    print(Fore.CYAN + Style.BRIGHT + "\n=== STARTING HYBRID DUAL-PHASE SCRAPLING CRAWLER FOR ALL MISSING EMAILS ===")
    
    # Read the master sheet skipping instructions banner
    df = pd.read_excel(EXCEL_FILE, sheet_name="🏢 All Companies", skiprows=2)
    df.columns = [c.strip() for c in df.columns]
    
    # Filter only companies that do NOT have emails scraped yet
    missing_emails_df = df[df["Email (if found)"].isna() | (df["Email (if found)"].astype(str).str.strip() == "")]
    companies_to_crawl = missing_emails_df.to_dict(orient="records")
    
    print(Fore.CYAN + f"  Loaded {len(df)} total companies. Found {len(companies_to_crawl)} companies missing contact emails.")
    if len(companies_to_crawl) == 0:
        print(Fore.GREEN + "  [OK] Zero companies are missing emails! Database is fully populated. Exiting.")
        return
        
    results = {}
    remaining_targets = []
    
    # ─── PHASE 1: HTTP Beautiful Soup Crawl (Fast) ───
    print(Fore.CYAN + Style.BRIGHT + f"\n[Phase 1] Starting parallel BeautifulSoup crawl across 44 worker threads...")
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=44) as pool:
        futures = {pool.submit(crawl_company_site_requests, c["Company Name"], c.get("Website", "")): c 
                   for c in companies_to_crawl}
                   
        completed = 0
        for future in as_completed(futures):
            c_data = futures[future]
            name = c_data["Company Name"]
            website = c_data.get("Website", "")
            try:
                res = future.result()
                if res["email"]:
                    results[name.lower().strip()] = res
                    print(Fore.GREEN + f"  [FOUND (Phase 1)] {name:<35} -> Email: {res['email']} | Jobs: {res['jobs_link']}")
                else:
                    # Queue for Playwright Fallback
                    remaining_targets.append(c_data)
                    # Keep track of jobs link if found in Phase 1
                    if res["jobs_link"]:
                        results[name.lower().strip()] = {"email": "", "jobs_link": res["jobs_link"]}
            except Exception as e:
                remaining_targets.append(c_data)
                
            completed += 1
            if completed % 15 == 0:
                print(Fore.WHITE + f"  [Phase 1] Processed {completed}/{len(companies_to_crawl)} sites...")
                
    elapsed_p1 = time.time() - start_time
    print(Fore.GREEN + f"  [OK] Phase 1 completed in {elapsed_p1:.1f}s. {len(results)} emails harvested.")
    print(Fore.YELLOW + f"  {len(remaining_targets)} websites queued for deep Scrapling StealthyFetcher Dynamic JS Scrape.")
    
    # ─── PHASE 2: Dynamic JS Scrapling StealthyFetcher Crawler (Stealth Browser Fallback) ───
    if remaining_targets:
        print(Fore.CYAN + Style.BRIGHT + f"\n[Phase 2] Launching Scrapling StealthyFetcher on remaining {len(remaining_targets)} sites (8 concurrent browsers)...")
        p2_start_time = time.time()
        
        completed_p2 = 0
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures_p2 = {pool.submit(crawl_company_site_playwright, c["Company Name"], c.get("Website", "")): c 
                          for c in remaining_targets}
                          
            for future in as_completed(futures_p2):
                c_data = futures_p2[future]
                name = c_data["Company Name"]
                key = name.lower().strip()
                try:
                    res = future.result()
                    if res["email"]:
                        # Merge dynamic results
                        existing_jobs = results.get(key, {}).get("jobs_link", "")
                        jobs_to_save = res["jobs_link"] or existing_jobs
                        results[key] = {"email": res["email"], "jobs_link": jobs_to_save}
                        print(Fore.GREEN + Style.BRIGHT + f"  [FOUND (Phase 2 - Scrapling)] {name:<30} -> Email: {res['email']} | Jobs: {jobs_to_save}")
                    else:
                        existing_jobs = results.get(key, {}).get("jobs_link", "")
                        if res["jobs_link"] or existing_jobs:
                            results[key] = {"email": "", "jobs_link": res["jobs_link"] or existing_jobs}
                            print(Fore.YELLOW + f"  [LINK ONLY] {name:<30} -> Careers Link: {res['jobs_link'] or existing_jobs}")
                        else:
                            print(Fore.RED + f"  [NONE]  {name:<30} -> No contact details found")
                except Exception as e:
                    print(Fore.RED + f"  [ERR]   {name:<30} -> Scrapling failed: {e}")
                    
                completed_p2 += 1
                if completed_p2 % 5 == 0:
                    print(Fore.WHITE + f"  [Phase 2] Rendered {completed_p2}/{len(remaining_targets)} JS sites...")
                    
        elapsed_p2 = time.time() - p2_start_time
        print(Fore.GREEN + f"  [OK] Phase 2 completed in {elapsed_p2:.1f}s.")
        
    # ─── PHASE 3: Merge and Write Back to Excel In-Place ───
    print(Fore.CYAN + Style.BRIGHT + "\n=== WRITING LEADS TO EXCEL SHEET IN-PLACE ===")
    
    try:
        wb = openpyxl.load_workbook(EXCEL_FILE)
        
        # Update both "🏢 All Companies" and "📧 Cold Mail Tracker"
        for sheet_name in ["🏢 All Companies", "📧 Cold Mail Tracker"]:
            if sheet_name not in wb.sheetnames:
                continue
            ws = wb[sheet_name]
            
            # Map Column Headers
            col_map = {}
            for col in range(1, ws.max_column + 1):
                header = ws.cell(row=3 if sheet_name == "🏢 All Companies" else 2, column=col).value
                if header:
                    col_map[header] = col
                    
            name_col = col_map.get("Company Name")
            email_col = col_map.get("Email (if found)")
            jobs_col = col_map.get("Internship / Jobs Link")
            
            if not name_col:
                print(Fore.RED + f"[Error] 'Company Name' column not found in sheet '{sheet_name}'!")
                continue
                
            start_row = 4 if sheet_name == "🏢 All Companies" else 3
            updated_emails = 0
            updated_jobs = 0
            
            for row in range(start_row, ws.max_row + 1):
                name_val = ws.cell(row=row, column=name_col).value
                if name_val:
                    key = str(name_val).strip().lower()
                    if key in results:
                        crawl_data = results[key]
                        
                        # 1. Update Email Address if available
                        if email_col and crawl_data["email"]:
                            ws.cell(row=row, column=email_col, value=crawl_data["email"])
                            updated_emails += 1
                            
                        # 2. Update Careers URL if available
                        if jobs_col and crawl_data["jobs_link"]:
                            cell = ws.cell(row=row, column=jobs_col, value=crawl_data["jobs_link"])
                            cell.hyperlink = crawl_data["jobs_link"]
                            cell.font = Font(name="Segoe UI", size=10, color="4361ee", underline="single")
                            updated_jobs += 1
                            
            safe_sheet = sheet_name.encode('ascii', 'ignore').decode().strip()
            print(Fore.GREEN + f"  [Spreadsheet] Sheet '{safe_sheet}': Updated {updated_emails} emails and {updated_jobs} careers links.")
            
        wb.save(EXCEL_FILE)
        print(Fore.GREEN + Style.BRIGHT + f"\n  [SUCCESS] All leads written back in-place to database: '{EXCEL_FILE}'!")
        
    except PermissionError:
        alternative_file = EXCEL_FILE.replace(".xlsx", "_crawled.xlsx")
        wb.save(alternative_file)
        print(Fore.YELLOW + Style.BRIGHT + f"\n  [WARNING] Permission denied writing to '{EXCEL_FILE}' (file open in Excel). Saved to '{alternative_file}' instead!")
    except Exception as e:
        print(Fore.RED + f"\n  [Error] Failed to write results back to Excel: {e}")

if __name__ == "__main__":
    enrich_database_websites()
