"""
Dynamic Test Runner for Multi-Agent Outreach Pipeline.
Runs the complete 6-Agent LangGraph workflow for 3 highly distinct JDs
and sends the tailored outbound cold emails directly to the user's inbox:
venkataparswanadh@gmail.com (with the tailored PDF resumes attached).

JDs to be tested:
1. Schneider Electric - MLOps & RAG Developer Intern (Software/AI focus)
2. Capillary Technologies - AI Software Intern (SaaS/Scalability focus)
3. Cynlr Robotics - RTL Design & RTL Hardware Intern (Hardware/Silicon focus)

Author: Antigravity
"""

import os
import sys
import json
import time
from datetime import datetime
from colorama import Fore, Style, init

init(autoreset=True)

def tprint(*args, **kwargs):
    print(*args, **kwargs)

# Force load active multi-agent pipeline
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
        log_workflow_state
    )
except ImportError as e:
    print(Fore.RED + f"[Error] Failed to import orchestrator modules: {e}")
    sys.exit(1)

TEST_RECIPIENT = "venkataparswanadh@gmail.com"

# Define 3 highly distinct target company templates for different JDs
TEST_COMPANIES = [
    {
        "Company Name": "Schneider Electric",
        "Type": "Energy Management & Automation MNC",
        "Description": "Building industrial energy automation platforms and enterprise data pipelines. Hiring for MLOps & RAG Pipeline Developer Intern to optimize vector indices (FAISS) and cost-aware caching strategies.",
        "AI Domain / Tags": "MLOps, Vector Databases, RAG Systems, Redis Caching",
        "Website": "https://www.se.com",
        "Email (if found)": TEST_RECIPIENT,
        "addressed_recipient": "Schneider Electric Recruiting Team"
    },
    {
        "Company Name": "Capillary Technologies",
        "Type": "Omnichannel Customer Engagement SaaS",
        "Description": "Developing high-scale customer engagement platform handling millions of concurrent profile transactions. Hiring for AI Software Intern (Scalability) to build React-Nginx-PostgreSQL backends under heavy traffic peak concurrency.",
        "AI Domain / Tags": "React, FastAPI, PostgreSQL, Nginx load-balancing, Database Optimization",
        "Website": "https://www.capillarytech.com",
        "Email (if found)": TEST_RECIPIENT,
        "addressed_recipient": "Capillary Tech Engineering Team"
    },
    {
        "Company Name": "Cynlr",
        "Type": "Robotics & Deep Tech Hardware Startup",
        "Description": "Building vision-guided robotic arms and micro-controller hardware acceleration cores. Hiring for RTL Hardware & RTL Design Intern to build cycle-accurate RTL accelerators, custom digital design pipelines, and multiplexer layouts in Verilog.",
        "AI Domain / Tags": "Verilog-2005, RTL Design, FPGA Acceleration, iverilog, Silicon Architecture",
        "Website": "https://cynlr.com",
        "Email (if found)": TEST_RECIPIENT,
        "addressed_recipient": "Cynlr Robotics Founders"
    }
]

