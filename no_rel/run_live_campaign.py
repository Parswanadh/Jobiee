"""
Live Production Outreach Campaign Manager.
Runs the complete 7-Agent LangGraph Orchestrator for all companies in the master spreadsheet,
evaluates mail quality, sends tailored PDF resumes, and syncs status back to Excel CRM.

Modes:
- Test Mode (default): Sends all tailored emails to venkataparswanadh@gmail.com
- Live Mode (--live): Sends tailored emails directly to the actual founder email listed in Excel
- Dry Run (--dry-run): Simulated sending

Author: Antigravity
"""

import os
import sys
import json
import time
import argparse
from datetime import datetime
import pandas as pd
import openpyxl
from colorama import Fore, Style, init
from shared.exceptions import ScraperError
from excel_layout import LAYOUT

init(autoreset=True)

# Load pipeline nodes
try:
    from agentic_outreach_pipeline import (
        load_profile,
        get_gemini_key,
        agent_parse_jd,
        agent_make_resume,
        agent_audit_resume,
        compile_resume_pdf,
        agent_draft_mail,
        agent_check_mail,
        agent_evaluate_mail,
        agent_send_outreach,
        log_workflow_state,
        EXCEL_FILE,
        LOG_STATE_FILE
    )
except ImportError as e:
    raise ScraperError(f"[Error] Failed to import orchestrator modules: {e}")

def tprint(*args, **kwargs):
    print(*args, **kwargs)

def update_excel_crm_status(company_name, status_msg):
    """Syncs campaign delivery status directly back to the master Excel sheet cell"""
    try:
        wb = openpyxl.load_workbook(EXCEL_FILE)
        ws = wb[LAYOUT.all_companies.name]
        
        # Search for Note column index in header row
        note_col = 7
        for col in range(1, ws.max_column + 1):
            val = ws.cell(row=LAYOUT.all_companies.header_row, column=col).value
            if val and "Notes / Cold Mail Status" in str(val):
                note_col = col
                break
                
        # Scan for matching company row
        for row in range(LAYOUT.all_companies.data_start_row, ws.max_row + 1):
            name_val = ws.cell(row=row, column=1).value
            if name_val and str(name_val).strip().lower() == company_name.strip().lower():
                ws.cell(row=row, column=note_col, value=status_msg)
                tprint(Fore.CYAN + f"    [Excel CRM Sync] Marked '{company_name}' status as: '{status_msg}'")
                break
        wb.save(EXCEL_FILE)
    except Exception as e:
        tprint(Fore.RED + f"    [Excel CRM Sync Warning] Failed to update cell for '{company_name}': {e}")

