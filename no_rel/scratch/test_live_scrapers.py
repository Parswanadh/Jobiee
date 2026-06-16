import scraper

print("--- RUNNING DIAGNOSTIC SCRAPE ON MODIFIED scraper.py ---")

# Run Internshala scraper on one URL
print("\nTesting _scrape_internshala_single...")
url = "https://internshala.com/internships/artificial-intelligence-internship"
count = scraper._scrape_internshala_single(url)
print(f"Success! Harvested {count} entries from Internshala.")

# Run DuckDuckGo search scraper on one query
print("\nTesting _scrape_google_single (DDG-backed)...")
q = "AI startup India"
count2 = scraper._scrape_google_single(q)
print(f"Success! Harvested {count2} entries from search.")

# Print some harvested companies
print("\nHarvested companies:")
for idx, (k, c) in enumerate(list(scraper.SCRAPED_COMPANIES.items())[:10]):
    print(f"Company {idx+1}: Name='{c['Company Name']}', Website='{c['Website']}', Tags='{c['AI Domain / Tags']}', Link='{c['Internship / Jobs Link']}'")
