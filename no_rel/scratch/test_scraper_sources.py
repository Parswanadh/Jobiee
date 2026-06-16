import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

ua = UserAgent()

def get_headers():
    return {
        "User-Agent": ua.random,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Connection": "keep-alive"
    }

def test_source(name, url):
    print(f"\n--- Testing {name} ---")
    try:
        resp = requests.get(url, headers=get_headers(), timeout=10)
        print(f"Status Code: {resp.status_code}")
        print(f"Response Length: {len(resp.text)}")
        soup = BeautifulSoup(resp.text, "lxml")
        
        # Print basic page info
        title = soup.select_one("title")
        print(f"Page Title: {title.get_text(strip=True) if title else 'No title'}")
        
        # Test specific selectors
        if "internshala" in url:
            items = soup.select("div.internship_meta, div[id^='internship_']")
            print(f"Internshala selectors found: {len(items)}")
            # Try finding company elements
            company_el = soup.select("h4.company_name a, a.link_display_like_text")
            print(f"Company elements found: {len(company_el)}")
            if company_el:
                print(f"Sample companies: {[c.get_text(strip=True) for c in company_el[:5]]}")
        elif "tracxn" in url:
            company_el = soup.select("a.company-name, h3.company-name, td a[href*='/company/'], a[href*='/company/']")
            print(f"Tracxn elements found: {len(company_el)}")
        elif "google" in url:
            divs = soup.select("div.tF2Cxc, div.g")
            print(f"Google divs found: {len(divs)}")
            # Let's print the first 200 chars of response to see if we're blocked/recaptcha
            if "captcha" in resp.text.lower() or "google.com/sorry" in resp.text:
                print("Google CAPTCHA wall detected!")
        elif "wellfound" in url:
            els = soup.select("a[href*='/company/'], h2 a, h3 a")
            print(f"Wellfound elements found: {len(els)}")
        elif "yourstory" in url:
            els = soup.select("h1, h2, h3, h4, a[href*='/company/'], a[href*='/startups/']")
            print(f"YourStory elements found: {len(els)}")
    except Exception as e:
        print(f"Error testing {name}: {e}")

# Run diagnostics
test_source("Google Search", "https://www.google.com/search?q=AI+startup+India&num=20")
test_source("Internshala", "https://internshala.com/internships/artificial-intelligence-internship")
test_source("Tracxn", "https://tracxn.com/explore/artificial-intelligence-startups-in-india")
test_source("YourStory", "https://yourstory.com/search?q=AI+startup+India")
