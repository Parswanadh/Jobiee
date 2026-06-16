import requests
from bs4 import BeautifulSoup
import urllib.parse
from fake_useragent import UserAgent

ua = UserAgent()

def test_ask(query):
    url = f"https://www.ask.com/web?q={urllib.parse.quote_plus(query)}"
    headers = {"User-Agent": ua.random}
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        print(f"Ask.com: HTTP {resp.status_code}, Length {len(resp.text)}")
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            results = [div.get_text(strip=True) for div in soup.select("p.PartialSearchResults-item-abstract")]
            return results
    except Exception as e:
        print(f"Ask.com error: {e}")
    return []

def test_yahoo(query):
    url = f"https://search.yahoo.com/search?q={urllib.parse.quote_plus(query)}"
    headers = {"User-Agent": ua.random}
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        print(f"Yahoo: HTTP {resp.status_code}, Length {len(resp.text)}")
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "lxml")
            results = [div.get_text(strip=True) for div in soup.select("div.compText, div.compAbstract")]
            return results
    except Exception as e:
        print(f"Yahoo error: {e}")
    return []

if __name__ == "__main__":
    q = "CRED Bangalore contact email"
    print(f"Testing Yahoo and Ask for query: '{q}'\n")
    
    print("Yahoo results:")
    y_res = test_yahoo(q)
    for r in y_res[:3]:
        print("-", r[:120])
        
    print("\nAsk.com results:")
    a_res = test_ask(q)
    for r in a_res[:3]:
        print("-", r[:120])
