import sys
import os
import json

# Ensure workspace root is in path
sys.path.append(os.getcwd())

from agentic_outreach_pipeline import compile_resume_pdf, load_profile

def dry_run():
    print("=== STARTING DYNAMIC PROJECT LAYOUT DRY RUN ===")
    profile = load_profile()
    
    # Load authentic resume draft from workflow_log.json
    try:
        with open("scratch/workflow_log.json", "r") as f:
            data = json.load(f)
            
        resume_runs = [d for d in data if d.get("active_agent") == "Resume Maker" and d.get("status") == "Success" and d.get("resume_draft")]
        if not resume_runs:
            print("[Warning] No Resume Maker logs found in workflow_log.json. Building fallback test draft.")
            draft = {
                "professional_summary": profile.get("professional_summary"),
                "tailored_projects": [
                    {
                        "title": p["title"],
                        "tailored_description": p["description"],
                        "tailored_impact": p.get("impact", [])
                    } for p in profile.get("projects", [])
                ],
                "tailored_skills": {
                    "languages": profile["skills"].get("languages", []),
                    "frameworks": profile["skills"].get("generative_ai", []) + profile["skills"].get("tools", []),
                    "concepts": profile["skills"].get("hardware", [])
                }
            }
        else:
            # Find the Cynlr run or take the latest
            cynlr_runs = [r for r in resume_runs if r.get("company_name") == "Cynlr"]
            draft = cynlr_runs[-1].get("resume_draft") if cynlr_runs else resume_runs[-1].get("resume_draft")
            
        company_name = "Cynlr Dry Run"
        print(f"Loaded dynamic resume draft. Tailored Projects: {len(draft.get('tailored_projects', []))} items.")
        
        # Execute compile_resume_pdf (will print the dynamic space audit height checks)
        pdf_path = compile_resume_pdf(company_name, profile, draft, {"ats_score": 95})
        print(f"\n[DRY RUN SUCCESS] PDF compiled at: '{pdf_path}'")
        
    except Exception as e:
        print(f"[DRY RUN ERROR] Failed: {e}")
        import traceback; traceback.print_exc()

if __name__ == "__main__":
    dry_run()
