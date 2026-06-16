"""
Cold Mail Automation Engine for Bangalore AI Companies
Think like an expert automation engineer: 
- Dual LLM support (Gemini + NVIDIA NIM)
- Multiple mail providers (Resend, SendGrid, Native SMTP / Gmail App Passwords)
- Smart Project Selection: Matches user's projects with company focus dynamically using AI
- Dry Run & HTML Preview Dashboard
- Cold Mail CRM integration (updates bangalore_ai_companies.xlsx directly)
- Anti-Spam limits & deliverability guards
"""

import os
import sys
import json
import time
import random
import re
import smtplib
import threading
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import pandas as pd
import openpyxl
from openpyxl.styles import PatternFill, Font
import requests
from colorama import Fore, Style, init
from google import genai
from openai import OpenAI
from env_loader import get_gemini_key, get_gemini_keys, get_nvidia_api_key, get_smtp_password
from shared.validation.verifier import generate_verified
from shared.validation.models import InternMail

init(autoreset=True)

# ─── Load Configurations ──────────────────────────────────────────────────────
PROFILE_FILE = "user_profile.json"
EXCEL_FILE = "bangalore_ai_companies.xlsx"

def load_user_profile():
    if not os.path.exists(PROFILE_FILE):
        print(Fore.RED + f"[Error] Profile file '{PROFILE_FILE}' not found! Please create it first.")
        sys.exit(1)
    with open(PROFILE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

_GEMINI_KEYS_CACHE = None

def _get_gemini_keys():
    global _GEMINI_KEYS_CACHE
    if _GEMINI_KEYS_CACHE is None:
        _GEMINI_KEYS_CACHE = get_gemini_keys()
        if not _GEMINI_KEYS_CACHE:
            print(Fore.RED + "[Error] No Gemini API keys found in .env! Set GEMINI_API_KEYS.")
            sys.exit(1)
    return _GEMINI_KEYS_CACHE

current_key_index = 0
_key_lock = threading.Lock()

def get_next_gemini_client():
    global current_key_index
    keys = _get_gemini_keys()
    with _key_lock:
        key = keys[current_key_index]
        current_key_index = (current_key_index + 1) % len(keys)
    return genai.Client(api_key=key), key

def get_founder_name(company_name, nim_key=None):
    """Query Gemini with automatic round-robin keys pool, falling back to NIM if needed"""
    prompt = f"""You are an expert on the Indian startup ecosystem.
Who is the founder, co-founder, or prominent leader of the Bangalore AI startup '{company_name}'?
Provide ONLY their first name (e.g. 'Saurabh' for Ati Motors, 'Vivek' or 'Pratyush' for Sarvam AI, 'Raghu' for Yellow.ai).
If not highly confident of a specific person, return the company name followed by 'Team' (e.g. 'Ati Motors Team').
Do not output any other text, punctuation, or explanations. Just the name.

Name:"""
    
    # Try rotating through Gemini keys
    keys = _get_gemini_keys()
    for i in range(len(keys)):
        client, key = get_next_gemini_client()
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )
            name = response.text.strip().replace(".", "").replace(",", "")
            if name and len(name) < 30 and "429" not in name and "RESOURCE_EXHAUSTED" not in name:
                return name
        except Exception as ge:
            err_str = str(ge)
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                continue
            
    # Fallback to NIM Llama 3.3 70B / Nemotron if NIM key is available
    from env_loader import get_nvidia_base_url
    if nim_key and "REPLACE" not in nim_key and len(nim_key) > 10:
        try:
            client = OpenAI(base_url=get_nvidia_base_url(), api_key=nim_key)
            resp = client.chat.completions.create(
                model="meta/llama-3.3-70b-instruct",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=50,
                temperature=0.1
            )
            name = resp.choices[0].message.content.strip().replace(".", "").replace(",", "")
            if name and len(name) < 30:
                return name
        except Exception:
            pass
            
    return f"{company_name} Team"

# ─── LLM Personalized Mail Generation ──────────────────────────────────────────
def generate_mail_gemini(profile, company, founder_name):
    """Generate dynamic subject and body using Gemma-4-31b-it with round-robin Gemini keys"""
    prompt = compose_prompt(profile, company, founder_name)
    
    # Try rotating through Gemini keys
    keys = _get_gemini_keys()
    for i in range(len(keys)):
        client, key = get_next_gemini_client()
        try:
            response = client.models.generate_content(
                model="gemma-4-31b-it",
                contents=prompt,
            )
            text_out = response.text.strip()
            parsed = parse_llm_json_response(text_out)
            if parsed and parsed.get("subject") and parsed.get("body"):
                return parsed
        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                continue
            elif "404" in err_str or "not found" in err_str:
                try:
                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=prompt
                    )
                    parsed = parse_llm_json_response(response.text.strip())
                    if parsed: return parsed
                except Exception:
                    pass
                
    return None