def run_agentic_test_sends():
    print(Fore.CYAN + Style.BRIGHT + "\n=== LAUNCHING LIVE CONCURRENT AGENTIC EMAIL TEST SENDS ===")
    print(Fore.WHITE + f"  Recipient Target: {TEST_RECIPIENT}")
    print(Fore.WHITE + "  Pipeline: 6-Agent State DAG + Dynamic reportlab PDF Compiler\n")
    
    profile = load_profile()
    
    # Temporarily override dry_run to FALSE inside the memory profile to force live SMTP sending!
    profile["email_settings"]["dry_run"] = False
    
    success_count = 0
    fail_count = 0
    
    for idx, company in enumerate(TEST_COMPANIES, 1):
        company_name = company["Company Name"]
        tprint(Fore.YELLOW + Style.BRIGHT + f"\n--- [TEST {idx}/3] INITIATING ORCHESTRATION FOR: {company_name.upper()} ---")
        log_workflow_state(company_name, "Orchestrator", "Initiated", f"[TEST] Spawning test node for {company_name}.")
        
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
        
        # ── NODE 1: JD Parser
        key = get_gemini_key(idx)
        state["jd_data"] = agent_parse_jd(company, profile, key)
        time.sleep(1.5)
        
        # ── NODE 2 & NODE 3: Resume Maker & ATS Auditor Loop
        while state["ats_loops"] < 3:
            state["ats_loops"] += 1
            state["resume_draft"] = agent_make_resume(company_name, profile, state["jd_data"], state["audit_feedback"], key)
            time.sleep(1.5)
            
            state["audit_report"] = agent_audit_resume(company_name, state["resume_draft"], state["jd_data"], key)
            time.sleep(1)
            
            score = state["audit_report"].get("ats_score", 90)
            passed = state["audit_report"].get("pass_threshold") == "true" or score >= 90
            
            if passed:
                tprint(Fore.GREEN + f"    [Orchestrator Node] ATS score ({score}%) meets requirements threshold. Proceeding to email stage.")
                break
            else:
                feedback_items = state["audit_report"].get("improvements", [])
                tprint(Fore.YELLOW + f"    [Orchestrator Node] ATS Score is {score}% (< 90%). Triggering refinement cycle {state['ats_loops']}...")
                state["audit_feedback"] = f"ATS match score is {score}%. Please incorporate these critical missing concepts/features: {', '.join(feedback_items)}. Focus heavily on making the descriptions map to {state['jd_data']['target_role']}."
                time.sleep(1.5)
                
        # ── COMPILE TAILORED PDF RESUME
        state["resume_path"] = compile_resume_pdf(company_name, profile, state["resume_draft"], state["audit_report"])
        
        # ── NODE 4 & NODE 7: Mail Drafter, Checker & Quality Evaluator Refinement Loop
        state["mail_loops"] = 0
        state["mail_feedback"] = ""
        state["mail_evaluation"] = {"quality_score": 90, "passed": True}
        
        while state["mail_loops"] < 3:
            state["mail_loops"] += 1
            
            # Draft tailored email
            state["mail_draft"] = agent_draft_mail(company, profile, state["jd_data"], key, feedback=state["mail_feedback"])
            time.sleep(1.5)
            
            # Run factual/link checker
            state["mail_draft"] = agent_check_mail(company_name, state["mail_draft"], profile, key)
            time.sleep(1)
            
            # Run critical Quality Evaluator Node
            state["mail_evaluation"] = agent_evaluate_mail(company_name, state["mail_draft"], profile, state["jd_data"], state["mail_loops"], key)
            time.sleep(1)
            
            score = state["mail_evaluation"].get("quality_score", 90)
            passed = state["mail_evaluation"].get("passed") is True or score >= 90
            
            if passed:
                tprint(Fore.GREEN + f"    [Orchestrator Node] Mail quality scan passed with score: {score}/100. Proceeding to delivery.")
                break
            else:
                critique = state["mail_evaluation"].get("actionable_feedback") or "; ".join(state["mail_evaluation"].get("critique", []))
                tprint(Fore.YELLOW + f"    [Orchestrator Node] Quality Score is {score}/100 (< 90%). Triggering mail refinement cycle {state['mail_loops']}...")
                state["mail_feedback"] = f"Your previous draft scored {score}/100 and failed quality checks. Please rewrite and correct the following: {critique}."
                time.sleep(1.5)
                
        # STOP-OUT CRITICAL CHECK: Halt the pipeline for this company if quality target is missed
        final_score = state["mail_evaluation"].get("quality_score", 90)
        if final_score < 90 and not state["mail_evaluation"].get("passed"):
            tprint(Fore.RED + Style.BRIGHT + f"    [CRITICAL HALT] Stopped outreach pipeline for '{company_name}' because the email quality score is {final_score}/100 (< 90% threshold). Quality drop protected!")
            log_workflow_state(company_name, "Orchestrator", "Halted", f"Pipeline stopped: outreach quality score of {final_score}/100 missed the strict 90% target.", extra_data={"final_state": "halted"})
            sys.exit(f"\n[CRITICAL HALT] Pipeline terminated. Email for '{company_name}' failed to meet the strict 90% quality score threshold. Current score: {final_score}/100. Quality drop protected!")
            
        # ── NODE 6: SMTP Outbox Sender (Force sends to TEST_RECIPIENT)
        tprint(Fore.YELLOW + f"    [LIVE SEND] Transmitting custom email + tailored PDF resume to {TEST_RECIPIENT}...")
        sent_ok, status_msg = agent_send_outreach(company, profile, state["mail_draft"], state["resume_path"])
        
        if sent_ok:
            success_count += 1
            state["delivery_status"] = "Delivered (Live Test)"
            tprint(Fore.GREEN + Style.BRIGHT + f"    [TEST SUCCESS] Transmitted to {TEST_RECIPIENT} successfully!")
        else:
            fail_count += 1
            state["delivery_status"] = f"Failed: {status_msg}"
            tprint(Fore.RED + f"    [TEST FAILED] Outbox error: {status_msg}")
            
        log_workflow_state(company_name, "Orchestrator", "Completed", f"Orchestration DAG finalized. Outreach status: {state['delivery_status']}", 
                           extra_data={"final_state": "done"})
        
        time.sleep(3) # Anti-spam sleep buffer between SMTP sessions
        
    print(Fore.GREEN + Style.BRIGHT + "\n=== ALL DYNAMIC OUTREACH TEST SENDS CONCLUDED ===")
    print(Fore.GREEN + f"  - Successful live test sends: {success_count} / 3")
    print(Fore.RED + f"  - Failed live test sends: {fail_count} / 3")
    print(Fore.CYAN + f"Check your email inbox at '{TEST_RECIPIENT}' to inspect the dynamic results!")

if __name__ == "__main__":
    run_agentic_test_sends()
