import json

try:
    with open("scratch/workflow_log.json", "r") as f:
        data = json.load(f)
        
    mail_checkers = [d for d in data if d.get("active_agent") == "Mail Checker" and d.get("status") == "Success"]
    print(f"Total Mail Checker successful runs: {len(mail_checkers)}")
    
    company_mails = {}
    for r in mail_checkers:
        if r.get("mail_draft"):
            company_mails[r.get("company_name")] = r.get("mail_draft")
            
    for company, draft in company_mails.items():
        print(f"\n======================================")
        print(f"COMPANY OUTREACH: {company.upper()}")
        print(f"======================================")
        print(f"Subject: {draft.get('subject')}")
        print(f"Body:\n{draft.get('body')}")
except Exception as e:
    print(f"Error: {e}")