def generate_mail_nim(profile, company, founder_name, nim_key):
    """Generate dynamic subject and body using NVIDIA NIM Mistral Large 3"""
    from env_loader import get_nvidia_base_url, get_nim_enrich_model
    client = OpenAI(
        base_url=get_nvidia_base_url(),
        api_key=nim_key
    )
    
    prompt = compose_prompt(profile, company, founder_name)
    system_instruction = profile["email_settings"].get("custom_system_instruction", "")
    
    model = get_nim_enrich_model()
    
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": prompt}
            ],
            max_tokens=2048,
            temperature=0.7,
        )
        try:
            verified = generate_verified(prompt, InternMail)
            return {"subject": verified.subject, "body": verified.body, "selected_projects": verified.projects_matched}
        except Exception:
            return parse_llm_json_response(resp.choices[0].message.content.strip())
    except Exception as e:
        print(Fore.RED + f"  [NIM generation failed] {e}")
        return None

def validate_and_sanitize_email(mail_data, profile):
    """Validate generated cold email against strict whitelist of allowed URLs and fact-check technical claims"""
    if not mail_data or not mail_data.get("body"):
        return mail_data
        
    body = mail_data.get("body", "")
    
    # Strictly whitelisted allowed URLs (main socials + verified live project links)
    whitelist = {
        "https://github.com/Parswanadh",
        "https://www.linkedin.com/in/parswanadh-balcha/",
        "https://parswanadh.netlify.app",
        "https://bitbybit-red.vercel.app",
        "https://autogit-pgi.vercel.app",
        "https://kalanjali.roviks.com"
    }
    
    # Find all links using a robust regex pattern
    links = re.findall(r'https?://[a-zA-Z0-9./_#-]+', body)
    
    for link in links:
        clean_link = re.sub(r'[.,;:)\]\s]+$', '', link)
        if clean_link not in whitelist:
            print(Fore.YELLOW + f"    [Cross-Validation] Flagged unauthorized link: {clean_link}")
            body = body.replace(link, "https://github.com/Parswanadh")
            print(Fore.GREEN + f"    [Cross-Validation] Sanitized link with verified main GitHub URL.")
            
    # Dynamically compile candidate actual factual details from user profile
    actual_details_list = []
    for p in profile.get("projects", []):
        proj_str = f"- Project '{p['title']}': {p['description']}"
        if p.get("tech_stack"):
            proj_str += f"\n  Tech Stack: {', '.join(p['tech_stack'])}"
        if p.get("live_url"):
            proj_str += f"\n  Deployed Live URL: {p['live_url']}"
        else:
            proj_str += f"\n  Deployed Live URL: None (must strictly point to {profile['personal_info']['github_url']})"
        if p.get("impact"):
            proj_str += "\n  Factual Impact/Metrics:"
            for bullet in p["impact"]:
                proj_str += f"\n    * {bullet}"
        actual_details_list.append(proj_str)
        
    actual_factual_details = "\n\n".join(actual_details_list)
            
    # 2. Fact-checking Critic Pass
    print(Fore.WHITE + "    [Cross-Validation] Executing LLM fact-checking verifier pass...")
    critic_prompt = f"""You are a strict technical verification agent.
Cross-validate the generated email body against the candidate's actual project list to verify that every single claim, feature, metric, and technology is 100% accurate and factual.

CANDIDATE ACTUAL FACTUAL DETAILS:
{actual_factual_details}

GENERATED EMAIL BODY:
\"\"\"{body}\"\"\"

STRICT TECHNICAL CLAIMS VERIFICATION INSTRUCTIONS:
1. Verify every sentence. Every metric, framework, or architectural detail mentioned must strictly match the candidate factual details.
2. If the email attributes any feature, metric, or technique of one project to another (e.g., claiming Kalanjali uses LangGraph, or claiming BitByBit uses FAISS or ChromaDB), this is a hallucination! You MUST rewrite and correct it.
3. Ensure that absolutely NO raw source code file names or extension paths (such as 'kv_page_table.v', 'tiled_attention_ctrl.v', 'run_cosim.py', 'SiliconDieCanvas.tsx', etc.) are present in the email body. Talk about the concepts, features, or engineering achievements instead. If any are found, remove them.
4. STRICT URL VERIFICATION: Ensure the ONLY allowed links in the email body or signature are:
   - https://github.com/Parswanadh
   - https://www.linkedin.com/in/parswanadh-balcha/
   - https://parswanadh.netlify.app
   - https://bitbybit-red.vercel.app
   - https://autogit-pgi.vercel.app
   - https://kalanjali.roviks.com
   No other links are whitelisted. Any other project links (like /kb-rag or /bdh-model) MUST be replaced with 'https://github.com/Parswanadh'.
5. Ensure the email has clean spacing and layout with bullet points.
6. If everything is already 100% accurate, return the generated body exactly as is.
7. Return your final corrected email body inside the JSON output.

Return your response in STRICT JSON format:
{{
  "is_factual": true/false,
  "corrections_made": "none or details",
  "body": "the final corrected and verified email body"
}}

JSON:"""

    keys = _get_gemini_keys()
    for i in range(len(keys)):
        client, key = get_next_gemini_client()
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=critic_prompt
            )
            parsed_critic = parse_llm_json_response(response.text.strip())
            if parsed_critic and parsed_critic.get("body"):
                body = parsed_critic.get("body")
                print(Fore.GREEN + f"    [Cross-Validation] fact-check complete. Factual: {parsed_critic.get('is_factual')}")
                break
        except Exception:
            continue
            
    # Perform a second regex whitelist pass on the output from the critic to ensure 100% compliance
    final_links = re.findall(r'https?://[a-zA-Z0-9./_#-]+', body)
    for link in final_links:
        clean_link = re.sub(r'[.,;:)\]\s]+$', '', link)
        if clean_link not in whitelist:
            body = body.replace(link, "https://github.com/Parswanadh")
            
    mail_data["body"] = body
    return mail_data


