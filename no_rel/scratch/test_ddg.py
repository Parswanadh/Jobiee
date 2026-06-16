import requests
from bs4 import BeautifulSoup
import urllib.parse
from fake_useragent import UserAgent

ua = UserAgent()

def search_ddg(query):
    url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote_plus(query)}"
    headers = {
        "User-Agent": ua.random,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            results = []
            for a in soup.select("a.result__snippet"):
                results.append(a.get_text(strip=True))
            return results
        else:
            print(f"Status code: {resp.status_code}")
    except Exception as e:
        print(f"Error: {e}")
    return []

if __name__ == "__main__":
    q = "CRED Bangalore contact email"
    print(f"Searching: {q}")
    res = search_ddg(q)
    print("Results:")
    for r in res[:5]:
        print("-", r)
