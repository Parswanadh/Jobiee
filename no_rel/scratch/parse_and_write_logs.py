import os
import re
import sys
import openpyxl
from openpyxl.styles import Font

# Force stdout to use utf-8 encoding to prevent Windows cp1252 encoding crashes
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

LOG_FILE = r"C:\Users\parshu\.gemini\antigravity-cli\brain\643ab40b-3c0d-4b8f-88bd-1f579c782cc6\.system_generated\tasks\task-2578.log"
EXCEL_FILE = "bangalore_ai_companies_enriched.xlsx"

# Dictionary to hold the parsed results
results = {}

print("Parsing log file...")

# Regular expression patterns
found_pattern = re.compile(r"\[FOUND \([^)]+\)\]\s+(.*?)\s+->\s+Email:\s*(.*?)(?:\s*\|\s*Jobs:\s*(.*?))?$")
link_pattern = re.compile(r"\[LINK ONLY\]\s+(.*?)\s+->\s+Careers Link:\s*(.*?)$")

if not os.path.exists(LOG_FILE):
    print(f"Error: Log file not found at {LOG_FILE}")
    sys.exit(1)

with open(LOG_FILE, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        # Try matching FOUND
        m = found_pattern.search(line)
        if m:
            name = m.group(1).strip()
            email = m.group(2).strip()
            jobs = m.group(3).strip() if m.group(3) else ""
            key = name.lower().strip()
            if key not in results:
                results[key] = {"name": name, "email": email, "jobs_link": jobs}
            else:
                if email:
                    results[key]["email"] = email
                if jobs:
                    results[key]["jobs_link"] = jobs
            # Strip emojis for safe print
            safe_name = name.encode('ascii', 'ignore').decode().strip()
            print(f"Parsed FOUND: '{safe_name}' -> Email: '{email}', Jobs: '{jobs}'")
            continue
            
        # Try matching LINK ONLY
        m = link_pattern.search(line)
        if m:
            name = m.group(1).strip()
            jobs = m.group(2).strip()
            key = name.lower().strip()
            if key not in results:
                results[key] = {"name": name, "email": "", "jobs_link": jobs}
            else:
                if jobs:
                    results[key]["jobs_link"] = jobs
            safe_name = name.encode('ascii', 'ignore').decode().strip()
            print(f"Parsed LINK: '{safe_name}' -> Jobs: '{jobs}'")

print(f"\nParsed {len(results)} total leads from log file. Writing to Excel in-place...")

if not results:
    print("No results to write. Exiting.")
    sys.exit(0)

# Open workbook
try:
    wb = openpyxl.load_workbook(EXCEL_FILE)
    
    for sheet_name in ["🏢 All Companies", "📧 Cold Mail Tracker"]:
        if sheet_name not in wb.sheetnames:
            print(f"Sheet '{sheet_name}' not found in workbook!")
            continue
        ws = wb[sheet_name]
        
        # Find column mappings
        col_map = {}
        for col in range(1, ws.max_column + 1):
            header = ws.cell(row=3 if sheet_name == "🏢 All Companies" else 2, column=col).value
            if header:
                col_map[header] = col
                
        name_col = col_map.get("Company Name")
        email_col = col_map.get("Email (if found)")
        jobs_col = col_map.get("Internship / Jobs Link")
        
        if not name_col:
            print(f"Company Name column not found in sheet '{sheet_name}'!")
            continue
            
        start_row = 4 if sheet_name == "🏢 All Companies" else 3
        updated_emails = 0
        updated_jobs = 0
        
        for row in range(start_row, ws.max_row + 1):
            name_val = ws.cell(row=row, column=name_col).value
            if name_val:
                key = str(name_val).strip().lower()
                if key in results:
                    data = results[key]
                    
                    # 1. Update Email if found
                    if email_col and data["email"]:
                        ws.cell(row=row, column=email_col, value=data["email"])
                        updated_emails += 1
                        
                    # 2. Update Jobs Link if found
                    if jobs_col and data["jobs_link"]:
                        cell = ws.cell(row=row, column=jobs_col, value=data["jobs_link"])
                        cell.hyperlink = data["jobs_link"]
                        cell.font = Font(name="Segoe UI", size=10, color="4361ee", underline="single")
                        updated_jobs += 1
                        
        safe_sheet = sheet_name.encode('ascii', 'ignore').decode().strip()
        print(f"Updated sheet '{safe_sheet}': {updated_emails} emails, {updated_jobs} jobs links.")
        
    wb.save(EXCEL_FILE)
    print(f"\n[SUCCESS] Excel spreadsheet '{EXCEL_FILE}' successfully updated with parsed log leads!")
except Exception as e:
    print(f"Excel error: {e}")