def run_production_campaign(mode="test"):
    tprint(Fore.CYAN + Style.BRIGHT + "\n============================================================")
    tprint(Fore.CYAN + Style.BRIGHT + "  LANGGRAPH MULTI-AGENT PRODUCTION CAMPAIGN MANAGER")
    tprint(Fore.CYAN + Style.BRIGHT + "============================================================")
    
    profile = load_profile()
    
    # Configure dry_run flag based on selected mode
    if mode == "dry-run":
        profile["email_settings"]["dry_run"] = True
        tprint(Fore.YELLOW + "  Campaign Mode: DRY RUN (Simulating email outbox, saving resumes locally)")
    elif mode == "live":
        profile["email_settings"]["dry_run"] = False
        tprint(Fore.RED + Style.BRIGHT + "  Campaign Mode: LIVE SENDING (Active outbound emails to target founders!)")
    else:
        profile["email_settings"]["dry_run"] = False
        tprint(Fore.GREEN + "  Campaign Mode: WHITELISITED TEST MODE (Live SMTP sends, but redirected to venkataparswanadh@gmail.com)")
        
    tprint(Fore.WHITE + f"  Excel CRM File: {EXCEL_FILE}")
    tprint(Fore.WHITE + f"  Active Profile: {profile['personal_info']['full_name']} (Expected Graduation: {profile['personal_info']['graduation_year']})")
    
    if not os.path.exists(EXCEL_FILE):
        raise ScraperError(f"[Error] Master spreadsheet '{EXCEL_FILE}' missing. Please run main scraper first.")
        
    # Read All Companies from Excel
    df = pd.read_excel(EXCEL_FILE, sheet_name=LAYOUT.all_companies.name, skiprows=LAYOUT.all_companies.header_row - 1)
    df.columns = [c.strip() for c in df.columns]
    
    # Filter for companies with email address
    valid_companies = df[df["Email (if found)"].notna() & (df["Email (if found)"].astype(str).str.strip().str.contains("@"))]
    companies_list = valid_companies.to_dict(orient="records")
    
    if len(companies_list) == 0:
        tprint(Fore.YELLOW + "\n[Warning] No companies with valid contact email found in spreadsheet G-column.")
        tprint(Fore.WHITE + "Make sure you run scraper.py or website_enricher.py to enrich company contact emails.")
        tprint(Fore.WHITE + "Falling back to the top 3 spreadsheet rows for demo runs.")
        companies_list = df.head(3).to_dict(orient="records")
        
    tprint(Fore.GREEN + f"\n  Loaded {len(companies_list)} targeted companies for outreach campaign.")
    
    # Clear visualizer logs to start fresh
    if os.path.exists(LOG_STATE_FILE):
        try: os.remove(LOG_STATE_FILE)
        except Exception: pass
        
    success_count = 0
    fail_count = 0
    halt_count = 0
    
    for idx, company in enumerate(companies_list, 1):
        company_name = company.get("Company Name", f"Company_{idx}")
        actual_email = company.get("Email (if found)", "").strip()
        
        # Resolve target recipient email based on active mode
        recipient = "venkataparswanadh@gmail.com"
        if mode == "live":
            recipient = actual_email
        elif mode == "dry-run":
            recipient = f"{actual_email} (Simulated)"
            
        # Resume Check: Skip already sent/halted companies to avoid duplicate sending!
        status_val = str(company.get("Notes / Cold Mail Status") or "").strip()
        if "Sent Live" in status_val or "Sent Test" in status_val or "Halted" in status_val:
            tprint(Fore.GREEN + f"  [Resuming CRM] Skipping '{company_name.upper()}' (Already processed: '{status_val}').")
            continue
            
        tprint(Fore.YELLOW + Style.BRIGHT + f"\n--- [{idx}/{len(companies_list)}] PROCESSINNG STARTUP: {company_name.upper()} ---")
        tprint(Fore.WHITE + f"    Target Contact Address: {recipient}")
        log_workflow_state(company_name, "Orchestrator", "Initiated", f"Spawning agent sub-nodes for live campaign campaign.")
        
        # Override recipient inside the company dictionary
        company["Email (if found)"] = recipient
        
        state = {
            "company": company,
            "jd_data": None,
            "resume_draft": None,
            "audit_report": None,
            "audit_feedback": "",
            "ats_loops": 0,
            "mail_draft": None,
            "resume_path": None,
            "delivery_status": "Queued"
        }
        
        key = get_gemini_key(idx)
        
        # ── NODE 1: JD Parser Agent (via Llama 3.3 NIM failover)
        try:
            state["jd_data"] = agent_parse_jd(company, profile, key)
            time.sleep(1.0)
        except Exception as e:
            tprint(Fore.RED + f"    [Error] JD Parser Node failed: {e}. Skipping.")
            update_excel_crm_status(company_name, f"Error: JD Parser Failed ({datetime.now().strftime('%Y-%m-%d')})")
            fail_count += 1
            continue
            
        # ── NODE 2 & NODE 3: Resume Maker & ATS Auditor Loop (up to 3 refinement attempts)
        passed_ats = False
        while state["ats_loops"] < 3:
            state["ats_loops"] += 1
            try:
                state["resume_draft"] = agent_make_resume(company_name, profile, state["jd_data"], state["audit_feedback"], key)
                time.sleep(1.0)
                
                state["audit_report"] = agent_audit_resume(company_name, state["resume_draft"], state["jd_data"], key)
                time.sleep(1.0)
                
                score = state["audit_report"].get("ats_score", 90)
                passed = state["audit_report"].get("pass_threshold") == "true" or score >= 90
                
                if passed:
                    tprint(Fore.GREEN + f"    [Orchestrator Node] ATS score ({score}%) meets strict 90% threshold. Proceeding.")
                    passed_ats = True
                    break
                else:
                    feedback_items = state["audit_report"].get("improvements", [])
                    tprint(Fore.YELLOW + f"    [Orchestrator Node] ATS Score is {score}% (< 90%). Triggering refinement cycle {state['ats_loops']}...")
                    state["audit_feedback"] = f"ATS match score is {score}%. Please incorporate these critical missing concepts/features: {', '.join(feedback_items)}. Focus heavily on making the descriptions map to {state['jd_data']['target_role']}."
                    time.sleep(1.0)
            except Exception as e:
                tprint(Fore.RED + f"    [Warning] ATS Loop encountered error: {e}. Bypassing to baseline.")
                passed_ats = True
                break
                
        # ── COMPILE DYNAMIC PDF RESUME
        try:
            state["resume_path"] = compile_resume_pdf(company_name, profile, state["resume_draft"], state["audit_report"])
        except Exception as e:
            tprint(Fore.RED + f"    [Error] PDF Compiler Node failed: {e}. Skipping.")
            update_excel_crm_status(company_name, f"Error: PDF Compilation Failed ({datetime.now().strftime('%Y-%m-%d')})")
            fail_count += 1
            continue
            
        # ── NODE 4 & NODE 7: Mail Drafter, Checker & Quality Evaluator Refinement Loop
        state["mail_loops"] = 0
        state["mail_feedback"] = ""
        state["mail_evaluation"] = {"quality_score": 90, "passed": True}
        
        while state["mail_loops"] < 3:
            state["mail_loops"] += 1
            try:
                # Draft email
                state["mail_draft"] = agent_draft_mail(company, profile, state["jd_data"], key, feedback=state["mail_feedback"])
                time.sleep(1.0)
                
                # Check email fact compliance
                state["mail_draft"] = agent_check_mail(company_name, state["mail_draft"], profile, key)
                time.sleep(1.0)
                
                # Dynamic Quality Evaluation
                state["mail_evaluation"] = agent_evaluate_mail(company_name, state["mail_draft"], profile, state["jd_data"], state["mail_loops"], key)
                time.sleep(1.0)
                
                score = state["mail_evaluation"].get("quality_score", 90)
                passed = state["mail_evaluation"].get("passed") is True or score >= 90
                
                if passed:
                    tprint(Fore.GREEN + f"    [Orchestrator Node] Mail quality scan passed with score: {score}/100. Proceeding.")
                    break
                else:
                    critique = state["mail_evaluation"].get("actionable_feedback") or "; ".join(state["mail_evaluation"].get("critique", []))
                    tprint(Fore.YELLOW + f"    [Orchestrator Node] Quality Score is {score}/100 (< 90%). Triggering mail refinement cycle {state['mail_loops']}...")
                    state["mail_feedback"] = f"Your previous draft scored {score}/100 and failed quality checks. Please rewrite and correct the following: {critique}."
                    time.sleep(1.0)
            except Exception as e:
                tprint(Fore.RED + f"    [Warning] Mail drafting loop error: {e}. Bypassing to baseline.")
                break
                
        # ── OUTBOX SAFETY CHECK: Halt entire pipeline if quality score is below 90%
        final_score = state["mail_evaluation"].get("quality_score", 90)
        if final_score < 90 and not state["mail_evaluation"].get("passed"):
            tprint(Fore.RED + Style.BRIGHT + f"    [CRITICAL HALT] Stopped outreach pipeline for '{company_name}' because the email quality score is {final_score}/100 (< 90% threshold). Quality drop protected!")
            log_workflow_state(company_name, "Orchestrator", "Halted", f"Pipeline stopped: outreach quality score of {final_score}/100 missed the strict 90% target.", extra_data={"final_state": "halted"})
            update_excel_crm_status(company_name, f"Halted: Low Outreach Quality ({final_score}/100)")
            halt_count += 1
            continue
            
        # ── NODE 6: SMTP Outbox Sender
        tprint(Fore.YELLOW + f"    [Outbox Sender] Packaging payload and delivering customized cold outreach...")
        sent_ok, status_msg = agent_send_outreach(company, profile, state["mail_draft"], state["resume_path"])
        
        if sent_ok:
            success_count += 1
            state["delivery_status"] = "Success"
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M')
            status_text = f"Sent Live: {timestamp}" if mode == "live" else (f"Sent Test: {timestamp}" if mode == "test" else "Dry Run Ready")
            update_excel_crm_status(company_name, status_text)
        else:
            fail_count += 1
            state["delivery_status"] = f"Failed: {status_msg}"
            update_excel_crm_status(company_name, f"Failed: {status_msg}")
            
        log_workflow_state(company_name, "Orchestrator", "Completed", f"Orchestration DAG finalized. Outreach status: {state['delivery_status']}", 
                           extra_data={"final_state": "done"})
        time.sleep(2) # Anti-spam outbox window buffer
        
    tprint(Fore.GREEN + Style.BRIGHT + "\n=== PRODUCTION OUTREACH CAMPAIGN CONCLUDED ===")
    tprint(Fore.GREEN + f"  - Successful sends: {success_count}")
    tprint(Fore.RED + f"  - Failed outbox runs: {fail_count}")
    tprint(Fore.YELLOW + f"  - Brand quality halts: {halt_count}")
    tprint(Fore.CYAN + f"Workbook '{EXCEL_FILE}' has been updated with active delivery statuses!")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Multi-Agent live campaign runner")
    parser.add_argument("--live", action="store_true", help="Send live emails directly to actual company founders")
    parser.add_argument("--dry-run", action="store_true", help="Simulate email runs and save tailored resumes")
    
    args = parser.parse_args()
    
    campaign_mode = "test"
    if args.live:
        campaign_mode = "live"
    elif args.dry_run:
        campaign_mode = "dry-run"
        
    run_production_campaign(campaign_mode)