def compose_prompt(profile, company, founder_name):
    """Build the dynamic contextual prompt for email personalization"""
    
    projects_str = ""
    for idx, p in enumerate(profile["projects"], 1):
        projects_str += f"\nProject {idx}: {p['title']}\n"
        projects_str += f"  Description: {p['description']}\n"
        projects_str += f"  Tech Stack: {', '.join(p['tech_stack'])}\n"
        if p.get("github_url"):
            projects_str += f"  GitHub: {p['github_url']}\n"
        if p.get("live_url"):
            projects_str += f"  Live/Deployed Link: {p['live_url']}\n"
        if p.get("impact"):
            projects_str += "  Achievements/Impact:\n"
            for bullet in p["impact"]:
                projects_str += f"    - {bullet}\n"
        if p.get("keywords"):
            projects_str += f"  Keywords: {', '.join(p['keywords'])}\n"

    prompt = f"""You are a deeply passionate B.Tech student in Electronics and Computer Engineering at Amrita Vishwa Vidyapeetham, Bengaluru.
Your task is to write a highly customized, ultra-personalized, technically stellar cold email and subject line from the candidate to the company listed below.

CANDIDATE INFORMATION:
- Name: {profile['personal_info']['full_name']}
- Education: {profile['personal_info']['degree']} in {profile['personal_info']['specialization']} from {profile['personal_info']['college']} (GPA: {profile['personal_info']['gpa']}, Graduating: {profile['personal_info']['graduation_year']})
- Target Role: {company.get('Target Role') or profile['target_role']}
- Main Skills: {', '.join(profile['skills']['languages'] + profile['skills']['frameworks'] + profile['skills']['concepts'])}
- Contact Details: Email: {profile['personal_info']['email']}, LinkedIn: {profile['personal_info']['linkedin_url']}, GitHub: {profile['personal_info']['github_url']}, Phone: {profile['personal_info']['phone']}

CANDIDATE'S PROJECTS:
{projects_str}

TARGET COMPANY DETAILS:
- Company Name: {company['Company Name']}
- Type: {company['Type']}
- Description: {company['Description']}
- AI Tags/Domain: {company['AI Domain / Tags']}
- Website: {company['Website']}
- Addressed Recipient: {founder_name}

INSTRUCTIONS & STRUCTURE:
1. Identify the 1 or 2 projects from the candidate's list that are the absolute best technical fit for this specific company's focus (e.g. match silicon design/acceleration project to hardware focus, or LangGraph/agentic pipeline project to LLM/AI focus).
2. Greet the recipient by their resolved name: {founder_name}. E.g. 'Hi {founder_name},' or 'Dear {founder_name},'. Never use placeholders like '[Name]' or '[Founder]'. If founder_name contains "Team", greet them as "Dear {founder_name},".
3. Structure the email body into a clean, highly readable layout with bullet points:
   - Section 1 (Excitement & Alignment): Write a short introductory paragraph stating your ECE B.Tech student background at Amrita Vishwa Vidyapeetham, Bengaluru and expressing genuine, specific excitement about what they do at {company['Company Name']} (refer explicitly to their description or focus).
   - Section 2 (Matched Project Bullet Points): Describe the matching 1 or 2 projects in a bulleted list (using '-' for bullets) of exactly 2 or 3 high-impact technical points.
     - Each bullet point must highlight a specific technical project, its architecture, and engineering achievements (e.g., if matching Auto-Git, talk about the 19-node stateful LangGraph DAG, event-sourcing reducers, and ChromaDB caching. If matching BitByBit, talk about the custom Verilog-2005 edge LLM silicon accelerator, multiplier-free ternary MAC units, and virtualized MMU page table allocator. If matching BDH model, talk about PyTorch O(N) linear attention and model distillation).
     - CRITICAL: If you mention a project, you MUST explicitly include its live/deployed website link (e.g. `https://autogit-pgi.vercel.app` for Auto-Git, `https://bitbybit-red.vercel.app` for BitByBit, or custom project GitHub links like `https://github.com/Parswanadh/bdh-model`) directly inside that specific bullet point text. Always prefix links with https://.
   - Section 3 (Closing Call-to-Action): Write a single polite closing sentence asking if they are taking interns this season or if they have 5 minutes for a quick chat.
4. Tone: Energetic, ambitious, technically rigorous, and 100% human-written. Strictly avoid generic corporate fluff (e.g. "I hope this email finds you well", "As a passionate student...", "value addition", "cutting edge"). Let your passion for building complex systems show through the detailed engineering mechanics!
5. Signature: Append your professional contact details at the end of the email exactly in this format:
Name: Balcha Venkata Parswanadh
Phone: +91 8341717162
Email: venkataparswanadh@gmail.com
GitHub: https://github.com/Parswanadh
LinkedIn: https://www.linkedin.com/in/parswanadh-balcha/
Portfolio: https://parswanadh.netlify.app
6. Subject Line: Write a highly tailored subject line. Keep it under 8 words. Mention the target role and a brief connection to the company. Do not use tags, brackets, or generic phrases.
7. Length: The email body text (paragraphs, bullet points, and CTA, excluding the final signature) must be strictly between 120 and 160 words. Ensure it is detailed, substantive, and highly customized. Use '\\n' or '\\n\\n' to properly space the paragraphs and bullet points so they are formatted cleanly when rendered.
8. CRITICAL NEGATIVE CONSTRAINT: Under no circumstances should you ever mention raw source code file names or extension paths (such as 'kv_page_table.v', 'tiled_attention_ctrl.v', 'run_cosim.py', 'SiliconDieCanvas.tsx', 'online_softmax_unit.v', etc.) in the email body. Talk about the concepts, features, or engineering achievements instead. Filenames look robotic and must be omitted.

Return your response in a STRICT JSON format. Do NOT wrap in markdown block. The JSON must contain exactly three keys:
- "selected_projects": A list of strings of the title(s) of the projects you matched.
- "subject": The email subject line.
- "body": The personalized email body text (use '\\n' for line breaks).

JSON:"""
    return prompt

