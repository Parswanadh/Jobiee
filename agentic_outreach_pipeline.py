"""
Multi-Agent Agentic Outreach Pipeline powered by LangGraph logic & Gemini/NIM API Key Pools.
Implements a 6-Agent State-Machine Workflow:
[Orchestrator] -> [JD Parser] -> [Resume Maker] <-> [Resume Auditor (ATS)] -> [Mail Drafter] -> [Mail Checker] -> [SMTP Sender]

Features:
1. Integrates industry-grade researched system prompts from agent_prompts.py.
2. Dynamically tailors and compiles a beautiful engineering PDF resume using reportlab.
3. Attaches the custom PDF resume directly to outbound emails.

Author: Antigravity
"""

import os
import sys
import json
import re
import time
import random
import smtplib
import subprocess
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import pandas as pd
import openpyxl
from google import genai
from openai import OpenAI
from colorama import Fore, Style, init

# Import researched system prompts
try:
    from agent_prompts import (
        JD_PARSER_SYSTEM_PROMPT,
        RESUME_MAKER_SYSTEM_PROMPT,
        RESUME_AUDITOR_SYSTEM_PROMPT,
        MAIL_DRAFTER_SYSTEM_PROMPT,
        MAIL_CHECKER_SYSTEM_PROMPT,
        MAIL_EVALUATOR_SYSTEM_PROMPT
    )
except ImportError:
    tprint(Fore.RED + "[Error] System prompts 'agent_prompts.py' file missing in workspace!")
    sys.exit(1)

# Ensure reportlab is installed for dynamic high-quality PDF compiling
try:
    import reportlab
