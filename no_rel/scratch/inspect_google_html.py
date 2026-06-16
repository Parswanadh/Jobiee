import requests
from bs4 import BeautifulSoup
import urllib.parse
from fake_useragent import UserAgent

ua = UserAgent()

def main():
    q = "CRED Bangalore contact email"
    url = f"https://www.google.com/search?q={urllib.parse.quote_plus(q)}"
    headers = {
        "User-Agent": ua.random,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }
    
    resp = requests.get(url, headers=headers, timeout=10)
    if resp.status_code != 200:
        print("Failed to load Google page.")
        return
        
    soup = BeautifulSoup(resp.text, "lxml")
    
    # Let's inspect some elements in the body
    print("Page Title:", soup.title.get_text() if soup.title else "None")
    
    # Save a small portion of the HTML body to inspect classes
    body_text = soup.body.get_text() if soup.body else ""
    print(f"Body text length: {len(body_text)}")
    
    # Print the first 500 characters of the body text
    print("\nFirst 500 chars of body text:")
    print(body_text[:500])
    
    # Let's find all divs with classes to see what Google uses
    div_classes = set()
    for div in soup.find_all("div", class_=True):
        for c in div["class"]:
            div_classes.add(c)
    print("\nSome div classes found:", sorted(list(div_classes))[:30])
    
    # Let's find all anchor links with href
    links = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        text = a.get_text(strip=True)
        if "/url?q=" in href:
            links.append((text, href))
            
    print(f"\nFound {len(links)} Google search result links:")
    for t, h in links[:10]:
        print(f"  Text: {t[:40]} | URL: {h[:60]}")

if __name__ == "__main__":
    main()
