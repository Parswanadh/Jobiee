import pandas as pd
import os

EXCEL_FILE = "bangalore_ai_companies_enriched.xlsx"

# The 40 least suitable companies listed in the report
UNSUITABLE_LIST = [
    "Course5 Intelligence",
    "Amazon AI / AWS AI",
    "PhonePe",
    "CRED",
    "Navi",
    "Classplus",
    "Eruditus",
    "BodhiTree Systems",
    "Accenture Applied Intelligence",
    "Affine",
    "Capgemini Invent",
    "AIRA Matrix",
    "Absolutdata",
    "Examly",
    "CognitiveScale",
    "Cuemath",
    "Bridgei2i Analytics Solutions",
    "Scaler Academy",
    "TopHire",
    "Tiger Analytics",
    "Teg Analytics",
    "Tredence",
    "TCS AI",
    "NeenOpal",
    "Lead School",
    "Infosys AI",
    "LatentView Analytics",
    "Lymbyc",
    "InterviewBit",
    "Infinite Analytics",
    "Great Learning",
    "Byju's",
    "SapientRazorfish",
    "Upgrad",
    "Wipro AI",
    "Srijan Technologies",
    "IISc - AI Center / Department of AI",
    "GE HealthCare (Bangalore R&D)",
    "Bosch Healthcare",
    "Cognex"
]

def main():
    if not os.path.exists(EXCEL_FILE):
        print(f"Error: File '{EXCEL_FILE}' not found!")
        return
        
    df = pd.read_excel(EXCEL_FILE, sheet_name="🏢 All Companies", skiprows=2)
    df.columns = [c.strip() for c in df.columns]
    
    # Let's map unsuitable list to exact names in sheet (case-insensitive)
    unsuitable_names_lower = [name.lower().strip() for name in UNSUITABLE_LIST]
    
    records = []
    for idx, row in df.iterrows():
        c_name = str(row.get("Company Name", "")).strip()
        c_name_lower = c_name.lower()
        
        # Check if it's in our unsuitable list
        is_unsuitable = False
        match_name = ""
        for u_name in UNSUITABLE_LIST:
            u_lower = u_name.lower().strip()
            # Direct match or substring match
            if u_lower == c_name_lower or u_lower in c_name_lower or c_name_lower in u_lower:
                is_unsuitable = True
                match_name = u_name
                break
                
        if is_unsuitable:
            email = str(row.get("Email (if found)", "")).strip()
            website = str(row.get("Website", "")).strip()
            desc = str(row.get("Description", "")).strip()
            c_type = str(row.get("Type", "")).strip()
            
            if email and email != "nan" and email != "":
                records.append({
                    "original_name": c_name,
                    "matched_unsuitable": match_name,
                    "type": c_type if c_type and c_type != "nan" else "AI/IT Services",
                    "email": email,
                    "website": website,
                    "description": desc
                })
                
    print(f"Found {len(records)} unsuitable companies that have emails.")
    
    # Sort and take top 30
    print("\nTop 30 Unsuitable Companies with Emails:")
    print("-" * 100)
    for i, r in enumerate(records[:30], 1):
        print(f"{i}. {r['original_name']} ({r['type']})")
        print(f"   Email: {r['email']}")
        print(f"   Website: {r['website']}")
        print(f"   Description: {r['description'][:100]}...")
        print("-" * 100)

if __name__ == "__main__":
    main()