def parse_llm_json_response(text):
    text = re.sub(r"```(?:json)?\s*", "", text)
    text = re.sub(r"```", "", text).strip()
    try:
        data = json.loads(text)
        if isinstance(data, dict) and "subject" in data and "body" in data:
            return data
    except Exception:
        # Fallback regex parsing if JSON has formatting errors
        try:
            subject_match = re.search(r'"subject"\s*:\s*"(.*?)"', text)
            body_match = re.search(r'"body"\s*:\s*"(.*?)"', text, re.DOTALL)
            projects_match = re.search(r'"selected_projects"\s*:\s*\[(.*?)\]', text)
            if subject_match and body_match:
                body = body_match.group(1).replace("\\n", "\n").replace('\\"', '"')
                subject = subject_match.group(1).replace('\\"', '"')
                projects = [p.strip().strip('"') for p in projects_match.group(1).split(",")] if projects_match else []
                return {"selected_projects": projects, "subject": subject, "body": body}
        except Exception:
            pass
    return None

# ─── Email Sending Engine ─────────────────────────────────────────────────────
def send_email(profile, recipient_email, subject, body):
    """Robust email dispatcher supporting SMTP, Resend, and SendGrid"""
    settings = profile["email_settings"]
    provider = settings.get("provider", "smtp").lower()
    
    sender_email = settings.get("sender_email")
    sender_name = settings.get("sender_name", profile["personal_info"]["full_name"])
    
    if settings.get("dry_run", True):
        print(Fore.YELLOW + f"  [DRY RUN] Would send to: {recipient_email} | Subject: {subject}")
        return True, "Dry Run Mode"
        
    if not recipient_email or "@" not in recipient_email:
        return False, "Invalid recipient email"

    if provider == "smtp" or provider == "gmail":
        return send_via_smtp(settings, recipient_email, subject, body, sender_email, sender_name)
    elif provider == "resend":
        return send_via_resend(profile["api_keys"]["email_service_api_key"], recipient_email, subject, body, sender_email, sender_name)
    elif provider == "sendgrid":
        return send_via_sendgrid(profile["api_keys"]["email_service_api_key"], recipient_email, subject, body, sender_email, sender_name)
    else:
        return False, f"Unsupported email provider: {provider}"

