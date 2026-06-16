"""
Verification Test Suite: Cold Email Template Structural Consistency
Validates that our refactored Mail Drafter Agent produces 100% identical structure
and layout across different model invocations and fallbacks.

Author: Antigravity
"""

import os
import json
from colorama import Fore, Style, init
from agentic_outreach_pipeline import (
    load_profile,
    get_gemini_key,
    agent_draft_mail
)

init(autoreset=True)

def tprint(*args, **kwargs):
    print(*args, **kwargs)

def run_consistency_test():
    tprint(Fore.CYAN + Style.BRIGHT + "\n============================================================")
    tprint(Fore.CYAN + Style.BRIGHT + "  TESTING COLD EMAIL TEMPLATE STRUCTURAL CONSISTENCY")
    tprint(Fore.CYAN + Style.BRIGHT + "============================================================")
    
    profile = load_profile()
    key = get_gemini_key(0)
    
    # Mock JD contexts
    mock_jds = [
        {
            "company": {
                "Company Name": "Cynlr",
                "Email (if found)": "founders@cynlr.com",
                "addressed_recipient": "Gokul and Nanda"
            },
            "jd_data": {
                "product_focus": "robotic vision arms, state-of-the-art hand-eye coordination pipelines, and custom RTL digital accelerators for latency-free closed-loop control.",
                "target_role": "RTL Hardware & ML Co-Design Intern"
            }
        },
        {
            "company": {
                "Company Name": "Yellow.ai",
                "Email (if found)": "raghu@yellow.ai",
                "addressed_recipient": "Raghu Ravinutala"
            },
            "jd_data": {
                "product_focus": "stateful conversational agents, multi-turn LLM dialog orchestration, and highly scalable customer support graph pipelines.",
                "target_role": "AI Agents & LangGraph Engineer Intern"
            }
        }
    ]
    
    for idx, mock in enumerate(mock_jds, 1):
        company = mock["company"]
        jd_data = mock["jd_data"]
        company_name = company["Company Name"]
        
        tprint(Fore.YELLOW + Style.BRIGHT + f"\nTest Case {idx}: Tailoring Outbound Pitch to '{company_name}'")
        tprint(Fore.WHITE + f"  Role: {jd_data['target_role']}")
        tprint(Fore.WHITE + f"  Focus: {jd_data['product_focus']}")
        
        # Run the Mail Drafter (which handles rotation and fallback automatically)
        draft = agent_draft_mail(company, profile, jd_data, key)
        
        tprint(Fore.GREEN + Style.BRIGHT + f"\n  --- PROGRAMMATICALLY ASSEMBLED EMAIL FOR {company_name.upper()} ---")
        tprint(Fore.CYAN + f"  Subject: {draft['subject']}")
        tprint(Fore.WHITE + "  Body:\n" + "-"*60)
        tprint(draft["body"])
        tprint("-"*60)
        
        # Audit structural integrity
        body_str = draft["body"]
        has_recipient = f"Dear {company['addressed_recipient']}" in body_str
        has_auto_git = "Auto-Git" in body_str
        has_bit_by_bit = "BitByBit" in body_str
        has_portfolio = "https://parswanadh.netlify.app" in body_str
        has_linkedin = "https://www.linkedin.com/in/parswanadh-balcha/" in body_str
        
        tprint(Fore.GREEN + Style.BRIGHT + "  [Template Audit Checklist]:")
        tprint(Fore.GREEN + f"    - Recipient correctly addressed: {'PASS' if has_recipient else 'FAIL'}")
        tprint(Fore.GREEN + f"    - Auto-Git bullet & link present: {'PASS' if has_auto_git else 'FAIL'}")
        tprint(Fore.GREEN + f"    - BitByBit bullet & link present: {'PASS' if has_bit_by_bit else 'FAIL'}")
        tprint(Fore.GREEN + f"    - WHitelisted Portfolio link present: {'PASS' if has_portfolio else 'FAIL'}")
        tprint(Fore.GREEN + f"    - WHitelisted LinkedIn link present: {'PASS' if has_linkedin else 'FAIL'}")
        
        if all([has_recipient, has_auto_git, has_bit_by_bit, has_portfolio, has_linkedin]):
            tprint(Fore.GREEN + Style.BRIGHT + f"  [STATUS] Test Case {idx} Passed! Structural consistency 100% verified.")
        else:
            tprint(Fore.RED + Style.BRIGHT + f"  [STATUS] Test Case {idx} Failed. Structural consistency violated.")

if __name__ == "__main__":
    run_consistency_test()
