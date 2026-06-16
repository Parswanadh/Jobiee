import pandas as pd
import json

excel_file = "bangalore_ai_companies_enriched.xlsx"

try:
    # Read sheet "🏢 All Companies"
    df = pd.read_excel(excel_file, sheet_name="🏢 All Companies", header=2)
    print("Columns:", df.columns.tolist())
    print("Total rows:", len(df))
    
    # Save a JSON file with basic company data for easier analysis
    records = df[["Company Name", "Type", "Description", "AI Domain / Tags", "Email (if found)", "Website"]].to_dict(orient="records")
    with open("temp_companies.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
    print("Saved temp_companies.json")
    
except Exception as e:
    print("Error reading excel:", e)