def send_via_smtp(settings, recipient, subject, body, sender_email, sender_name):
    try:
        smtp_server = settings.get("smtp_server", "smtp.gmail.com")
        smtp_port = int(settings.get("smtp_port", 587))
        username = settings.get("smtp_username", sender_email)
        password = settings.get("smtp_password") or get_smtp_password()
        
        if not password:
            return False, "SMTP password / Gmail App Password is missing in config or .env"
            
        msg = MIMEMultipart()
        msg['From'] = f"{sender_name} <{sender_email}>"
        msg['To'] = recipient
        msg['Subject'] = subject
        
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(username, password)
        server.sendmail(sender_email, recipient, msg.as_string())
        server.quit()
        return True, "Success via SMTP"
    except Exception as e:
        return False, f"SMTP Error: {str(e)}"

def send_via_resend(api_key, recipient, subject, body, sender_email, sender_name):
    if not api_key or "REPLACE" in api_key:
        return False, "Resend API key is missing"
    
    url = "https://api.resend.com/emails"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "from": f"{sender_name} <{sender_email}>",
        "to": recipient,
        "subject": subject,
        "text": body
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
        if resp.status_code in (200, 201, 202):
            return True, f"Success via Resend (ID: {resp.json().get('id', 'N/A')})"
        else:
            return False, f"Resend Error {resp.status_code}: {resp.text}"
    except Exception as e:
        return False, f"Resend Connection Error: {str(e)}"

def send_via_sendgrid(api_key, recipient, subject, body, sender_email, sender_name):
    if not api_key or "REPLACE" in api_key:
        return False, "SendGrid API key is missing"
        
    url = "https://api.sendgrid.com/v3/mail/send"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "personalizations": [{"to": [{"email": recipient}]}],
        "from": {"email": sender_email, "name": sender_name},
        "subject": subject,
        "content": [{"type": "text/plain", "value": body}]
    }
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
        if resp.status_code in (200, 201, 202):
            return True, "Success via SendGrid"
        else:
            return False, f"SendGrid Error {resp.status_code}: {resp.text}"
    except Exception as e:
        return False, f"SendGrid Connection Error: {str(e)}"

# ─── CRM Excel Updating ───────────────────────────────────────────────────────
def update_excel_status(company_name, date_sent, status, notes):
    """Find company in spreadsheet tracker sheet and update in-place"""
    if not os.path.exists(EXCEL_FILE):
        return
        
    try:
        wb = openpyxl.load_workbook(EXCEL_FILE)
        
        # We need to update two sheets if possible: "🏢 All Companies" and "📧 Cold Mail Tracker"
        for sheet_name in ["🏢 All Companies", "📧 Cold Mail Tracker"]:
            if sheet_name not in wb.sheetnames:
                continue
            ws = wb[sheet_name]
            
            # Find the header columns
            col_map = {}
            for col in range(1, ws.max_column + 1):
                header = ws.cell(row=3 if sheet_name == "🏢 All Companies" else 2, column=col).value
                if header:
                    col_map[header] = col
            
            name_col = col_map.get("Company Name")
            status_col = col_map.get("Notes / Cold Mail Status") or col_map.get("Status")
            date_col = col_map.get("Date Sent")
            notes_col = col_map.get("Response / Notes")
            email_col = col_map.get("Email (if found)")
            
            if not name_col:
                continue
                
            start_row = 4 if sheet_name == "🏢 All Companies" else 3
            
            for row in range(start_row, ws.max_row + 1):
                name_val = ws.cell(row=row, column=name_col).value
                if name_val and str(name_val).strip().lower() == company_name.strip().lower():
                    # Update status
                    if status_col:
                        cell = ws.cell(row=row, column=status_col)
                        cell.value = status
                        if "Success" in status or "Sent" in status:
                            cell.fill = PatternFill(start_color="d4edda", end_color="d4edda", fill_type="solid") # light green
                            cell.font = Font(name="Segoe UI", bold=True, color="155724")
                        elif "Failed" in status:
                            cell.fill = PatternFill(start_color="f8d7da", end_color="f8d7da", fill_type="solid") # light red
                            cell.font = Font(name="Segoe UI", bold=True, color="721c24")
                            
                    # Update Date Sent
                    if date_col:
                        ws.cell(row=row, column=date_col, value=date_sent)
                        
                    # Update Notes
                    if notes_col and notes:
                        ws.cell(row=row, column=notes_col, value=notes)
                        
        wb.save(EXCEL_FILE)
    except Exception as e:
        print(Fore.RED + f"  [Spreadsheet Update Error] Failed to update Excel: {e}")

