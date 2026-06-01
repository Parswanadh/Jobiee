import pandas as pd
import os

EXCEL_FILE = "bangalore_ai_companies_enriched.xlsx"

# The 40 least suitable companies
UNSUITABLE_LIST = [
    "Course5 Intelligence", "Amazon AI / AWS AI", "PhonePe", "CRED", "Navi", "Classplus", 
    "Eruditus", "BodhiTree Systems", "Accenture Applied Intelligence", "Affine", "Capgemini Invent", 
    "AIRA Matrix", "Absolutdata", "Examly", "CognitiveScale", "Cuemath", "Bridgei2i Analytics Solutions", 
    "Scaler Academy", "TopHire", "Tiger Analytics", "Teg Analytics", "Tredence", "TCS AI", "NeenOpal", 
    "Lead School", "Infosys AI", "LatentView Analytics", "Lymbyc", "InterviewBit", "Infinite Analytics", 
    "Great Learning", "Byju's", "SapientRazorfish", "Upgrad", "Wipro AI", "Srijan Technologies", 
    "IISc - AI Center / Department of AI", "GE HealthCare (Bangalore R&D)", "Bosch Healthcare", "Cognex"
]

def main():
    if not os.path.exists(EXCEL_FILE):
        print(f"Error: File '{EXCEL_FILE}' not found!")
        return
        
    df = pd.read_excel(EXCEL_FILE, sheet_name="🏢 All Companies", skiprows=2)
    df.columns = [c.strip() for c in df.columns]
    
    unsuitable_records = []
    seen_names = set()
    
    # 1. Add the matching ones from our hand-curated list first
    for idx, row in df.iterrows():
        c_name = str(row.get("Company Name", "")).strip()
        c_name_lower = c_name.lower()
        
        is_in_curated = False
        matched_curated = ""
        for u_name in UNSUITABLE_LIST:
            u_lower = u_name.lower().strip()
            if u_lower == c_name_lower or u_lower in c_name_lower or c_name_lower in u_lower:
                is_in_curated = True
                matched_curated = u_name
                break
                
        if is_in_curated:
            email = str(row.get("Email (if found)", "")).strip()
            website = str(row.get("Website", "")).strip()
            desc = str(row.get("Description", "")).strip()
            c_type = str(row.get("Type", "")).strip()
            
            if email and email != "nan" and email != "":
                seen_names.add(c_name_lower)
                unsuitable_records.append({
                    "name": c_name,
                    "type": c_type if c_type and c_type != "nan" else "AI/IT Services",
                    "email": email,
                    "website": website,
                    "description": desc,
                    "reason": "Traditional IT consulting or generic service firm with no core hardware or agent R&D focus."
                })
                
    # 2. Add other companies from the sheet that fit unsuitability criteria
    unsuitable_keywords = ['edtech', 'fintech', 'loyalty', 'payroll', 'tax', 'accounting', 'outsourcing', 'staffing', 'e-commerce', 'delivery', 'consulting', 'agency']
    
    for idx, row in df.iterrows():
        c_name = str(row.get("Company Name", "")).strip()
        c_name_lower = c_name.lower()
        
        if c_name_lower in seen_names:
            continue
            
        c_type = str(row.get("Type", "")).strip().lower()
        desc = str(row.get("Description", "")).strip().lower()
        email = str(row.get("Email (if found)", "")).strip()
        website = str(row.get("Website", "")).strip()
        
        if not email or email == "nan" or email == "":
            continue
            
        # Check if type or description matches unsuitable criteria
        is_unsuitable = False
        reason = ""
        
        if any(k in c_type for k in ['edtech', 'education', 'learning', 'tutoring']):
            is_unsuitable = True
            reason = "EdTech platform focusing on student curricula or tutor matching; zero hardware or stateful NLP R&D."
        elif any(k in c_type for k in ['fintech', 'finance', 'payment', 'lending', 'billing', 'accounting']):
            is_unsuitable = True
            reason = "Fintech product focused on basic transactions, lending portals, or card billing; no core AI framework/silicon."
        elif any(k in c_type for k in ['consulting', 'services', 'agency', 'it services']):
            is_unsuitable = True
            reason = "Traditional IT consulting or client services agency with no native AI/hardware product."
        elif any(k in desc for k in unsuitable_keywords):
            is_unsuitable = True
            reason = "Company description indicates standard operational software (SaaS), HR recruitment, e-commerce, or transactional portal."
            
        if is_unsuitable:
            seen_names.add(c_name_lower)
            unsuitable_records.append({
                "name": c_name,
                "type": row.get("Type", "SaaS"),
                "email": email,
                "website": website,
                "description": row.get("Description", ""),
                "reason": reason
            })
            
    print(f"Total unsuitable leads with emails identified: {len(unsuitable_records)}")
    
    # Select the top 30
    top_30_unsuitable = unsuitable_records[:30]
    
    # Save a JSON file with top 30 unsuitable companies
    import json
    with open("top_30_unsuitable_with_emails.json", "w", encoding="utf-8") as f:
        json.dump(top_30_unsuitable, f, indent=2, ensure_ascii=False)
    print("Saved top_30_unsuitable_with_emails.json")
    
    # Let's print the table to the console
    for i, r in enumerate(top_30_unsuitable, 1):
        print(f"{i}. {r['name']} | {r['email']}")

if __name__ == "__main__":
    main()
