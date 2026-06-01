import requests
from bs4 import BeautifulSoup
import urllib.parse
from fake_useragent import UserAgent
import re

ua = UserAgent()

def search_google(query):
    url = f"https://www.google.com/search?q={urllib.parse.quote_plus(query)}"
    headers = {
        "User-Agent": ua.random,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Connection": "keep-alive"
    }
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        print(f"Google Response Status: {resp.status_code}, Length: {len(resp.text)}")
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            snippets = []
            for div in soup.select("div.g, div.tF2Cxc"):
                snippet_el = div.select_one("div.VwiC3b, span.st")
                if snippet_el:
                    snippets.append(snippet_el.get_text(strip=True))
            return snippets
    except Exception as e:
        print(f"Error: {e}")
    return []

if __name__ == "__main__":
    q = "CRED Bangalore contact email"
    print(f"Searching: {q}")
    snippets = search_google(q)
    print(f"Found {len(snippets)} snippets")
    for s in snippets[:3]:
        print("-", s[:100])
