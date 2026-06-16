import openpyxl
import os

def main():
    path = "bangalore_ai_companies_enriched.xlsx"
    if not os.path.exists(path):
        print(f"File not found: {path}")
        return
        
    wb = openpyxl.load_workbook(path)
    print("Sheet names:", [s.encode('ascii', 'ignore').decode('ascii') for s in wb.sheetnames])
    
    for sheet_name in wb.sheetnames:
        safe_name = sheet_name.encode('ascii', 'ignore').decode('ascii').strip()
        ws = wb[sheet_name]
        print(f"\nSheet: {safe_name} (Max row: {ws.max_row}, Max col: {ws.max_column})")
        
        # Print first 5 rows
        for r in range(1, min(6, ws.max_row + 1)):
            row_vals = []
            for c in range(1, ws.max_column + 1):
                val = ws.cell(r, c).value
                if val is not None:
                    if isinstance(val, str):
                        row_vals.append(f"C{c}: {val.encode('ascii', 'ignore').decode('ascii')[:40]}")
                    else:
                        row_vals.append(f"C{c}: {val}")
            if row_vals:
                print(f"  Row {r}: {row_vals}")

if __name__ == "__main__":
    main()
