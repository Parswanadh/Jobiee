import os
import sys
import re
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
import openpyxl
from openpyxl.styles import Font
import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from colorama import Fore, Style, init

init(autoreset=True)

EXCEL_FILE = "india_ai_companies_enriched.xlsx"
ua = UserAgent()

EMAIL_REGEX = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b'
INVALID_DOMAINS = ['.js', '.css', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.pdf', '.zip', '.tar', '.html', '.xml', 'min.js', 'min.css']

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
    honeypots = ['jane.doe', 'john.doe', 'jane', 'john', 'j.doe', 'j-d', 'yourname', 'your.name', 'you', 'email', 'mail', 'test', 'temp', 'first.last', 'firstlast', 'placeholder', 'dummy', 'adminhead', 'academichead', 'trademarks']
    if username_part in honeypots or any(h == username_part for h in honeypots):
        return None
        
    # Filter out placeholder domains
    if any(k in domain_part for k in ['wix', 'sentry', 'example', 'yourcompany', 'yourdomain', 'website', 'squarespace', 'shopify', 'wpengine', 'bootstrap']):
        return None
        
    return email_lower


def get_headers():
    return {
        "User-Agent": ua.random,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Connection": "keep-alive"
    }

def get_company_domain(website):
    """Extract domain name from website URL (e.g. 'https://www.cred.club' -> 'cred.club')"""
    if not website or not isinstance(website, str) or not website.startswith("http"):
        return ""
    try:
        parsed = urllib.parse.urlparse(website)
        domain = parsed.netloc.lower()
        if domain.startswith("www."):
            domain = domain[4:]
        return domain
    except Exception:
        return ""

def search_yahoo_email(name, website):
    """Query Yahoo Search to find emails for a company."""
    # Build search query
    query = f'"{name}" contact email'
    
    # Try getting company domain to make query more specific
    domain = get_company_domain(website)
    if domain:
        query += f' OR "@{domain}"'
        
    url = f"https://search.yahoo.com/search?q={urllib.parse.quote_plus(query)}"
    
    try:
        resp = requests.get(url, headers=get_headers(), timeout=10)
        if resp.status_code == 200:
            emails = set()
            
            # Match directly in raw text (fast)
            for match in re.findall(EMAIL_REGEX, resp.text):
                cleaned = clean_email(match)
                if cleaned:
                    emails.add(cleaned)
                    
            # Match in parsed HTML elements for accuracy
            soup = BeautifulSoup(resp.text, "lxml")
            for div in soup.select("div.compText, div.compAbstract, span.fc-purple, p.lh-18"):
                text = div.get_text()
                for match in re.findall(EMAIL_REGEX, text):
                    cleaned = clean_email(match)
                    if cleaned:
                        emails.add(cleaned)
            
            if not emails:
                # Retry with simpler query if nothing found
                query_simple = f"{name} Bangalore contact email"
                url_simple = f"https://search.yahoo.com/search?q={urllib.parse.quote_plus(query_simple)}"
                resp_simple = requests.get(url_simple, headers=get_headers(), timeout=8)
                if resp_simple.status_code == 200:
                    for match in re.findall(EMAIL_REGEX, resp_simple.text):
                        cleaned = clean_email(match)
                        if cleaned:
                            emails.add(cleaned)
                            
            # Filter and prioritize emails matching the company domain
            emails_list = list(emails)
            if domain:
                domain_matches = [e for e in emails_list if domain in e]
                if domain_matches:
                    # Prioritize official domains
                    return ", ".join(domain_matches[:3])
            
            # Otherwise, filter out generic domains like @gmail.com or @yahoo.com unless nothing else
            corporate_emails = [e for e in emails_list if not any(g in e for g in ['@gmail', '@yahoo', '@outlook', '@hotmail'])]
            if corporate_emails:
                return ", ".join(corporate_emails[:3])
                
            return ", ".join(emails_list[:2]) if emails_list else ""
            
    except Exception:
        pass
    return ""

def main():
    print(Fore.CYAN + Style.BRIGHT + "\n=== LAUNCHING YAHOO SEARCH EMAIL ENRICHER ===")
    
    if not os.path.exists(EXCEL_FILE):
        print(Fore.RED + f"[Error] File '{EXCEL_FILE}' not found!")
        sys.exit(1)
        
    df = pd.read_excel(EXCEL_FILE, sheet_name="🏢 All Companies", skiprows=2)
    df.columns = [c.strip() for c in df.columns]
    
    # Filter for companies missing emails
    missing_df = df[df["Email (if found)"].isna() | (df["Email (if found)"].astype(str).str.strip() == "")]
    companies = missing_df.to_dict(orient="records")
    
    print(Fore.CYAN + f"  Loaded database. Found {len(companies)} companies still missing contact emails.")
    if len(companies) == 0:
        print(Fore.GREEN + "  [OK] No missing emails! Database is 100% complete. Exiting.")
        return
        
    print(Fore.CYAN + f"  Searching Yahoo in parallel across 8 concurrent workers...")
    
    results = {}
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(search_yahoo_email, c["Company Name"], c.get("Website", "")): c["Company Name"] 
                   for c in companies}
                   
        completed = 0
        found_count = 0
        
        for future in as_completed(futures):
            name = futures[future]
            try:
                emails = future.result()
                results[name.lower().strip()] = emails
                if emails:
                    found_count += 1
                    print(Fore.GREEN + f"  [FOUND] {name:<35} -> {emails}")
                else:
                    print(Fore.RED + f"  [NONE]  {name:<35} -> No public emails found")
            except Exception as e:
                print(Fore.RED + f"  [ERR]   {name:<35} -> {e}")
                
            completed += 1
            if completed % 15 == 0:
                print(Fore.WHITE + f"  Searched {completed}/{len(companies)} companies...")
                
            # Add a small delay to be gentle to Yahoo Search
            time.sleep(0.3)
            
    elapsed = time.time() - start_time
    print(Fore.GREEN + f"\n  [OK] Finished Yahoo search in {elapsed:.1f}s. Found {found_count} new emails!")
    
    # Load workbook using openpyxl to update in place
    try:
        wb = openpyxl.load_workbook(EXCEL_FILE)
        
        for sheet_name in ["🏢 All Companies", "📧 Cold Mail Tracker"]:
            if sheet_name not in wb.sheetnames:
                continue
            ws = wb[sheet_name]
            
            # Find the header columns
            col_map = {}
            for col in range(1, ws.max_column + 1):
                header = ws.cell(row=3 if sheet_name == "🏢 All Companies" else 2, column=col).value
                if header:
                    col_map[header] = col
            
            name_col = col_map.get("Company Name")
            email_col = col_map.get("Email (if found)")
            
            if not name_col or not email_col:
                continue
                
            start_row = 4 if sheet_name == "🏢 All Companies" else 3
            updated_sheets_count = 0
            
            for row in range(start_row, ws.max_row + 1):
                name_val = ws.cell(row=row, column=name_col).value
                if name_val:
                    key = str(name_val).strip().lower()
                    if key in results and results[key]:
                        # Only update if current cell is empty/NaN
                        current_val = ws.cell(row=row, column=email_col).value
                        if not current_val or str(current_val).strip() == "" or str(current_val).strip() == "nan":
                            ws.cell(row=row, column=email_col, value=results[key])
                            updated_sheets_count += 1
                            
            safe_sheet_name = sheet_name.encode('ascii', 'ignore').decode('ascii').strip()
            print(Fore.GREEN + f"  [Spreadsheet] Sheet '{safe_sheet_name}': Updated {updated_sheets_count} new emails.")
            
        try:
            wb.save(EXCEL_FILE)
            print(Fore.GREEN + Style.BRIGHT + f"  [OK] Master spreadsheet successfully updated: {EXCEL_FILE}!")
        except PermissionError:
            alternative_file = "bangalore_ai_companies_enriched_crawled.xlsx"
            wb.save(alternative_file)
            print(Fore.YELLOW + Style.BRIGHT + f"  [WARNING] Permission denied on {EXCEL_FILE}. Saved to {alternative_file} instead!")
    except Exception as e:
        print(Fore.RED + f"  [Spreadsheet Error] Failed to write back to Excel: {e}")

if __name__ == "__main__":
    main()
