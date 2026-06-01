import requests
from bs4 import BeautifulSoup
import urllib.parse
from fake_useragent import UserAgent
import re
import time

ua = UserAgent()
EMAIL_REGEX = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b'
IMAGE_EXTENSIONS = ('.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.pdf', '.zip', '.tar')

def clean_email(email):
    email_lower = email.lower()
    if any(email_lower.endswith(ext) for ext in IMAGE_EXTENSIONS):
        return None
    if 'wix' in email_lower or 'sentry' in email_lower or 'example' in email_lower:
        return None
    domain_part = email_lower.split('@')[-1]
    if '.' not in domain_part:
        return None
    return email.strip()

def search_yahoo_email(company_name):
    query = f"{company_name} Bangalore contact email"
    url = f"https://search.yahoo.com/search?q={urllib.parse.quote_plus(query)}"
    headers = {
        "User-Agent": ua.random,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code == 200:
            # Look at both raw text and BeautifulSoup elements for emails
            emails = set()
            
            # Find in all text
            for match in re.findall(EMAIL_REGEX, resp.text):
                cleaned = clean_email(match)
                if cleaned:
                    emails.add(cleaned)
                    
            # Find inside elements to double check
            soup = BeautifulSoup(resp.text, "lxml")
            for div in soup.select("div.compText, div.compAbstract, span.fc-purple"):
                text = div.get_text()
                for match in re.findall(EMAIL_REGEX, text):
                    cleaned = clean_email(match)
                    if cleaned:
                        emails.add(cleaned)
                        
            return list(emails)
    except Exception as e:
        print(f"Error for {company_name}: {e}")
    return []

if __name__ == "__main__":
    test_companies = ["CRED", "Meesho", "PhonePe", "Swiggy", "Krutrim"]
    print("Starting Yahoo Search Email Finder Prototype...\n")
    
    for c in test_companies:
        print(f"Searching for: {c}...")
        emails = search_yahoo_email(c)
        if emails:
            print(f"  SUCCESS: Found email(s) for {c}: {emails}")
        else:
            print(f"  FAILED: No email found for {c}")
        time.sleep(2) # Friendly delay
