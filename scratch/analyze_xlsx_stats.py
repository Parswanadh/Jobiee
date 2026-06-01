import pandas as pd
import os
import sys
from collections import Counter
import re

sys.stdout.reconfigure(encoding='utf-8')

excel_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "bangalore_ai_companies_enriched.xlsx"))

# 1. Load All Companies sheet (header is row 1 of the file, skipped row 0 metadata)
df_all = pd.read_excel(excel_path, sheet_name="🏢 All Companies", skiprows=2)
df_all.columns = [str(c).strip().replace("\n", " ") for c in df_all.columns]

# 2. Load Tracker (header is row 1 of the sheet, skipped row 0 metadata banner)
df_track = pd.read_excel(excel_path, sheet_name="📧 Cold Mail Tracker", header=1)
df_track.columns = [str(c).strip().replace("\n", " ") for c in df_track.columns]

# 3. Load Requirements (header is row 1 of the sheet, skipped row 0 metadata banner)
df_req = pd.read_excel(excel_path, sheet_name="📋 Internship Requirements", header=1)
df_req.columns = [str(c).strip().replace("\n", " ") for c in df_req.columns]

print("=== SPREADSHEET GENERAL STATISTICS ===")
total_all = len(df_all)
print("Total Companies Scraped:", total_all)

# Type distribution
type_counts = df_all['Type'].fillna("Unknown").value_counts().to_dict()
print("\nCompany Type Distribution:")
for t, count in type_counts.items():
    print(f"  {t}: {count}")

# Email status
emails_scraped = df_all['Email (if found)'].dropna().astype(str).str.strip()
emails_scraped = emails_scraped[emails_scraped != ""].count()
emails_percentage = (emails_scraped / total_all) * 100
print(f"\nEmail Collection Rate: {emails_scraped} / {total_all} ({emails_percentage:.2f}%)")

# Internship / Jobs link collection rate
jobs_scraped = df_all['Internship / Jobs Link'].dropna().astype(str).str.strip()
jobs_scraped = jobs_scraped[jobs_scraped != ""].count()
jobs_percentage = (jobs_scraped / total_all) * 100
print(f"Jobs/Internship Portal Collection Rate: {jobs_scraped} / {total_all} ({jobs_percentage:.2f}%)")

# 4. Requirements Sheet Analysis
print("\n=== INTERNSHIP REQUIREMENTS SHEET ANALYSIS ===")
total_reqs = len(df_req)
print("Total Structured Internship Profiles:", total_reqs)

# Internship roles distribution
role_counts = df_req['Typical Internship Role'].fillna("Unknown").value_counts().head(10).to_dict()
print("\nTop 10 Internship Roles:")
for r, count in role_counts.items():
    print(f"  {r}: {count}")

# Tech stack analysis
tech_list = []
for tech_str in df_req['Target Tech Stack'].dropna().astype(str):
    parts = [p.strip() for p in re.split(r'[,;]', tech_str)]
    tech_list.extend([p for p in parts if p != ""])

tech_counts = Counter(tech_list).most_common(15)
print("\nTop 15 Most Demanded Tech Stack Tools:")
for t, count in tech_counts:
    print(f"  {t}: {count}")

# Domain concepts analysis
domain_list = []
for dom_str in df_req['Required Domain Concepts'].dropna().astype(str):
    parts = [p.strip() for p in re.split(r'[,;]', dom_str)]
    domain_list.extend([p for p in parts if p != ""])

domain_counts = Counter(domain_list).most_common(15)
print("\nTop 15 Most Demanded Domain Concepts:")
for d, count in domain_counts:
    print(f"  {d}: {count}")

# 5. Cold Mail Tracker status
print("\n=== COLD MAIL OUTREACH TRACKER STATUS ===")
print("Tracker columns:", df_track.columns.tolist())
status_counts = df_track['Status'].fillna("Not Attempted").value_counts().to_dict()
print("Outreach Dispatch Tracking:")
for s, count in status_counts.items():
    print(f"  {s}: {count}")