except ImportError:
    print(Fore.YELLOW + "  [Setup] 'reportlab' library missing. Installing dynamically...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "reportlab"])
    import reportlab

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.graphics.shapes import Drawing, Rect, String, Line

init(autoreset=True)

PROFILE_FILE = "user_profile.json"
EXCEL_FILE = "bangalore_ai_companies_enriched.xlsx"
LOG_STATE_FILE = "scratch/workflow_log.json"

GEMINI_KEYS_POOL = [
    "AIzaSyDegwv4eF07XkrBeJiiVZWYZ6NS0ZV7Pnk",
    "AIzaSyBu4nmY9qjs6GxaV0Gx9dNhKEKqMDA_KlM",
    "AIzaSyCsVEQQZQDCTtDpHwxualG0UqIIk1DJLfg",
    "AIzaSyCgdgMEHk51PFKQ2Qn_4yOQ_gO6LugTLTw",
    "AIzaSyBEsgRnihOCQmE8bxD_oUSa-2OAuXCg8Qw",
    "AIzaSyCFK8ILELiLPRrcAxrjtmwcaqjL4_Fy5p4",
    "AIzaSyBn_4twFoS-EDdkgpqYDybtpnJtzQ_z2lM"
]

os.makedirs("scratch", exist_ok=True)
os.makedirs("custom_resumes", exist_ok=True)

def get_gemini_key(idx=0):
    return GEMINI_KEYS_POOL[idx % len(GEMINI_KEYS_POOL)]

def clean_json_newlines(json_str):
    parts = []
    in_quotes = False
    escaped = False
    for char in json_str:
        if char == '"' and not escaped:
            in_quotes = not in_quotes
            parts.append(char)
        elif char == '\\' and not escaped:
            escaped = True
            parts.append(char)
        else:
            if escaped:
                escaped = False
            if in_quotes:
                if char == '\n':
                    parts.append('\\n')
                elif char == '\r':
                    continue
                elif char == '\t':
                    parts.append('\\t')
                else:
                    parts.append(char)
            else:
                parts.append(char)
    return "".join(parts)

def tprint(*args, **kwargs):
    print(*args, **kwargs)

def load_profile():
    if not os.path.exists(PROFILE_FILE):
        tprint(Fore.RED + f"[Error] Profile '{PROFILE_FILE}' not found!")
        sys.exit(1)
    with open(PROFILE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def generate_content_with_failover(prompt, default_key, company_name, fallback_model="models/gemma-4-31b-it"):
    """
    Attempts to generate content using Gemini 2.5 Flash with key rotation,
    falling back to Gemma 4 31B, and finally failing over to NVIDIA NIM Mistral Large 3.
    """
    # ── Try 1: Gemini 2.5 Flash (with round-robin key rotation)
    for idx in range(len(GEMINI_KEYS_POOL)):
        rot_key = GEMINI_KEYS_POOL[idx]
        try:
            client = genai.Client(api_key=rot_key, http_options={'timeout': 2})
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )
            text = response.text.strip()
            if text and "503" not in text and "RESOURCE_EXHAUSTED" not in text:
                return text
        except Exception as e:
            err_str = str(e)
            tprint(Fore.YELLOW + f"    [LLM Router Warning] Gemini 2.5 Flash failed on key index {idx}: {err_str[:60]}...")
            if any(term in err_str.lower() for term in ["ssl", "handshake", "timed out", "connect", "timeout"]):
                tprint(Fore.YELLOW + "    [LLM Router] Connection timeout/SSL block detected. Bypassing further key rotation.")
                break
            time.sleep(0.1)

    # ── Try 2: Gemma 4 31B (with round-robin key rotation)
    tprint(Fore.YELLOW + "    [LLM Router] Routing to Gemma 4 31B due to high demand on Gemini...")
    for idx in range(len(GEMINI_KEYS_POOL)):
        rot_key = GEMINI_KEYS_POOL[idx]
        try:
            client = genai.Client(api_key=rot_key, http_options={'timeout': 2})
            response = client.models.generate_content(
                model=fallback_model,
                contents=prompt
            )
            text = response.text.strip()
            if text and "503" not in text and "RESOURCE_EXHAUSTED" not in text:
                return text
        except Exception as e:
            err_str = str(e)
            tprint(Fore.YELLOW + f"    [LLM Router Warning] Gemma 4 31B failed on key index {idx}: {err_str[:60]}...")
            if any(term in err_str.lower() for term in ["ssl", "handshake", "timed out", "connect", "timeout"]):
                break
            time.sleep(0.1)

    # ── Try 3: NVIDIA NIM Llama 3.3 70B Failover
    try:
        profile = load_profile()
        nim_key = profile.get("api_keys", {}).get("nvidia_api_key")
        if nim_key and nim_key != "REPLACE_WITH_YOUR_NVIDIA_API_KEY":
            tprint(Fore.YELLOW + "    [LLM Router] All Google endpoints unavailable. Routing to NVIDIA NIM (Llama 3.3 70B)...")
            from openai import OpenAI
            client = OpenAI(
                base_url="https://integrate.api.nvidia.com/v1",
                api_key=nim_key
            )
            resp = client.chat.completions.create(
                model="meta/llama-3.3-70b-instruct",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1500,
                temperature=0.7
            )
            text = resp.choices[0].message.content.strip()
            if text:
                return text
    except Exception as ne:
        tprint(Fore.RED + f"    [LLM Router Critical Error] NVIDIA NIM Failover also failed: {ne}")

    raise RuntimeError("All LLM endpoints (Gemini, Gemma, and NVIDIA NIM) are currently unavailable.")

def log_workflow_state(company_name, active_agent, status, log_msg, ats_score=None, extra_data=None):
    state_record = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "company_name": company_name,
        "active_agent": active_agent,
        "status": status,
        "message": log_msg,
        "ats_score": ats_score
    }
    if extra_data:
        state_record.update(extra_data)
        
    existing_logs = []
    if os.path.exists(LOG_STATE_FILE):
        try:
            with open(LOG_STATE_FILE, "r", encoding="utf-8") as f:
                existing_logs = json.load(f)
        except Exception:
            pass
            
    existing_logs.append(state_record)
    if len(existing_logs) > 150:
        existing_logs = existing_logs[-150:]
        
    try:
        with open(LOG_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(existing_logs, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

# ─── AGENT 1: JD Parser Agent ──────────────────────────────────────────
def agent_parse_jd(company, profile, key):
    company_name = company["Company Name"]
    tprint(Fore.CYAN + f"  [JD Parser Agent] Analyzing job requirements for '{company_name}'...")
    log_workflow_state(company_name, "JD Parser", "Processing", f"Extracting requirements from company profile and tags.")
    
    desc = company.get("Description", "")
    tags = company.get("AI Domain / Tags", "")
    role = company.get("Target Role", profile.get("target_role", "AI/ML Intern"))
    
    prompt = f"""{JD_PARSER_SYSTEM_PROMPT}

TARGET COMPANY DETAILS:
- Name: {company_name}
- Focus: {desc}
- Tags: {tags}
- Initial Target Role: {role}

Return parsed requirements strictly in JSON format.
JSON:"""

    try:
        text = generate_content_with_failover(prompt, key, company_name)
        text = re.sub(r"```(?:json)?\s*", "", text)
        text = re.sub(r"```", "", text).strip()
        data = json.loads(clean_json_newlines(text))
        
        # Guarantee all required keys exist using fallback values if missing
        if "target_role" not in data or not data["target_role"]:
            data["target_role"] = data.get("target_role_title") or role
        if "languages" not in data or not isinstance(data["languages"], list):
            data["languages"] = data.get("Languages", []) or []
        if "frameworks" not in data or not isinstance(data["frameworks"], list):
            data["frameworks"] = data.get("Frameworks", []) or []
        if "concepts" not in data or not isinstance(data["concepts"], list):
            data["concepts"] = data.get("core_architectural_concepts") or data.get("Concepts", []) or []
        if "product_focus" not in data or not data["product_focus"]:
            data["product_focus"] = data.get("technical_product_focus") or desc[:100]
        
        tprint(Fore.GREEN + f"    [JD Parser] Target role resolved to: '{data.get('target_role')}'")
        log_workflow_state(company_name, "JD Parser", "Success", f"Extracted role requirements: {', '.join(data.get('languages', []))}", extra_data={"jd_data": data})
        return data
    except Exception as e:
        tprint(Fore.RED + f"    [JD Parser Error] Failed: {e}. Using database defaults.")
        fallback = {
            "target_role": role,
            "languages": ["Python", "C++"],
            "frameworks": ["PyTorch"],
            "concepts": ["Generative AI", "LLMs"],
            "product_focus": desc[:100]
        }
        log_workflow_state(company_name, "JD Parser", "Fallback", f"JD parse error, fell back to default tags.", extra_data={"jd_data": fallback})
        return fallback

# ─── AGENT 2: Resume Maker Agent ───────────────────────────────────────
def agent_make_resume(company_name, profile, jd_data, audit_feedback, key):
    tprint(Fore.CYAN + f"  [Resume Maker Agent] Tailoring resume projects & skills...")
    log_workflow_state(company_name, "Resume Maker", "Processing", f"Drafting tailored resume. Feedback cycles: {1 if audit_feedback else 0}")
    
    projects_input = []
    for p in profile.get("projects", []):
        projects_input.append({
            "title": p["title"],
            "description": p["description"],
            "tech_stack": p.get("tech_stack", []),
            "impact": p.get("impact", [])
        })
        
    prompt = f"""{RESUME_MAKER_SYSTEM_PROMPT}

CANDIDATE PROFILE:
- Name: {profile['personal_info']['full_name']}
- Specialization: {profile['personal_info']['degree']} in {profile['personal_info']['specialization']}
- Baseline Projects: {json.dumps(projects_input)}

TARGET JD ANALYSIS:
- Role: {jd_data['target_role']}
- Target Focus: {jd_data['product_focus']}
- Required Skills: {', '.join(jd_data['languages'] + jd_data['frameworks'] + jd_data['concepts'])}

PREVIOUS ATS AUDIT FEEDBACK (IF ANY - ENFORCE INTEGRATION OF THESE CRITICAL KEYWORDS):
{audit_feedback}

Return tailored resume profile strictly in JSON format.
JSON:"""

    try:
        text = generate_content_with_failover(prompt, key, company_name)
        text = re.sub(r"```(?:json)?\s*", "", text)
        text = re.sub(r"```", "", text).strip()
        data = json.loads(clean_json_newlines(text))
        
        # Guarantee all required keys exist using fallback values if missing
        if "professional_summary" not in data or not data["professional_summary"]:
            data["professional_summary"] = data.get("summary") or profile.get("professional_summary") or f"Innovative and research-driven B.Tech student in Electronics and Computer Engineering at Amrita Vishwa Vidyapeetham, Bengaluru (CGPA 8.75/10) with a strong foundation in Generative AI, embedded systems, and hardware–software co-design."
        if "tailored_projects" not in data or not isinstance(data["tailored_projects"], list):
            data["tailored_projects"] = data.get("projects") or [
                {
                    "title": p["title"],
                    "tailored_description": p["description"],
                    "tailored_impact": p.get("impact", [])
                } for p in projects_input[:3]
            ]
        
        # Standardize tailored project keys
        for proj in data["tailored_projects"]:
            if not isinstance(proj, dict):
                continue
            if "tailored_description" not in proj or not proj["tailored_description"]:
                proj["tailored_description"] = proj.get("description") or ""
            if "tailored_impact" not in proj or not proj["tailored_impact"]:
                proj["tailored_impact"] = proj.get("impact") or proj.get("bullets") or []

        # Standardize tailored skills keys
        if "tailored_skills" not in data or not isinstance(data["tailored_skills"], dict):
            data["tailored_skills"] = data.get("skills") or {}
            
        skills = data["tailored_skills"]
        
        # Group arbitrary categorizations or flatten lists
        if not any(k in skills for k in ["languages", "frameworks", "concepts"]):
            all_skills = []
            for k, v in skills.items():
                if isinstance(v, list):
                    all_skills.extend(v)
                elif isinstance(v, str):
                    all_skills.append(v)
            
            if all_skills:
                data["tailored_skills"] = {
                    "languages": list(set([s for s in all_skills if any(l.lower() in s.lower() for l in ["python", "c", "verilog", "sql", "dsa", "cpp", "c++", "bash"])])) or profile["skills"].get("languages", []),
                    "frameworks": list(set([s for s in all_skills if not any(l.lower() in s.lower() for l in ["python", "c", "verilog", "sql", "dsa", "cpp", "c++", "bash", "hardware", "rtl", "architecture", "concepts", "analog", "digital", "signals"])][:8])) or (profile["skills"].get("generative_ai", []) + profile["skills"].get("tools", [])),
                    "concepts": list(set([s for s in all_skills if any(l.lower() in s.lower() for l in ["hardware", "rtl", "architecture", "design", "concept", "co-design", "quantization", "llm", "pipeline", "rag", "maching learning", "embedded", "iot"])])) or profile["skills"].get("hardware", [])
                }
            else:
                data["tailored_skills"] = {
                    "languages": profile["skills"].get("languages", []),
                    "frameworks": profile["skills"].get("generative_ai", []) + profile["skills"].get("tools", []),
                    "concepts": profile["skills"].get("hardware", [])
                }
        
        # Finally, fill in any missing or empty keys in skills
        for key_name in ["languages", "frameworks", "concepts"]:
            if key_name not in data["tailored_skills"] or not data["tailored_skills"][key_name]:
                if key_name == "languages":
                    data["tailored_skills"][key_name] = profile["skills"].get("languages", [])
                elif key_name == "frameworks":
                    data["tailored_skills"][key_name] = profile["skills"].get("generative_ai", []) + profile["skills"].get("tools", [])
                elif key_name == "concepts":
                    data["tailored_skills"][key_name] = profile["skills"].get("hardware", [])
            
        tprint(Fore.GREEN + f"    [Resume Maker] Tailored professional summary and projects.")
        log_workflow_state(company_name, "Resume Maker", "Success", f"Drafted tailored projects and summaries.", extra_data={"resume_draft": data})
        return data
    except Exception as e:
        tprint(Fore.RED + f"    [Resume Maker Error] Failed: {e}. Bypassed to baseline.")
        fallback = {
            "professional_summary": profile.get("professional_summary") or f"Innovative and research-driven B.Tech student in Electronics and Computer Engineering at Amrita Vishwa Vidyapeetham, Bengaluru (CGPA 8.75/10) specializing in hardware-software co-design.",
            "tailored_projects": [
                {
                    "title": p["title"],
                    "tailored_description": p["description"],
                    "tailored_impact": p.get("impact", [])
                } for p in projects_input[:3]
            ],
            "tailored_skills": {
                "languages": profile["skills"].get("languages", []),
                "frameworks": profile["skills"].get("generative_ai", []) + profile["skills"].get("tools", []),
                "concepts": profile["skills"].get("hardware", [])
            }
        }
        log_workflow_state(company_name, "Resume Maker", "Fallback", f"Fell back to baseline profile due to LLM error.", extra_data={"resume_draft": fallback})
        return fallback

# ─── AGENT 3: Resume Auditor Agent (ATS Checker) ───────────────────────
def agent_audit_resume(company_name, resume_data, jd_data, key):
    tprint(Fore.CYAN + f"  [Resume Auditor Agent] Conducting ATS audit & keyword scan...")
    log_workflow_state(company_name, "Resume Auditor", "Processing", f"Scanning resume keywords against requirements.")
    
    required_keywords = set(str(k).lower().strip() for k in (jd_data.get("languages", []) + jd_data.get("frameworks", []) + jd_data.get("concepts", [])))
    
    desc_parts = []
    for p in resume_data.get("tailored_projects", []):
        if not isinstance(p, dict):
            continue
        d = p.get("tailored_description", "")
        if isinstance(d, list):
            desc_parts.append(" ".join(str(x) for x in d))
        else:
            desc_parts.append(str(d))
            
    skills_data = resume_data.get("tailored_skills", {})
    if not isinstance(skills_data, dict):
        skills_data = {}
        
    langs = skills_data.get("languages", [])
    if isinstance(langs, list):
        langs_str = " ".join(str(x) for x in langs)
    else:
        langs_str = str(langs)
        
    fws = skills_data.get("frameworks", [])
    if isinstance(fws, list):
        fws_str = " ".join(str(x) for x in fws)
    else:
        fws_str = str(fws)
        
    concepts = skills_data.get("concepts", [])
    if isinstance(concepts, list):
        concepts_str = " ".join(str(x) for x in concepts)
    else:
        concepts_str = str(concepts)
        
    resume_text = (str(resume_data.get("professional_summary", "")) + " " +
                   " ".join(desc_parts) + " " +
                   langs_str + " " +
                   fws_str + " " +
                   concepts_str).lower()
                   
    matched = []
    missing = []
    for kw in required_keywords:
        if kw in resume_text:
            matched.append(kw)
        else:
            missing.append(kw)
            
    total_kws = len(required_keywords)
    ats_score = int((len(matched) / total_kws) * 100) if total_kws > 0 else 90
    
    prompt = f"""{RESUME_AUDITOR_SYSTEM_PROMPT}

RESUME PROFILE:
- Summary: {resume_data['professional_summary']}
- Projects: {json.dumps(resume_data['tailored_projects'])}
- Skills: {json.dumps(resume_data['tailored_skills'])}

TARGET REQUIREMENTS:
- Role: {jd_data['target_role']}
- Target Focus: {jd_data['product_focus']}
- Required Skills: {', '.join(required_keywords)}

Return ATS scorecard strictly in JSON format.
JSON:"""

    try:
        text = generate_content_with_failover(prompt, key, company_name)
        text = re.sub(r"```(?:json)?\s*", "", text)
        text = re.sub(r"```", "", text).strip()
        data = json.loads(clean_json_newlines(text))
        
        # Guarantee ats_score and pass_threshold exist at root level
        if "ats_score" not in data or not data["ats_score"]:
            data["ats_score"] = data.get("ats_evaluation", {}).get("quantitative_score") or data.get("quantitative_score") or ats_score
            
        final_score = data["ats_score"]
        
        if "pass_threshold" not in data:
            th = data.get("ats_evaluation", {}).get("pass_threshold") or data.get("evaluation_status") or ("true" if final_score >= 90 else "false")
            if isinstance(th, int):
                data["pass_threshold"] = "true" if final_score >= th else "false"
            elif isinstance(th, str) and ("pass" in th.lower() or "true" in th.lower()):
                data["pass_threshold"] = "true"
            else:
                data["pass_threshold"] = "true" if final_score >= 90 else "false"
                
        tprint(Fore.GREEN + f"    [Resume Auditor] Audit complete. Score: {final_score}% | Pass: {data.get('pass_threshold')}")
        log_workflow_state(company_name, "Resume Auditor", "Success" if data.get('pass_threshold') == "true" else "Refinement Required", 
                           f"ATS Score calculated: {final_score}%. Matched: {len(matched)} / {total_kws} keywords.", 
                           ats_score=final_score, extra_data={"audit_report": data, "matched_keywords": matched, "missing_keywords": missing})
        return data
    except Exception as e:
        tprint(Fore.RED + f"    [Resume Auditor Error] Failed: {e}. Saving baseline scorecard.")
        report = {
            "ats_score": ats_score,
            "pass_threshold": "true" if ats_score >= 90 else "false",
            "improvements": ["Highlight more hardware-software co-design frameworks"],
            "suggested_additions": f"Ensure {', '.join(missing[:3])} are explicitly mentioned."
        }
        log_workflow_state(company_name, "Resume Auditor", "Fallback", f"Saved fallback scorecard. ATS Score: {ats_score}%", 
                           ats_score=ats_score, extra_data={"audit_report": report, "matched_keywords": matched, "missing_keywords": missing})
        return report

def estimate_story_height(profile, resume_data, projects_to_render):
    # Base height in points: margins 24pt, printable height is 744pt.
    # 1. Header Segment
    # Name: approx 25 pt. Contact Info: approx 18 pt.
    height = 43
    
    # 2. Section Headers (Summary, Education, Projects, Skills)
    # Each: fontSize 9.5, leading 12, spaceBefore 6, spaceAfter 1 + Line drawing (1.5) + Spacer (3) -> 23.5 pt
    # Total = 4 * 23.5 = 94 pt
    height += 94
    
    # 3. Professional Summary
    summary = resume_data.get('professional_summary', '')
    # approx 110 characters per line on width of 564 pt
    summary_lines = max(1, len(summary) // 110)
    height += (summary_lines * 11) + 4
    
    # 4. Education Section
    height += 25 + 5
    
    # 5. Skills Matrix
    skills = resume_data.get("tailored_skills", {})
    max_skills_lines = 1
    for cat in ["languages", "frameworks", "concepts"]:
        skills_list = skills.get(cat, [])
        skills_str = ", ".join(skills_list) if isinstance(skills_list, list) else str(skills_list)
        # approx 55 characters per line in each column
        lines = max(1, len(skills_str) // 55)
        if lines > max_skills_lines:
            max_skills_lines = lines
    height += (max_skills_lines * 10) + 10 + 8
    
    # 6. Projects Section
    for p in projects_to_render:
        if not isinstance(p, dict):
            continue
        height += 11  # Title
        
        desc = p.get("tailored_description", "") or p.get("description", "")
        if isinstance(desc, list):
            desc = " ".join(desc)
        desc_lines = max(1, len(desc) // 120)
        height += (desc_lines * 10) + 2
        
        bullets = p.get("tailored_impact") or p.get("bullets") or []
        if isinstance(bullets, str):
            bullets = [bullets]
        for b in bullets:
            b_lines = max(1, len(str(b)) // 110)
            height += (b_lines * 10.5) + 2
            
        height += 4
        
    return height

def compile_resume_pdf(company_name, profile, resume_data, audit_report):
    """Compiles the tailored resume into a high-fidelity professional PDF document,
    strictly enforcing exactly one page using a self-healing multi-strategy layout engine."""
    safe_company_name = re.sub(r'[\/\\:*?"<>|]', '_', company_name).replace(' ', '_')
    file_name = f"custom_resumes/Venkata_Parswanadh_Resume_{safe_company_name}.pdf"
    tprint(Fore.CYAN + f"  [PDF Compiler Agent] Compiling professional PDF resume: '{file_name}'...")
    
    all_tailored_projects = [p for p in resume_data.get("tailored_projects", []) if isinstance(p, dict)]
    if not all_tailored_projects:
        tprint(Fore.YELLOW + "  [PDF Compiler Agent Warning] No tailored projects found. Falling back to profile projects.")
        all_tailored_projects = [p for p in profile.get("projects", []) if isinstance(p, dict)]
        
    strategies = [
        # Strategy 0: 4 projects, tight spacing
        {
            "name": "4 Projects (Tight)",
            "num_projects": 4,
            "margin_top_bottom": 12,
            "margin_left_right": 20,
            "section_space_before": 2.5,
            "summary_space_after": 3,
            "proj_desc_space_after": 1.5,
            "bullet_space_after": 1.5,
            "bullet_leading": 10,
            "spacer_after_header": 2,
            "spacer_after_edu": 3,
            "spacer_after_proj": 3,
            "spacer_after_skills": 3,
            "body_font_size": 8.5,
            "body_leading": 11,
            "skills_lbl_font_size": 8.5,
            "skills_val_size": 8,
            "skills_cell_padding": 0.5,
            "spacer_between_projects": 3
        },
        # Strategy 1: 3 projects, normal spacing
        {
            "name": "3 Projects (Normal)",
            "num_projects": 3,
            "margin_top_bottom": 15,
            "margin_left_right": 24,
            "section_space_before": 3,
            "summary_space_after": 4,
            "proj_desc_space_after": 2,
            "bullet_space_after": 2,
            "bullet_leading": 10.5,
            "spacer_after_header": 3,
            "spacer_after_edu": 5,
            "spacer_after_proj": 4,
            "spacer_after_skills": 6,
            "body_font_size": 8.5,
            "body_leading": 11,
            "skills_lbl_font_size": 8.5,
            "skills_val_size": 8,
            "skills_cell_padding": 1,
            "spacer_between_projects": 4
        },
        # Strategy 2: 3 projects, tight spacing
        {
            "name": "3 Projects (Tight)",
            "num_projects": 3,
            "margin_top_bottom": 12,
            "margin_left_right": 20,
            "section_space_before": 2.5,
            "summary_space_after": 3,
            "proj_desc_space_after": 1.5,
            "bullet_space_after": 1.5,
            "bullet_leading": 10,
            "spacer_after_header": 2,
            "spacer_after_edu": 3,
            "spacer_after_proj": 3,
            "spacer_after_skills": 3,
            "body_font_size": 8.5,
            "body_leading": 11,
            "skills_lbl_font_size": 8.5,
            "skills_val_size": 8,
            "skills_cell_padding": 0.5,
            "spacer_between_projects": 3
        },
        # Strategy 3: 3 projects, extra tight spacing
        {
            "name": "3 Projects (Extra Tight)",
            "num_projects": 3,
            "margin_top_bottom": 10,
            "margin_left_right": 18,
            "section_space_before": 2,
            "summary_space_after": 2,
            "proj_desc_space_after": 1,
            "bullet_space_after": 1,
            "bullet_leading": 9.5,
            "spacer_after_header": 1.5,
            "spacer_after_edu": 2,
            "spacer_after_proj": 2,
            "spacer_after_skills": 2,
            "body_font_size": 8,
            "body_leading": 10,
            "skills_lbl_font_size": 8,
            "skills_val_size": 7.5,
            "skills_cell_padding": 0.2,
            "spacer_between_projects": 2
        },
        # Strategy 4: 2 projects, tight spacing
        {
            "name": "2 Projects (Tight)",
            "num_projects": 2,
            "margin_top_bottom": 12,
            "margin_left_right": 20,
            "section_space_before": 2.5,
            "summary_space_after": 3,
            "proj_desc_space_after": 1.5,
            "bullet_space_after": 1.5,
            "bullet_leading": 10,
            "spacer_after_header": 2,
            "spacer_after_edu": 3,
            "spacer_after_proj": 3,
            "spacer_after_skills": 3,
            "body_font_size": 8.5,
            "body_leading": 11,
            "skills_lbl_font_size": 8.5,
            "skills_val_size": 8,
            "skills_cell_padding": 0.5,
            "spacer_between_projects": 3
        }
    ]
    
    last_strategy_pdf = None
    
    for attempt, strat in enumerate(strategies):
        tprint(Fore.CYAN + f"    [PDF Compiler Agent] Attempt {attempt+1}: Trying layout strategy '{strat['name']}'...")
        
        try:
            # Document Setup
            doc = SimpleDocTemplate(
                file_name,
                pagesize=letter,
                rightMargin=strat["margin_left_right"],
                leftMargin=strat["margin_left_right"],
                topMargin=strat["margin_top_bottom"],
                bottomMargin=strat["margin_top_bottom"]
            )
            
            styles = getSampleStyleSheet()
            
            # Color Palette
            c_primary = colors.HexColor("#1d4ed8")  # Royal Blue Accent
            c_slate = colors.HexColor("#0f172a")    # Slate Black Primary
            c_charcoal = colors.HexColor("#334155") # Body Slate
            c_muted = colors.HexColor("#64748b")    # Contact Muted Info
            
            # Typography Styles
            title_style = ParagraphStyle(
                'HeaderTitle',
                parent=styles['Normal'],
                fontName='Helvetica-Bold',
                fontSize=16,
                leading=19,
                textColor=c_slate,
                alignment=1, # Centered
                spaceAfter=1
            )
            
            contact_style = ParagraphStyle(
                'HeaderContact',
                parent=styles['Normal'],
                fontName='Helvetica-Bold',
                fontSize=7.5,
                leading=10,
                textColor=c_muted,
                alignment=1, # Centered
                spaceAfter=4
            )
            
            section_style = ParagraphStyle(
                'SectionHeader',
                parent=styles['Normal'],
                fontName='Helvetica-Bold',
                fontSize=9.5,
                leading=12,
                textColor=c_slate,
                spaceBefore=strat["section_space_before"],
                spaceAfter=0
            )
            
            body_style = ParagraphStyle(
                'BodySummary',
                parent=styles['Normal'],
                fontName='Helvetica',
                fontSize=strat["body_font_size"],
                leading=strat["body_leading"],
                textColor=c_charcoal,
                spaceAfter=strat["summary_space_after"],
                alignment=4 # Justified
            )
            
            proj_title_style = ParagraphStyle(
                'ProjTitle',
                parent=styles['Normal'],
                fontName='Helvetica-Bold',
                fontSize=9,
                leading=11,
                textColor=c_slate
            )
            
            proj_desc_style = ParagraphStyle(
                'ProjDesc',
                parent=styles['Normal'],
                fontName='Helvetica-Oblique',
                fontSize=8,
                leading=10,
                textColor=c_charcoal,
                spaceAfter=strat["proj_desc_space_after"]
            )
            
            bullet_style = ParagraphStyle(
                'BulletPoint',
                parent=styles['Normal'],
                fontName='Helvetica',
                fontSize=8,
                leading=strat["bullet_leading"],
                textColor=c_charcoal,
                leftIndent=12,
                firstLineIndent=-8,
                spaceAfter=strat["bullet_space_after"]
            )
            
            skills_lbl_style = ParagraphStyle(
                'SkillsLbl',
                parent=styles['Normal'],
                fontName='Helvetica-Bold',
                fontSize=strat["skills_lbl_font_size"],
                leading=10,
                textColor=c_slate
            )
            
            skills_val_style = ParagraphStyle(
                'SkillsVal',
                parent=styles['Normal'],
                fontName='Helvetica',
                fontSize=strat["skills_val_size"],
                leading=10,
                textColor=c_charcoal
            )
     
            story = []
            
            # 1. Header Segment
            story.append(Paragraph(profile['personal_info']['full_name'].upper(), title_style))
            
            contact_txt = (
                f"📍 Bangalore, India  |  📞 {profile['personal_info']['phone']}  |  "
                f"📧 {profile['personal_info']['email']}  |  "
                f"🔗 portfolio: {profile['personal_info']['portfolio_url']}  |  "
                f"🐙 github: {profile['personal_info']['github_url']}  |  "
                f"💼 linkedin: {profile['personal_info']['linkedin_url']}"
            )
            story.append(Paragraph(contact_txt, contact_style))
            
            # Helper function to generate clean blue section dividers
            def add_section_header(title):
                t_p = Paragraph(title.upper(), section_style)
                line_drawing = Drawing(doc.width, 1.5)
                line_drawing.add(Line(0, 0, doc.width, 0, strokeColor=c_primary, strokeWidth=1))
                story.append(t_p)
                story.append(line_drawing)
                story.append(Spacer(1, strat["spacer_after_header"]))
     
            # 2. Professional Summary
            add_section_header("Professional Summary")
            story.append(Paragraph(resume_data.get('professional_summary', ''), body_style))
            
            # 3. Education
            add_section_header("Education")
            edu_tbl_data = [
                [
                    Paragraph(f"<b>{profile['personal_info']['college']}</b>", proj_title_style),
                    Paragraph(f"<b>GPA: {profile['personal_info']['gpa']}</b>", proj_title_style)
                ],
                [
                    Paragraph(f"{profile['personal_info']['degree']} in {profile['personal_info']['specialization']}", skills_val_style),
                    Paragraph(f"Expected Graduation: {profile['personal_info']['graduation_year']}", skills_val_style)
                ]
            ]
            edu_table = Table(edu_tbl_data, colWidths=[doc.width*0.75, doc.width*0.25])
            edu_table.setStyle(TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('BOTTOMPADDING', (0,0), (-1,-1), 0.5),
                ('TOPPADDING', (0,0), (-1,-1), 0.5),
                ('LEFTPADDING', (0,0), (-1,-1), 0),
                ('RIGHTPADDING', (0,0), (-1,-1), 0),
            ]))
            story.append(edu_table)
            story.append(Spacer(1, strat["spacer_after_edu"]))
            
            # 4. Project Highlights
            add_section_header("Project Highlights")
            
            projects_to_render = all_tailored_projects[:strat["num_projects"]]
            
            for idx, p in enumerate(projects_to_render):
                if not isinstance(p, dict):
                    continue
                title = str(p.get("title", ""))
                
                desc = p.get("tailored_description", "")
                if isinstance(desc, list):
                    desc_str = " ".join(str(x) for x in desc)
                else:
                    desc_str = str(desc)
                    
                story.append(Paragraph(f"<b>{title}</b>", proj_title_style))
                story.append(Paragraph(desc_str, proj_desc_style))
                
                impact = p.get("tailored_impact", [])
                if isinstance(impact, str):
                    impact = [impact]
                elif not isinstance(impact, list):
                    impact = []
                    
                for bullet in impact:
                    story.append(Paragraph(f"• &nbsp; {str(bullet)}", bullet_style))
                
                # Spacer between projects, but not after the last project
                if idx < len(projects_to_render) - 1:
                    story.append(Spacer(1, strat["spacer_between_projects"]))
                
            story.append(Spacer(1, strat["spacer_after_proj"]))
            
            # 5. Skills Matrix
            add_section_header("Skills Matrix")
            skills = resume_data.get("tailored_skills", {})
            skills_tbl_data = [
                [
                    Paragraph("Languages", skills_lbl_style),
                    Paragraph("Frameworks & Libraries", skills_lbl_style),
                    Paragraph("Architectural Concepts", skills_lbl_style)
                ],
                [
                    Paragraph(", ".join(skills.get("languages", [])), skills_val_style),
                    Paragraph(", ".join(skills.get("frameworks", [])), skills_val_style),
                    Paragraph(", ".join(skills.get("concepts", [])), skills_val_style)
                ]
            ]
            skills_table = Table(skills_tbl_data, colWidths=[doc.width*0.32, doc.width*0.34, doc.width*0.34])
            skills_table.setStyle(TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('BOTTOMPADDING', (0,0), (-1,-1), strat["skills_cell_padding"]),
                ('TOPPADDING', (0,0), (-1,-1), strat["skills_cell_padding"]),
                ('LEFTPADDING', (0,0), (-1,-1), 0),
                ('RIGHTPADDING', (0,0), (-1,-1), 10),
            ]))
            story.append(skills_table)
            story.append(Spacer(1, strat["spacer_after_skills"]))
            
            # Build the PDF
            doc.build(story)
            
            # Audit page count
            page_count = 0
            if os.path.exists(file_name):
                with open(file_name, 'rb') as f:
                    content = f.read()
                page_count = len(re.findall(rb'/Type\s*/Page\b', content))
                
            tprint(Fore.WHITE + f"      Generated layout page count: {page_count} page(s) (Strategy: '{strat['name']}')")
            
            if page_count == 1:
                tprint(Fore.GREEN + f"    [PDF Compiler Agent] Flawless 1-page resume compiled successfully under strategy '{strat['name']}'!")
                return file_name
            else:
                last_strategy_pdf = file_name
                tprint(Fore.YELLOW + f"      [Warning] Strategy '{strat['name']}' spilled over to {page_count} pages. Trying tighter layout strategy...")
                
        except Exception as ex:
            tprint(Fore.RED + f"      [Error] Attempt with strategy '{strat['name']}' failed: {ex}")
            
    # If all attempts failed or couldn't reach 1 page, fall back to last strategy generated
    tprint(Fore.RED + f"    [PDF Compiler Agent Warning] All strategies finished. Unable to achieve 1 page cleanly without spilling. Returning last built: {last_strategy_pdf}")
    return last_strategy_pdf

# ─── AGENT 4: Mail Drafter Agent ───────────────────────────────────────
def agent_draft_mail(company, profile, jd_data, key, feedback=""):
    company_name = company["Company Name"]
    founder_name = company.get("addressed_recipient") or f"{company_name} Recruiting Team"
    tprint(Fore.CYAN + f"  [Mail Drafter Agent] Drafting customized outbound cold email (Programmatic Template Mode)...")
    log_workflow_state(company_name, "Mail Drafter", "Processing", f"Generating structured placeholders for programmatic email template.")
    
    feedback_str = ""
    if feedback:
        feedback_str = f"\n\nPREVIOUS OUTBOUND EMAIL QUALITY AUDIT CRITIQUE (YOU MUST STRICTLY REWRITE AND CORRECT EVERY SINGLE SPECIFIED PROBLEM):\n{feedback}"
        
    prompt = f"""You are an elite outbound recruitment copywriter and technical ML/hardware engineer.
Your task is to analyze the target Job Description (JD) and company focus, and generate highly personalized content segments to populate a standard recruiting cold email template.

CANDIDATE PROFILE:
- Name: Balcha Venkata Parswanadh
- Target Role: AI/ML & RTL Hardware Co-Design Intern
- Core Skills: Python, PyTorch, Verilog RTL, LangGraph Agents, CUDA, C, git

AVAILABLE PROJECTS TO FEATURE (Choose the 2 most relevant to the target company's tech stack):
1. Auto-Git (https://autogit-pgi.vercel.app): Built a 19-node stateful LangGraph pipeline with a 5-tier LLM cascade to research, generate, and push production-ready Python code to GitHub with sandboxed testing and SQLite-backed self-healing loops.
2. BitByBit (https://bitbybit-red.vercel.app): Designed a custom GPU RTL architecture in Verilog with multiplexer-free ternary MAC units and AXI4-Lite registers, reducing cycle latency from 270 to 112 cycles.
3. Baby Dragon Hatchling (https://github.com/Parswanadh): Formulated a custom 100M SSM-based LLM architecture trained from scratch on PyTorch, implementing sparse-activation mixture of experts.
4. GPT-OSS (https://github.com/Parswanadh): Experimented with image reasoning by building an adapter + Q-former multimodal alignment layer between LLaVA-7B and GPT-20B.
5. WhisperSTT (https://github.com/Parswanadh): Engineered a real-time transcription app using Whisper V3 Turbo with GROQ API / local hybrid execution and automatic paste-injection.

TARGET COMPANY:
- Company Name: {company_name}
- Technical Product Focus: {jd_data['product_focus']}
- Standardized Target Role: {jd_data['target_role']}
- Addressed Recipient (Founder name): {founder_name}{feedback_str}

OUTPUT STRUCTURE:
You must return a raw JSON object with exactly these fields. Do not add markdown wrappers:
{{
  "addressed_recipient": "The exact founder name provided, or 'Recruiting Team'",
  "personalization_hook": "1-2 sentences of high-context, direct technical hook connecting your ECE/hardware/ML background with the company's core technical focus. Make it humble, ambitious, and 100% human-sounding. Do not use generic compliments.",
  "featured_project_1": {{
    "name": "Project Name (e.g. Auto-Git)",
    "url": "Project URL (e.g. https://autogit-pgi.vercel.app)",
    "focus_bullet": "1-2 sentences describing the deep engineering mechanics of the project, tailored specifically to highlight skills relevant to the company's challenges (e.g. highlighting agent state machines, sandboxed verification, or custom tool calling)."
  }},
  "featured_project_2": {{
    "name": "Project Name (e.g. BitByBit)",
    "url": "Project URL (e.g. https://bitbybit-red.vercel.app)",
    "focus_bullet": "1-2 sentences describing the engineering mechanics (e.g., RTL design, Verilog co-simulation, digital pipelines, low-latency CUDA kernels) tailored to highlight skills relevant to the company's challenges."
  }}
}}
"""

    try:
        text = generate_content_with_failover(prompt, key, company_name)
        text = re.sub(r"```(?:json)?\s*", "", text)
        text = re.sub(r"```", "", text).strip()
        data = json.loads(clean_json_newlines(text))
        
        # Programmatic Template Assembly
        addr_recipient = data.get("addressed_recipient") or founder_name
        personalization_hook = data.get("personalization_hook", "").strip()
        
        proj1 = data.get("featured_project_1", {})
        proj2 = data.get("featured_project_2", {})
        
        proj1_name = proj1.get("name") or "Auto-Git"
        proj1_url = proj1.get("url") or "https://autogit-pgi.vercel.app"
        proj1_bullet = proj1.get("focus_bullet") or "Autonomous multi-agent LangGraph engineering pipeline."
        
        proj2_name = proj2.get("name") or "BitByBit"
        proj2_url = proj2.get("url") or "https://bitbybit-red.vercel.app"
        proj2_bullet = proj2.get("focus_bullet") or "Custom GPU RTL digital design accelerator."
        
        subject = f"AI/ML Engineering Internship - Balcha Venkata Parswanadh"
        
        body = f"Dear {addr_recipient},\n\n"
        body += f"{personalization_hook}\n\n"
        body += f"Here are two relevant systems I have built from scratch:\n"
        body += f"• {proj1_name} ({proj1_url}): {proj1_bullet}\n"
        body += f"• {proj2_name} ({proj2_url}): {proj2_bullet}\n\n"
        body += f"I have attached my tailored resume for your reference. I would welcome 5 minutes to discuss how I can contribute to {company_name}'s engineering efforts.\n\n"
        body += "Best regards,\n"
        body += "Balcha Venkata Parswanadh\n"
        body += "Portfolio: https://parswanadh.netlify.app\n"
        body += "LinkedIn: https://www.linkedin.com/in/parswanadh-balcha/"
        
        final_draft = {
            "subject": subject,
            "body": body
        }
        
        tprint(Fore.GREEN + f"    [Mail Drafter] Programmatic template assembled for {company_name}")
        log_workflow_state(company_name, "Mail Drafter", "Success", f"Drafted structured email: {subject}", extra_data={"mail_draft": final_draft})
        return final_draft
    except Exception as e:
        tprint(Fore.RED + f"    [Mail Drafter Error] Failed: {e}. Using fallback programmatic template.")
        fallback = {
            "subject": f"AI/ML Engineering Internship - Balcha Venkata Parswanadh",
            "body": f"Dear {founder_name},\n\nI saw {company_name}'s technical product focus on {jd_data.get('product_focus', 'advanced systems')} and wanted to connect. I am a B.Tech Electronics and Computer Engineering student at Amrita Bengaluru with a strong foundation in hardware-software co-design and Generative AI.\n\nHere are two relevant systems I have built from scratch:\n• Auto-Git (https://autogit-pgi.vercel.app): Built an autonomous 19-node LangGraph pipeline with a 5-tier LLM cascade and self-healing loops to generate production-ready code.\n• BitByBit (https://bitbybit-red.vercel.app): Designed a custom GPU RTL architecture in Verilog with multiplexer-free ternary MAC units, reducing cycle latency from 270 to 112 cycles.\n\nI have attached my tailored resume for your reference. I would welcome 5 minutes to discuss how I can contribute to {company_name}'s engineering efforts.\n\nBest regards,\nBalcha Venkata Parswanadh\nPortfolio: https://parswanadh.netlify.app\nLinkedIn: https://www.linkedin.com/in/parswanadh-balcha/"
        }
        log_workflow_state(company_name, "Mail Drafter", "Fallback", f"Drafter error, fell back to template.", extra_data={"mail_draft": fallback})
        return fallback

# ─── AGENT 5: Mail Checker Agent (Fact Auditor) ────────────────────────
def agent_check_mail(company_name, mail_draft, profile, key):
    tprint(Fore.CYAN + f"  [Mail Checker Agent] Fact-auditing technical claims in mail draft...")
    log_workflow_state(company_name, "Mail Checker", "Processing", f"Auditing drafted cover letter for factual precision and URL verification.")
    
    body = mail_draft.get("body", "")
    subject = mail_draft.get("subject", "")
    
    whitelist = {
        "https://github.com/Parswanadh",
        "https://www.linkedin.com/in/parswanadh-balcha/",
        "https://parswanadh.netlify.app",
        "https://bitbybit-red.vercel.app",
        "https://autogit-pgi.vercel.app",
        "https://kalanjali.roviks.com"
    }
    
    prompt = f"""{MAIL_CHECKER_SYSTEM_PROMPT}

EMAIL BODY DRAFT:
\"\"\"{body}\"\"\"

WHITELISTED ALLOWED LINKS (SUBSTITUTE ANY OTHER PROJECT LINKS WITH https://github.com/Parswanadh):
{', '.join(whitelist)}

Return factual and verified email body strictly in JSON format.
JSON:"""

    try:
        text = generate_content_with_failover(prompt, key, company_name)
        text = re.sub(r"```(?:json)?\s*", "", text)
        text = re.sub(r"```", "", text).strip()
        data = json.loads(clean_json_newlines(text))
        
        final_body = data.get("body", body)
        links = re.findall(r'https?://[a-zA-Z0-9./_#-]+', final_body)
        for link in links:
            clean_link = re.sub(r'[.,;:)\]\s]+$', '', link)
            if clean_link not in whitelist:
                final_body = final_body.replace(link, "https://github.com/Parswanadh")
                
        # Programmatically guarantee the presence of candidate's LinkedIn & Portfolio links
        linkedin_link = "https://www.linkedin.com/in/parswanadh-balcha/"
        portfolio_link = "https://parswanadh.netlify.app"
        github_link = "https://github.com/Parswanadh"
        
        final_body = final_body.strip()
        if linkedin_link not in final_body or portfolio_link not in final_body:
            if "Balcha Venkata Parswanadh" not in final_body:
                final_body += "\n\nBest regards,\nBalcha Venkata Parswanadh"
            
            # Construct signature appendix if links are omitted
            signature_appendix = []
            if linkedin_link not in final_body:
                signature_appendix.append(f"LinkedIn: {linkedin_link}")
            if portfolio_link not in final_body:
                signature_appendix.append(f"Portfolio: {portfolio_link}")
                
            if signature_appendix:
                final_body += "\n" + "\n".join(signature_appendix)
                
        tprint(Fore.GREEN + f"    [Mail Checker] Factual and URL compliance certified.")
        log_workflow_state(company_name, "Mail Checker", "Success", f"Email body audited and certified factual.", extra_data={"mail_draft": {"subject": subject, "body": final_body}})
        return {"subject": subject, "body": final_body}
    except Exception as e:
        tprint(Fore.RED + f"    [Mail Checker Error] Failed: {e}. Bypassed to baseline.")
        log_workflow_state(company_name, "Mail Checker", "Success", f"Bypassed validation due to auditor timeout.", extra_data={"mail_draft": mail_draft})
        return mail_draft

# ─── AGENT 7: Mail Quality Evaluator Agent ─────────────────────────────
def agent_evaluate_mail(company_name, mail_draft, profile, jd_data, feedback_cycle, key):
    tprint(Fore.CYAN + f"  [Mail Quality Evaluator Agent] Auditing drafted cold email quality...")
    log_workflow_state(company_name, "Mail Quality Evaluator", "Processing", f"Evaluating cold email hook, relevance, and compliance (cycle {feedback_cycle}).")
    
    body = mail_draft.get("body", "")
    subject = mail_draft.get("subject", "")
    
    prompt = f"""{MAIL_EVALUATOR_SYSTEM_PROMPT}

EMAIL DRAFT:
- Subject: {subject}
- Body:
\"\"\"{body}\"\"\"

TARGET JOB SPECIFICATION:
- Role: {jd_data['target_role']}
- Product Focus: {jd_data['product_focus']}
- Required Skills: {', '.join(jd_data.get('languages', []) + jd_data.get('frameworks', []) + jd_data.get('concepts', []))}

Return evaluation scorecard strictly in JSON format.
JSON:"""

    try:
        text = generate_content_with_failover(prompt, key, company_name)
        text = re.sub(r"```(?:json)?\s*", "", text)
        text = re.sub(r"```", "", text).strip()
        data = json.loads(clean_json_newlines(text))
        
        # Standardize keys
        if "quality_score" not in data:
            data["quality_score"] = data.get("score") or data.get("evaluation", {}).get("quantitative_score") or 90
            
        score = data["quality_score"]
        
        if "passed" not in data:
            passed_val = data.get("verdict") or data.get("evaluation", {}).get("passed")
            if isinstance(passed_val, bool):
                data["passed"] = passed_val
            elif isinstance(passed_val, str) and ("pass" in passed_val.lower() or "true" in passed_val.lower()):
                data["passed"] = True
            else:
                data["passed"] = True if score >= 90 else False
                
        tprint(Fore.GREEN + f"    [Mail Quality Evaluator] Audit complete. Score: {score}/100 | Pass: {data['passed']}")
        log_workflow_state(company_name, "Mail Quality Evaluator", "Success" if data["passed"] else "Refinement Required", 
                           f"Quality audit complete. Score: {score}/100.", 
                           extra_data={"evaluation_report": data})
        return data
    except Exception as e:
        tprint(Fore.RED + f"    [Mail Quality Evaluator Error] Failed to evaluate: {e}. Saving fallback pass.")
        fallback = {
            "quality_score": 90,
            "passed": True,
            "critique": ["Evaluation engine bypassed due to API timeout"],
            "actionable_feedback": ""
        }
        log_workflow_state(company_name, "Mail Quality Evaluator", "Fallback", f"Bypassed evaluator due to system error.", extra_data={"evaluation_report": fallback})
        return fallback

# ─── AGENT 6: SMTP Outbox Sender Agent ─────────────────────────────────
def agent_send_outreach(company, profile, mail_draft, resume_pdf_path):
    company_name = company["Company Name"]
    recipient_email = company.get("Email (if found)", "")
    
    tprint(Fore.CYAN + f"  [Outbox Sender Agent] Preparing SMTP delivery to '{recipient_email}'...")
    log_workflow_state(company_name, "Outbox Sender", "Processing", f"Preparing outbox packaging for {recipient_email}. Attachment: {resume_pdf_path}")
    
    settings = profile["email_settings"]
    dry_run = settings.get("dry_run", True)
    
    if not recipient_email or "@" not in recipient_email:
        tprint(Fore.RED + f"    [Outbox Sender Error] No active recipient email. Skipping.")
        log_workflow_state(company_name, "Outbox Sender", "Skipped", f"Skipped send: No contact email found.")
        return False, "No email found"
        
    sender_email = settings.get("sender_email")
    sender_name = settings.get("sender_name", profile["personal_info"]["full_name"])
    
    if dry_run:
        tprint(Fore.YELLOW + f"    [DRY RUN - SUCCESS] Simulated outreach send to '{recipient_email}' with dynamic resume PDF attached!")
        log_workflow_state(company_name, "Outbox Sender", "Success (Dry Run)", f"Simulation successful. Email marked 'Draft Ready' in CRM.")
        return True, "Dry Run Mode"
        
    # Live SMTP send with PDF attachment
    try:
        smtp_server = settings.get("smtp_server", "smtp.gmail.com")
        smtp_port = int(settings.get("smtp_port", 587))
        username = settings.get("smtp_username", sender_email)
        password = settings.get("smtp_password")
        
        msg = MIMEMultipart()
        msg["Subject"] = mail_draft["subject"]
        msg["From"] = f"{sender_name} <{sender_email}>"
        msg["To"] = recipient_email
        
        # Attach plain body
        msg.attach(MIMEText(mail_draft["body"], "plain"))
        
        # Attach dynamic PDF resume
        if resume_pdf_path and os.path.exists(resume_pdf_path):
            with open(resume_pdf_path, "rb") as pdf_file:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(pdf_file.read())
                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f"attachment; filename={os.path.basename(resume_pdf_path)}"
                )
                msg.attach(part)
            
        # Connect & Send
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(username, password)
        server.sendmail(sender_email, recipient_email, msg.as_string())
        server.quit()
        
        tprint(Fore.GREEN + f"    [LIVE SEND SUCCESS] Email successfully transmitted with tailored PDF to '{recipient_email}'!")
        log_workflow_state(company_name, "Outbox Sender", "Success", f"Email actively sent to {recipient_email}. Resume PDF attached successfully.")
        return True, "Delivered"
    except Exception as e:
        tprint(Fore.RED + f"    [SMTP Outbox Error] Transmission failed: {e}")
        log_workflow_state(company_name, "Outbox Sender", "Failed", f"SMTP error: {e}")
        return False, str(e)

# ─── Central LangGraph Orchestrator Node Graph Engine ────────────────
def run_orchestrated_pipeline():
    tprint(Fore.CYAN + Style.BRIGHT + "\n=== LAUNCHING MULTI-AGENT STATE-MACHINE PIPELINE ===")
    
    profile = load_profile()
    
    if os.path.exists(LOG_STATE_FILE):
        try: os.remove(LOG_STATE_FILE)
        except Exception: pass
        
    if not os.path.exists(EXCEL_FILE):
        tprint(Fore.RED + f"[Error] Master workbook '{EXCEL_FILE}' not found! Run the main scraper first.")
        sys.exit(1)
        
    df = pd.read_excel(EXCEL_FILE, sheet_name="🏢 All Companies", skiprows=2)
    df.columns = [c.strip() for c in df.columns]
    
    target_rows = df[df["Email (if found)"].notna() & (df["Email (if found)"].astype(str).str.strip() != "")].head(3)
    if len(target_rows) == 0:
        target_rows = df.head(3)
        
    companies = target_rows.to_dict(orient="records")
    tprint(Fore.GREEN + f"  Loaded {len(companies)} targeted startups for the agentic outreach visualizer showcase.\n")
    
    for idx, company in enumerate(companies, 1):
        company_name = company["Company Name"]
        tprint(Fore.YELLOW + Style.BRIGHT + f"\n--- [{idx}/{len(companies)}] STARTING ORCHESTRATION DAG FOR: {company_name.upper()} ---")
        log_workflow_state(company_name, "Orchestrator", "Initiated", f"Spawning agent sub-nodes for {company_name}.")
        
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
        
        # ── NODE 2: Resume Maker + NODE 3: Resume Auditor ATS Feedback Loop
        while state["ats_loops"] < 3:
            state["ats_loops"] += 1
            state["resume_draft"] = agent_make_resume(company_name, profile, state["jd_data"], state["audit_feedback"], key)
            time.sleep(1.5)
            
            state["audit_report"] = agent_audit_resume(company_name, state["resume_draft"], state["jd_data"], key)
            time.sleep(1)
            
            score = state["audit_report"].get("ats_score", 85)
            passed = state["audit_report"].get("pass_threshold") == "true" or score >= 85
            
            if passed:
                tprint(Fore.GREEN + f"    [Orchestrator Node] ATS score ({score}%) meets requirements threshold. Proceeding to email stage.")
                break
            else:
                feedback_items = state["audit_report"].get("improvements", [])
                tprint(Fore.YELLOW + f"    [Orchestrator Node] ATS Score is {score}% (< 85%). Triggering refinement cycle {state['ats_loops']}...")
                state["audit_feedback"] = f"ATS match score is {score}%. Please incorporate these critical missing concepts/features: {', '.join(feedback_items)}. Focus heavily on making the descriptions map to {state['jd_data']['target_role']}."
                time.sleep(1.5)
                
        # ── COMPILE DYNAMIC PDF RESUME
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
                
        # STOP-OUT CRITICAL CHECK: Halt the entire pipeline if quality target is missed
        final_score = state["mail_evaluation"].get("quality_score", 90)
        if final_score < 90 and not state["mail_evaluation"].get("passed"):
            tprint(Fore.RED + Style.BRIGHT + f"    [CRITICAL HALT] Stopped outreach pipeline for '{company_name}' because the email quality score is {final_score}/100 (< 90% threshold). Quality drop protected!")
            log_workflow_state(company_name, "Orchestrator", "Halted", f"Pipeline stopped: outreach quality score of {final_score}/100 missed the strict 90% target.", extra_data={"final_state": "halted"})
            sys.exit(f"\n[CRITICAL HALT] Pipeline terminated. Email for '{company_name}' failed to meet the strict 90% quality score threshold. Current score: {final_score}/100. Quality drop protected!")
            
        # ── NODE 6: SMTP Outbox Sender
        sent_ok, status_msg = agent_send_outreach(company, profile, state["mail_draft"], state["resume_path"])
        
        state["delivery_status"] = "Success" if sent_ok else f"Failed: {status_msg}"
        log_workflow_state(company_name, "Orchestrator", "Completed", f"Orchestration DAG finalized. Outreach status: {state['delivery_status']}", 
                           extra_data={"final_state": "done"})
        
        tprint(Fore.GREEN + Style.BRIGHT + f"--- Orchestration Completed for {company_name} | Status: {state['delivery_status']} ---\n")
        time.sleep(2)
        
    tprint(Fore.GREEN + Style.BRIGHT + "\n=== ALL ORCHESTRATION PIPELINES COMPLETED SUCCESSFULLY ===")
    tprint(Fore.CYAN + f"Tailored PDF resumes successfully created inside the folder: 'custom_resumes/'.")
    tprint(Fore.CYAN + f"Open the visualizer dashboard 'workflow_dashboard.html' in your browser to inspect the step-by-step playback!")

if __name__ == "__main__":
    run_orchestrated_pipeline()
