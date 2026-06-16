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

# 1. Internshala class list
print("--- INTERNSHALA CLASSES & TAGS ---")
resp = requests.get("https://internshala.com/internships/artificial-intelligence-internship", headers=get_headers(), timeout=10)
soup = BeautifulSoup(resp.text, "lxml")

# List first 100 classes found on any div on the page
div_classes = set()
for d in soup.find_all("div", class_=True):
    for c in d["class"]:
        div_classes.add(c)
print(f"Sample of Div classes: {sorted(list(div_classes))[:40]}")

# Let's search for divs that look like cards/listings
# Usually they contain company names or roles. Let's search for text containing "company_name" or "company"
company_containers = []
for el in soup.find_all(class_=True):
    classes = " ".join(el["class"])
    if "company" in classes or "card" in classes or "internship" in classes or "container" in classes:
        # Check if it has an h3 or h4 or a
        company_containers.append((el.name, classes))

print(f"Company/card/internship-related classes count: {len(company_containers)}")
for tag, cls in company_containers[:20]:
    print(f"  <{tag} class='{cls}'>")

# Search for any element that has text "company_name" in its class
exact_matches = soup.find_all(class_=lambda x: x and "company_name" in x)
print(f"Exact 'company_name' class matches: {len(exact_matches)}")

# Print a small section of text from the page to see how companies are listed
# Let's search for "Example University" or other company names, or look for <a> tags with href containing "/company/" or similar
company_links = soup.find_all("a", href=True)
print(f"Total <a> tags: {len(company_links)}")
for a in company_links[:30]:
    href = a["href"]
    text = a.get_text(strip=True)
    if text and ("/internship/" in href or "/company/" in href or "detail" in href):
        print(f"  <a> Text: '{text}', Href: '{href}'")

# 2. Google search dump
print("\n--- GOOGLE SEARCH DUMP ---")
resp = requests.get("https://www.google.com/search?q=AI+startup+India", headers=get_headers(), timeout=10)
soup = BeautifulSoup(resp.text, "lxml")
print("All <a> tags in Google search response:")
for a in soup.find_all("a", href=True)[:40]:
    print(f"  Text: '{a.get_text(strip=True)[:40]}', Href: '{a['href'][:100]}'")
