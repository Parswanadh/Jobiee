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

# 1. Print Internshala company elements
print("--- INTERNSHALA COMPANY MATCHES ---")
resp = requests.get("https://internshala.com/internships/artificial-intelligence-internship", headers=get_headers(), timeout=10)
soup = BeautifulSoup(resp.text, "lxml")
exact_matches = soup.find_all(class_=lambda x: x and "company_name" in x)
print(f"Found {len(exact_matches)} matches:")
for idx, el in enumerate(exact_matches[:5]):
    print(f"Match {idx+1}: Tag='{el.name}', Classes='{el['class']}', Text='{el.get_text(strip=True)}'")
    # Print the parent tag to see the card structure
    print(f"  Parent Tag='{el.parent.name}', Parent Classes='{el.parent.get('class')}'")

# 2. Test DuckDuckGo HTML Search
print("\n--- DUCKDUCKGO HTML SEARCH ---")
url = "https://html.duckduckgo.com/html/?q=AI+startup+India"
try:
    resp = requests.get(url, headers=get_headers(), timeout=10)
    print(f"DDG Status: {resp.status_code}")
    print(f"DDG Response Length: {len(resp.text)}")
    ddg_soup = BeautifulSoup(resp.text, "lxml")
    # DuckDuckGo HTML results are usually in 'a.result__url' or 'div.result'
    results = ddg_soup.select("div.result, div.links_main")
    print(f"DDG Result containers found: {len(results)}")
    
    # Try parsing titles and links
    parsed = 0
    for idx, div in enumerate(results[:5]):
        a_title = div.select_one("a.result__snippet, a.result__url")
        if a_title:
            title = a_title.get_text(strip=True)
            href = a_title["href"]
            print(f"  Result {idx+1}: Title='{title[:60]}', Href='{href}'")
            parsed += 1
    if parsed == 0:
        # Fallback to direct 'a' tags with class containing 'result'
        links = ddg_soup.select("a[class*='result']")
        print(f"Fallback direct result links count: {len(links)}")
        for idx, l in enumerate(links[:5]):
             print(f"  Link {idx+1}: Text='{l.get_text(strip=True)[:50]}', Href='{l['href']}'")
except Exception as e:
    print(f"Error testing DDG: {e}")
