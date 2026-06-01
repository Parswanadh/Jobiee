import pandas as pd
import requests
import urllib3
from fake_useragent import UserAgent
from concurrent.futures import ThreadPoolExecutor, as_completed

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
ua = UserAgent()

def get_headers():
    return {
        "User-Agent": ua.random,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Connection": "keep-alive"
    }

def test_site(name, website):
    if not website or not isinstance(website, str) or not website.startswith("http"):
        return name, "Invalid URL"
    try:
        resp = requests.get(website, headers=get_headers(), timeout=8, verify=False)
        return name, f"HTTP {resp.status_code}"
    except Exception as e:
        return name, f"Error: {type(e).__name__}"

def main():
    df = pd.read_excel("bangalore_ai_companies_enriched.xlsx", sheet_name="🏢 All Companies", skiprows=2)
    df.columns = [c.strip() for c in df.columns]
    
    missing = df[df["Email (if found)"].isna() | (df["Email (if found)"].astype(str).str.strip() == "")]
    print(f"Total missing: {len(missing)}")
    
    # Test top 30 missing sites
    companies = missing[["Company Name", "Website"]].head(30).to_dict(orient="records")
    
    print("\nTesting HTTP responses for top 30 missing websites...")
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {pool.submit(test_site, c["Company Name"], c["Website"]): c["Company Name"] for c in companies}
        for f in as_completed(futures):
            name, res = f.result()
            print(f"  {name:<35} -> {res}")

if __name__ == "__main__":
    main()
