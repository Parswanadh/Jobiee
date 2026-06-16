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

print("--- ANALYZING INTERNSHALA TREE ---")
resp = requests.get("https://internshala.com/internships/artificial-intelligence-internship", headers=get_headers(), timeout=10)
soup = BeautifulSoup(resp.text, "lxml")

exact_matches = soup.find_all(class_=lambda x: x and "company_name" in x)
if exact_matches:
    el = exact_matches[0]
    print(f"Company name element: Tag='{el.name}', Text='{el.get_text(strip=True)}'")
    
    # Climb up parents and search for roles/links in them
    parent = el.parent
    for i in range(4):
        if not parent:
            break
        print(f"\nParent level {i+1}: Tag='{parent.name}', Classes='{parent.get('class')}'")
        
        # Search for role/links inside this parent container
        profile = parent.select_one("[class*='profile'], [class*='role']")
        if profile:
            print(f"  Found potential role element: Tag='{profile.name}', Classes='{profile.get('class')}', Text='{profile.get_text(strip=True)}'")
            
        link = parent.select_one("a[href*='/detail/'], a[href*='/internship/']")
        if link:
            print(f"  Found potential link element: Href='{link['href']}', Text='{link.get_text(strip=True)[:40]}'")
            
        parent = parent.parent
else:
    print("No matches found.")