# ─── Local HTML Dashboard Generation ──────────────────────────────────────────
def generate_html_preview(drafts):
    """Creates a gorgeous, responsive side-by-side preview panel of generated drafts"""
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Cold Outreach AI Draft Preview Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&family=Inter:wght@300;400;500;600&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-dark: #0a0e17;
            --bg-card: #131a26;
            --accent-blue: #4361ee;
            --accent-purple: #7209b7;
            --text-main: #f0f4ff;
            --text-muted: #8fa0c4;
            --border-color: #243249;
            --status-green: #2ec4b6;
        }
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }
        body {
            background-color: var(--bg-dark);
            color: var(--text-main);
            font-family: 'Inter', sans-serif;
            padding: 2rem;
            line-height: 1.6;
        }
        header {
            max-width: 1200px;
            margin: 0 auto 2rem auto;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 1.5rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        h1 {
            font-family: 'Outfit', sans-serif;
            font-size: 2rem;
            font-weight: 700;
            background: linear-gradient(135deg, #00f2fe, #4facfe, #b19ffb);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .stats {
            background-color: var(--bg-card);
            border: 1px solid var(--border-color);
            padding: 0.5rem 1rem;
            border-radius: 12px;
            font-family: 'Outfit', sans-serif;
            font-size: 0.9rem;
            color: var(--status-green);
            font-weight: 600;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            display: flex;
            flex-direction: column;
            gap: 2rem;
        }
        .draft-card {
            background-color: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            overflow: hidden;
            display: grid;
            grid-template-columns: 1fr 1.5fr;
            box-shadow: 0 8px 30px rgba(0,0,0,0.3);
            transition: transform 0.2s, border-color 0.2s;
        }
        .draft-card:hover {
            transform: translateY(-2px);
            border-color: var(--accent-blue);
        }
        .company-info {
            padding: 1.8rem;
            background-color: rgba(255,255,255,0.02);
            border-right: 1px solid var(--border-color);
        }
        .company-name {
            font-family: 'Outfit', sans-serif;
            font-size: 1.4rem;
            font-weight: 600;
            margin-bottom: 0.5rem;
            color: #ffffff;
        }
        .company-badge {
            display: inline-block;
            padding: 0.25rem 0.6rem;
            background: linear-gradient(135deg, var(--accent-blue), var(--accent-purple));
            color: white;
            border-radius: 8px;
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            margin-bottom: 1rem;
        }
        .info-field {
            margin-bottom: 1rem;
        }
        .info-label {
            font-size: 0.8rem;
            text-transform: uppercase;
            color: var(--text-muted);
            letter-spacing: 0.5px;
            margin-bottom: 0.2rem;
        }
        .info-value {
            font-size: 0.95rem;
            color: var(--text-main);
        }
        .info-link {
            color: #4facfe;
            text-decoration: none;
        }
        .info-link:hover {
            text-decoration: underline;
        }
        .email-preview {
            padding: 1.8rem;
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }
        .email-subject {
            background-color: rgba(255,255,255,0.03);
            border: 1px dashed var(--border-color);
            padding: 0.8rem 1rem;
            border-radius: 8px;
            font-weight: 500;
        }
        .subject-tag {
            color: var(--text-muted);
            font-size: 0.85rem;
            margin-right: 0.5rem;
        }
        .email-body {
            background-color: #0d121c;
            border: 1px solid var(--border-color);
            padding: 1.2rem;
            border-radius: 12px;
            white-space: pre-wrap;
            font-size: 0.95rem;
            font-family: 'Inter', sans-serif;
            color: #e2e8f0;
            overflow-y: auto;
            max-height: 280px;
        }
        .project-tags {
            display: flex;
            gap: 0.5rem;
            flex-wrap: wrap;
            margin-top: 0.5rem;
        }
        .project-tag {
            background-color: rgba(67, 97, 238, 0.15);
            border: 1px solid rgba(67, 97, 238, 0.3);
            color: #a5b4fc;
            padding: 0.2rem 0.5rem;
            border-radius: 6px;
            font-size: 0.75rem;
            font-weight: 500;
        }
        @media(max-width: 900px) {
            .draft-card {
                grid-template-columns: 1fr;
            }
            .company-info {
                border-right: none;
                border-bottom: 1px solid var(--border-color);
            }
        }
    </style>
</head>
<body>
    <header>
        <div>
            <h1>📧 Cold Outreach AI Draft Dashboard</h1>
            <p style="color: var(--text-muted); font-size: 0.95rem; margin-top: 0.2rem;">Ultra-Personalized dynamically-matched outreach drafts</p>
        </div>
        <div class="stats">Drafts Generated: """ + str(len(drafts)) + """</div>
    </header>
    <div class="container">
"""
    
    for d in drafts:
        proj_tags = "".join(f'<span class="project-tag">🛠️ {p}</span>' for p in d.get("projects_selected", []))
        
        html_content += f"""
        <div class="draft-card">
            <div class="company-info">
                <div class="company-name">{d['company_name']}</div>
                <span class="company-badge">{d['company_type']}</span>
                
                <div class="info-field">
                    <div class="info-label">Description</div>
                    <div class="info-value" style="font-size: 0.85rem; max-height: 120px; overflow-y: auto;">{d['company_desc']}</div>
                </div>
                
                <div class="info-field">
                    <div class="info-label">AI tags / Focus</div>
                    <div class="info-value" style="font-size: 0.85rem; color: #a5b4fc;">{d['company_tags']}</div>
                </div>
                
                <div class="info-field">
                    <div class="info-label">Outreach Channel</div>
                    <div class="info-value" style="font-size: 0.9rem; font-weight: 600; color: #2ec4b6;">📧 {d['email']}</div>
                </div>
                
                <div class="info-field">
                    <div class="info-label">Matched Projects</div>
                    <div class="project-tags">
                        {proj_tags}
                    </div>
                </div>
            </div>
            
            <div class="email-preview">
                <div class="email-subject">
                    <span class="subject-tag">Subject:</span>{d['subject']}
                </div>
                <div class="email-body">{d['body']}</div>
            </div>
        </div>
        """
        
    html_content += """
    </div>
</body>
</html>
"""
    
    with open("cold_mail_preview.html", "w", encoding="utf-8") as f:
        f.write(html_content)
    print(Fore.GREEN + Style.BRIGHT + "\n[HTML] Created gorgeous visual preview dashboard: cold_mail_preview.html")

# ─── Core Workflow Pipeline ──────────────────────────────────────────────────
def run_cold_mail_pipeline(limit=10):
    print(Fore.CYAN + Style.BRIGHT + "\n=== COLD MAIL OUTREACH AUTOMATION PIPELINE ===")
    
    profile = load_user_profile()
    
    # Extract API Keys from env (no secrets in profile.json)
    gemini_key = get_gemini_key() or (profile.get("api_keys", {}).get("gemini_api_key", ""))
    nim_key = get_nvidia_api_key() or (profile.get("api_keys", {}).get("nvidia_api_key", ""))
    
    # Detect best model key
    llm_source = None
    if gemini_key and "REPLACE" not in gemini_key and len(gemini_key) > 10:
        llm_source = "Gemini"
        print(Fore.GREEN + "  [OK] Using Gemini AI Engine for personalization.")
    elif nim_key and "REPLACE" not in nim_key and len(nim_key) > 10:
        llm_source = "NIM"
        print(Fore.GREEN + "  [OK] Using NVIDIA NIM (Nemotron 340B) for personalization.")
    else:
        print(Fore.RED + "[Error] No LLM API keys found! Set GEMINI_API_KEYS in .env")
        sys.exit(1)
            
    if not os.path.exists(EXCEL_FILE):
        print(Fore.RED + f"[Error] Scraped database '{EXCEL_FILE}' not found! Run scraper first.")
        sys.exit(1)
        
    # Read the excel sheets using pandas
    try:
        df = pd.read_excel(EXCEL_FILE, sheet_name="🏢 All Companies", header=2)
    except Exception as e:
        print(Fore.RED + f"[Error] Failed to read Excel database: {e}")
        sys.exit(1)
        
    # Filtering companies that have email addresses
    companies_with_email = df[df["Email (if found)"].notna() & (df["Email (if found)"].str.strip() != "")]
    
    total_emails_found = len(companies_with_email)
    print(Fore.CYAN + f"  Found {total_emails_found} companies with email addresses out of {len(df)} total.")
    
    if total_emails_found == 0:
        print(Fore.YELLOW + "  [INFO] No companies have email addresses populated yet. Generating drafts for the top 5 startups for demonstration...")
        # Take first 5 startups
        target_list = df[df["Type"].str.lower().str.contains("startup", na=False)].head(5).to_dict(orient="records")
        for c in target_list:
            c["Email (if found)"] = "outreach@demo-startup.ai"
    else:
        # Take up to the specified limit
        target_list = companies_with_email.head(limit).to_dict(orient="records")
        
    print(Fore.CYAN + f"  Preparing dynamic cold mail drafts for {len(target_list)} companies...\n")
    
    drafts = []
    success_count = 0
    fail_count = 0
    
    settings = profile["email_settings"]
    dry_run = settings.get("dry_run", True)
    
    if not dry_run:
        print(Fore.RED + Style.BRIGHT + "  ⚠️  DRY RUN IS DISABLED! EMAILS WILL BE ACTIVELY SENT!  ⚠️\n")
        time.sleep(3) # safe buffer
        
    for idx, company in enumerate(target_list, 1):
        c_name = company["Company Name"]
        c_email = company.get("Email (if found)", "")
        c_type = company.get("Type", "Startup")
        
        print(Fore.WHITE + f"[{idx}/{len(target_list)}] Personalizing for {Fore.CYAN}{c_name}{Fore.WHITE} ({c_type})...")
        
        # 1. Resolve founder name
        founder_name = get_founder_name(c_name, nim_key=nim_key)
        
        # 2. Dynamic matching and generation
        mail_data = None
        if llm_source == "Gemini":
            mail_data = generate_mail_gemini(profile, company, founder_name)
        else:
            mail_data = generate_mail_nim(profile, company, founder_name, nim_key)
            
        if not mail_data:
            print(Fore.RED + f"  [-] Failed to personalize email for {c_name}. Skipping.")
            fail_count += 1
            continue
            
        # Cross-validation & Sanitization Layer
        mail_data = validate_and_sanitize_email(mail_data, profile)
            
        subject = mail_data.get("subject")
        body = mail_data.get("body")
        selected_projects = mail_data.get("selected_projects", [])
        
        # Save draft details for preview
        draft_record = {
            "company_name": c_name,
            "company_type": c_type,
            "company_desc": company.get("Description", "AI Tech Startup"),
            "company_tags": company.get("AI Domain / Tags", ""),
            "email": c_email,
            "projects_selected": selected_projects,
            "subject": subject,
            "body": body
        }
        drafts.append(draft_record)
        
        print(Fore.GREEN + f"  [+] Matched: {', '.join(selected_projects)}")
        print(Fore.GREEN + f"  [+] Subject: {subject}")
        
        # 2. Email sending
        date_str = datetime.now().strftime("%d-%b-%Y")
        if not dry_run:
            print(Fore.YELLOW + f"  [~] Sending outreach email to {c_email}...")
            sent_ok, msg_or_err = send_email(profile, c_email, subject, body)
            
            if sent_ok:
                print(Fore.GREEN + Style.BRIGHT + f"  [SUCCESS] Email sent successfully!")
                update_excel_status(c_name, date_str, "Sent", f"Sent: {subject}")
                success_count += 1
            else:
                print(Fore.RED + f"  [FAILED] Send failed: {msg_or_err}")
                update_excel_status(c_name, date_str, f"Failed: {msg_or_err[:30]}", f"Err: {msg_or_err}")
                fail_count += 1
                
            # Random Human-like delay between sends to prevent anti-spam
            sleep_time = random.uniform(settings.get("delay_min", 30), settings.get("delay_max", 90))
            if idx < len(target_list):
                print(Fore.BLUE + f"  [Wait] Anti-spam delay: Sleeping for {sleep_time:.1f}s...")
                time.sleep(sleep_time)
        else:
            # Dry Run mode logs draft statuses to Excel as well
            update_excel_status(c_name, date_str, "Draft Ready", f"Draft Subject: {subject}")
            success_count += 1
            
    # Generate visual review panel
    if drafts:
        generate_html_preview(drafts)
        
    print(Fore.CYAN + Style.BRIGHT + "\n=== OUTREACH PIPELINE RUN COMPLETE ===")
    print(Fore.GREEN + f"  Drafts/Emails Processed: {success_count}")
    print(Fore.RED + f"  Failed Processes: {fail_count}")
    if dry_run:
        print(Fore.YELLOW + "  [NOTICE] System ran in DRY RUN mode. No emails were actually transmitted.")
        print(Fore.YELLOW + "  To send real emails, set 'dry_run' to false in 'user_profile.json'.")
    else:
        print(Fore.GREEN + "  [NOTICE] Real emails were sent to target recipients.")
    print(Fore.WHITE + "  Spreadsheet 'bangalore_ai_companies.xlsx' updated with outreach statuses.")
    print(Fore.CYAN + "=======================================")

if __name__ == "__main__":
    # Allow running with a limit flag
    limit = 10
    if len(sys.argv) > 1:
        try:
            limit = int(sys.argv[1])
        except ValueError:
            pass
    run_cold_mail_pipeline(limit=limit)
