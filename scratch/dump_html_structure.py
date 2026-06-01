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

# 1. Inspect Internshala
print("--- INSPECTING INTERNSHALA ---")
resp = requests.get("https://internshala.com/internships/artificial-intelligence-internship", headers=get_headers(), timeout=10)
soup = BeautifulSoup(resp.text, "lxml")
items = soup.select("div.internship_meta, div[id^='internship_']")
if items:
    print(f"Found {len(items)} items. Dumping HTML of the first item:")
    print(items[0].prettify()[:1500]) # First 1500 characters
else:
    print("No items found on Internshala using selectors div.internship_meta or div[id^='internship_']")

# 2. Inspect Google Search
print("\n--- INSPECTING GOOGLE SEARCH ---")
resp = requests.get("https://www.google.com/search?q=AI+startup+India&num=20", headers=get_headers(), timeout=10)
soup = BeautifulSoup(resp.text, "lxml")
# Search for all elements containing href
links = []
for a in soup.find_all("a", href=True):
    href = a["href"]
    # Filter search result links
    if "/url?q=" in href:
        links.append(href)
print(f"Found {len(links)} links using direct /url?q= href matching. Sample:")
for l in links[:5]:
    print(f"  Link: {l}")
