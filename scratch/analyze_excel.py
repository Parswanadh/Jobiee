import pandas as pd
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

excel_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "bangalore_ai_companies_enriched.xlsx"))
df = pd.read_excel(excel_path, sheet_name="🏢 All Companies")
print("First 15 rows of '🏢 All Companies':")
for idx, row in df.head(15).iterrows():
    print(f"Row {idx}: {list(row.values)}")
