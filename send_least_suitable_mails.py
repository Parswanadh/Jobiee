import os
import sys
import json
import time
import random
import re
import smtplib
import socket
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
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

# Set global socket timeout of 15 seconds to prevent indefinite network hangs in threads
socket.setdefaulttimeout(15)

init(autoreset=True)

PROFILE_FILE = "user_profile.json"
EXCEL_FILE = "bangalore_ai_companies_enriched.xlsx"

print_lock = threading.Lock()
def tprint(*args, **kwargs):
    with print_lock:
        try:
            print(*args, **kwargs)
        except UnicodeEncodeError:
            new_args = []
            for arg in args:
                if isinstance(arg, str):
                    # Strip non-ascii emoji characters for safe console printing
                    new_args.append(arg.encode('ascii', 'ignore').decode('ascii'))
                else:
                    new_args.append(arg)
            try:
                print(*new_args, **kwargs)
            except Exception:
                pass


def load_user_profile():
    if not os.path.exists(PROFILE_FILE):
        tprint(Fore.RED + f"[Error] Profile file '{PROFILE_FILE}' not found!")
        sys.exit(1)
    with open(PROFILE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

GEMINI_KEYS_POOL = [
    "AIzaSyDegwv4eF07XkrBeJiiVZWYZ6NS0ZV7Pnk", # Venkata parswanadh
    "AIzaSyBu4nmY9qjs6GxaV0Gx9dNhKEKqMDA_KlM", # balcha parshu
    "AIzaSyCsVEQQZQDCTtDpHwxualG0UqIIk1DJLfg", # king
    "AIzaSyCgdgMEHk51PFKQ2Qn_4yOQ_gO6LugTLTw", # orange parshu
    "AIzaSyBEsgRnihOCQmE8bxD_oUSa-2OAuXCg8Qw", # parshu replies
    "AIzaSyCFK8ILELiLPRrcAxrjtmwcaqjL4_Fy5p4", # thunder
    "AIzaSyBn_4twFoS-EDdkgpqYDybtpnJtzQ_z2lM"  # Venkata
]

def get_founder_name_thread(company_name, key, nim_key=None):
    """Query Gemini with a dedicated key, falling back to NIM if needed"""
    prompt = f"""You are an expert on the Indian startup ecosystem.
Who is the founder, co-founder, or prominent leader of the Bangalore AI startup '{company_name}'?
Provide ONLY their first name (e.g. 'Saurabh' for Ati Motors, 'Vivek' or 'Pratyush' for Sarvam AI, 'Raghu' for Yellow.ai).
If not highly confident of a specific person, return the company name followed by 'Team' (e.g. 'Ati Motors Team').
Do not output any other text, punctuation, or explanations. Just the name.

Name:"""
    try:
        client = genai.Client(api_key=key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        name = response.text.strip().replace(".", "").replace(",", "")
        if name and len(name) < 30 and "429" not in name and "RESOURCE_EXHAUSTED" not in name:
            return name
    except Exception:
        pass
            
    # Fallback to NIM Llama 3.3 70B if NIM key is available
    if nim_key and "REPLACE" not in nim_key and len(nim_key) > 10:
        try:
            client = OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=nim_key)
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

def generate_mail_gemini_thread(profile, company, founder_name, key):
    """Generate dynamic subject and body using Gemma-4-31b-it with a dedicated key"""
    prompt = compose_prompt(profile, company, founder_name)
    try:
        client = genai.Client(api_key=key)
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
        if "404" in err_str or "not found" in err_str:
            # Fallback to gemini-2.5-flash
            try:
                client = genai.Client(api_key=key)
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt
                )
                parsed = parse_llm_json_response(response.text.strip())
                if parsed: return parsed
            except Exception:
                pass
    return None

def validate_and_sanitize_email_thread(mail_data, profile, key):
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
            body = body.replace(link, "https://github.com/Parswanadh")
            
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

    try:
        client = genai.Client(api_key=key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=critic_prompt
        )
        parsed_critic = parse_llm_json_response(response.text.strip())
        if parsed_critic and parsed_critic.get("body"):
            body = parsed_critic.get("body")
            tprint(Fore.GREEN + f"    [Cross-Validation] Factual check completed for {mail_data.get('company_name', 'Company')}.")
    except Exception:
        pass
            
    # Perform a second regex whitelist pass on the output from the critic to ensure 100% compliance
    final_links = re.findall(r'https?://[a-zA-Z0-9./_#-]+', body)
    for link in final_links:
        clean_link = re.sub(r'[.,;:)\]\s]+$', '', link)
        if clean_link not in whitelist:
            body = body.replace(link, "https://github.com/Parswanadh")
            
    mail_data["body"] = body
    return mail_data

def compose_prompt(profile, company, founder_name):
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
1. Identify the 1 or 2 projects from the candidate's list that are the best fit (e.g. if the company is fintech or saas, match FastAPI web portals or local database caching).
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

def send_email(profile, recipient_email, subject, body):
    settings = profile["email_settings"]
    provider = settings.get("provider", "smtp").lower()
    sender_email = settings.get("sender_email")
    sender_name = settings.get("sender_name", profile["personal_info"]["full_name"])
    
    if settings.get("dry_run", True):
        return True, "Dry Run Mode"
        
    if not recipient_email or "@" not in recipient_email:
        return False, "Invalid recipient email"

    if provider in ("smtp", "gmail"):
        return send_via_smtp(settings, recipient_email, subject, body, sender_email, sender_name)
    elif provider == "resend":
        return send_via_resend(profile["api_keys"]["email_service_api_key"], recipient_email, subject, body, sender_email, sender_name)
    elif provider == "sendgrid":
        return send_via_sendgrid(profile["api_keys"]["email_service_api_key"], recipient_email, subject, body, sender_email, sender_name)
    else:
        return False, f"Unsupported provider: {provider}"

def send_via_smtp(settings, recipient, subject, body, sender_email, sender_name):
    try:
        smtp_server = settings.get("smtp_server", "smtp.gmail.com")
        smtp_port = int(settings.get("smtp_port", 587))
        username = settings.get("smtp_username", sender_email)
        password = settings.get("smtp_password")
        
        if not password:
            return False, "SMTP password missing"
            
        msg = MIMEMultipart()
        msg['From'] = f"{sender_name} <{sender_email}>"
        msg['To'] = recipient
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        # Split comma-separated emails for the SMTP envelope list
        recipients_list = [r.strip() for r in recipient.split(",") if r.strip()]
        
        server = smtplib.SMTP(smtp_server, smtp_port, timeout=15)
        server.starttls()
        server.login(username, password)
        server.sendmail(sender_email, recipients_list, msg.as_string())
        server.quit()
        return True, "Success via SMTP"
    except Exception as e:
        return False, f"SMTP Error: {str(e)}"


def send_via_resend(api_key, recipient, subject, body, sender_email, sender_name):
    if not api_key or "REPLACE" in api_key:
        return False, "Resend API key missing"
    url = "https://api.resend.com/emails"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"from": f"{sender_name} <{sender_email}>", "to": recipient, "subject": subject, "text": body}
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
        if resp.status_code in (200, 201, 202):
            return True, "Success via Resend"
        return False, f"Resend Error: {resp.text}"
    except Exception as e:
        return False, f"Resend Connection Error: {str(e)}"

def send_via_sendgrid(api_key, recipient, subject, body, sender_email, sender_name):
    if not api_key or "REPLACE" in api_key:
        return False, "SendGrid API key missing"
    url = "https://api.sendgrid.com/v3/mail/send"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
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
        return False, f"SendGrid Error: {resp.text}"
    except Exception as e:
        return False, f"SendGrid Connection Error: {str(e)}"

def update_excel_status_sequential(company_name, date_sent, status, notes):
    if not os.path.exists(EXCEL_FILE):
        return
    try:
        wb = openpyxl.load_workbook(EXCEL_FILE)
        for sheet_name in ["🏢 All Companies", "📧 Cold Mail Tracker"]:
            if sheet_name not in wb.sheetnames:
                continue
            ws = wb[sheet_name]
            col_map = {}
            for col in range(1, ws.max_column + 1):
                header = ws.cell(row=3 if sheet_name == "🏢 All Companies" else 2, column=col).value
                if header:
                    col_map[header] = col
            
            name_col = col_map.get("Company Name")
            status_col = col_map.get("Notes / Cold Mail Status") or col_map.get("Status")
            date_col = col_map.get("Date Sent")
            notes_col = col_map.get("Response / Notes")
            
            if not name_col:
                continue
                
            start_row = 4 if sheet_name == "🏢 All Companies" else 3
            for row in range(start_row, ws.max_row + 1):
                name_val = ws.cell(row=row, column=name_col).value
                if name_val and str(name_val).strip().lower() == company_name.strip().lower():
                    if status_col:
                        cell = ws.cell(row=row, column=status_col)
                        cell.value = status
                        if "Success" in status or "Sent" in status or "Draft Ready" in status:
                            cell.fill = PatternFill(start_color="d4edda", end_color="d4edda", fill_type="solid")
                            cell.font = Font(name="Segoe UI", bold=True, color="155724")
                        elif "Failed" in status:
                            cell.fill = PatternFill(start_color="f8d7da", end_color="f8d7da", fill_type="solid")
                            cell.font = Font(name="Segoe UI", bold=True, color="721c24")
                    if date_col:
                        ws.cell(row=row, column=date_col, value=date_sent)
                    if notes_col and notes:
                        ws.cell(row=row, column=notes_col, value=notes)
        wb.save(EXCEL_FILE)
    except Exception as e:
        tprint(Fore.RED + f"  [Spreadsheet Update Error] Failed to update Excel for {company_name}: {e}")

def generate_html_preview(drafts):
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Least Suitable Outreach AI Draft Preview Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&family=Inter:wght@300;400;500;600&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-dark: #0a0e17;
            --bg-card: #131a26;
            --accent-blue: #ff5e62;
            --accent-purple: #ff9966;
            --text-main: #f0f4ff;
            --text-muted: #8fa0c4;
            --border-color: #243249;
            --status-green: #e63946;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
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
            background: linear-gradient(135deg, #ff5e62, #ff9966, #ff7e5f);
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
            color: #ff9966;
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
        .info-field { margin-bottom: 1rem; }
        .info-label {
            font-size: 0.8rem;
            text-transform: uppercase;
            color: var(--text-muted);
            letter-spacing: 0.5px;
            margin-bottom: 0.2rem;
        }
        .info-value { font-size: 0.95rem; color: var(--text-main); }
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
        .subject-tag { color: var(--text-muted); font-size: 0.85rem; margin-right: 0.5rem; }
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
        .project-tags { display: flex; gap: 0.5rem; flex-wrap: wrap; margin-top: 0.5rem; }
        .project-tag {
            background-color: rgba(255, 94, 98, 0.15);
            border: 1px solid rgba(255, 94, 98, 0.3);
            color: #fbcfe8;
            padding: 0.2rem 0.5rem;
            border-radius: 6px;
            font-size: 0.75rem;
            font-weight: 500;
        }
        @media(max-width: 900px) {
            .draft-card { grid-template-columns: 1fr; }
            .company-info { border-right: none; border-bottom: 1px solid var(--border-color); }
        }
    </style>
</head>
<body>
    <header>
        <div>
            <h1>📧 Least Suitable Cold Outreach Draft Dashboard</h1>
            <p style="color: var(--text-muted); font-size: 0.95rem; margin-top: 0.2rem;">Cold outreach drafts targeting the top 40 lowest suitability matches</p>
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
                    <div class="info-label">Mismatch Score</div>
                    <div class="info-value" style="font-size: 0.85rem; color: #f87171; font-weight: 600;">Suitability Score: {d.get('suitability_score', 0)}</div>
                </div>
                
                <div class="info-field">
                    <div class="info-label">Outreach Channel</div>
                    <div class="info-value" style="font-size: 0.9rem; font-weight: 600; color: #ff9966;">📧 {d['email']}</div>
                </div>
                
                <div class="info-field">
                    <div class="info-label font-bold text-red-400">Mismatch Reason</div>
                    <div class="info-value" style="font-size: 0.85rem; color: #ffccd5;">{d.get('mismatch_reason')}</div>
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
    with open("least_suitable_preview.html", "w", encoding="utf-8") as f:
        f.write(html_content)
    tprint(Fore.GREEN + Style.BRIGHT + "\n[HTML] Generated gorgeous visual preview dashboard: least_suitable_preview.html")

def process_company_job(company, index, nim_key, llm_source, profile, key):
    c_name = company["Company Name"]
    c_type = company["Type"]
    
    tprint(Fore.WHITE + f"[Thread Pool] [{index}/40] Personalizing: {Fore.YELLOW}{c_name}{Fore.WHITE} using key {key[:6]}...")
    
    # 1. Resolve founder name
    founder_name = get_founder_name_thread(c_name, key, nim_key=nim_key)
    
    # 2. Personalize
    mail_data = generate_mail_gemini_thread(profile, company, founder_name, key)
    if not mail_data and nim_key:
        mail_data = generate_mail_nim(profile, company, founder_name, nim_key)
        
    if not mail_data:
        tprint(Fore.RED + f"    [-] Failed to personalize: {c_name}")
        return None
        
    # 3. Dynamic fact check & sanitization
    mail_data["company_name"] = c_name
    mail_data = validate_and_sanitize_email_thread(mail_data, profile, key)
    
    subject = mail_data.get("subject")
    body = mail_data.get("body")
    selected_projects = mail_data.get("selected_projects", [])
    
    return {
        "company_name": c_name,
        "company_type": c_type,
        "company_desc": company.get("Description", "Mismatched Startup"),
        "company_tags": company.get("AI Domain / Tags", ""),
        "email": company["Email (if found)"],
        "projects_selected": selected_projects,
        "subject": subject,
        "body": body,
        "suitability_score": company["suitability_score"],
        "mismatch_reason": company["mismatch_reason"]
    }

def run_least_suitable_pipeline():
    tprint(Fore.CYAN + Style.BRIGHT + "=== STARTING HIGH-SPEED PARALLEL LEAST SUITABLE OUTREACH ===")
    profile = load_user_profile()
    
    # Check LLM Keys
    gemini_key = profile["api_keys"].get("gemini_api_key")
    nim_key = profile["api_keys"].get("nvidia_api_key")
    
    llm_source = "Gemini" if gemini_key else "NIM"
    
    if not os.path.exists(EXCEL_FILE):
        tprint(Fore.RED + f"[Error] Scraped database '{EXCEL_FILE}' not found!")
        sys.exit(1)
        
    # Load and clean database
    df = pd.read_excel(EXCEL_FILE, sheet_name="🏢 All Companies", skiprows=2)
    df.columns = [c.strip() for c in df.columns]
    
    df['Company Name'] = df['Company Name'].fillna("").astype(str)
    df['Type'] = df['Type'].fillna("").astype(str)
    df['Description'] = df['Description'].fillna("").astype(str)
    df['AI Domain / Tags'] = df['AI Domain / Tags'].fillna("").astype(str)
    
    hardware_keywords = ['rtl', 'verilog', 'fpga', 'hardware', 'chip', 'silicon', 'semiconductor', 'robotics', 'edge ai', 'embedded', 'sensor', 'co-design', 'processor', 'asic']
    agent_keywords = ['generative ai', 'agent', 'langgraph', 'state machine', 'foundational model', 'nlp', 'conversational', 'llm', 'rag', 'vector db', 'indic', 'speech-to-text', 'whisper']

    edtech_keywords = ['edtech', 'learning', 'tutoring', 'education', 'school', 'academy', 'course', 'curriculum', 'classroom', 'student assessment']
    sales_saas_keywords = ['hr tech', 'crm', 'marketing automation', 'loyalty', 'sales enablement', 'salon', 'spa', 'billing', 'staffing', 'outsourcing', 'recruiting', 'customer loyalty', 'payroll', 'hiring', 'talent management']
    consultancy_keywords = ['services', 'consulting', 'outsourced', 'outsourced analytics', 'agency', 'system integrator', 'it services', 'staff augmentation']
    fintech_keywords = ['tax filing', 'payment gateway', 'credit card', 'insurance', 'wealth management', 'trading', 'lending', 'credit scoring', 'banking', 'fintech', 'mutual fund', 'taxation']
    ecommerce_keywords = ['e-commerce', 'delivery', 'logistics', 'grocery', 'marketplace', 'cab', 'ride-sharing', 'food delivery']

    scored_list = []
    for idx, row in df.iterrows():
        name = row['Company Name']
        c_type = row['Type']
        desc = row['Description']
        tags = row['AI Domain / Tags']
        
        if not name or name.strip() == "" or "Use the 'Notes" in name or "Company Name" in name:
            continue
        if "community" in c_type.lower() or "ecosystem" in desc.lower() or "networking" in tags.lower():
            continue

        score = 50.0
        mismatch_reasons = []
        
        hw_match = any(kw in desc.lower() or kw in tags.lower() or kw in c_type.lower() for kw in hardware_keywords)
        if hw_match: score += 25
        
        agent_match = any(kw in desc.lower() or kw in tags.lower() or kw in c_type.lower() for kw in agent_keywords)
        if agent_match: score += 15
        
        if any(kw in desc.lower() or kw in tags.lower() or kw in c_type.lower() for kw in edtech_keywords):
            score -= 25
            mismatch_reasons.append("EdTech")
        if any(kw in desc.lower() or kw in tags.lower() or kw in c_type.lower() for kw in sales_saas_keywords):
            score -= 20
            mismatch_reasons.append("Enterprise SaaS")
        if any(kw in desc.lower() or kw in tags.lower() or kw in c_type.lower() for kw in consultancy_keywords):
            score -= 20
            mismatch_reasons.append("Consultancy/Services")
        if any(kw in desc.lower() or kw in tags.lower() or kw in c_type.lower() for kw in fintech_keywords):
            score -= 15
            mismatch_reasons.append("Fintech Platform")
        if any(kw in desc.lower() or kw in tags.lower() or kw in c_type.lower() for kw in ecommerce_keywords):
            score -= 15
            mismatch_reasons.append("E-Commerce/Logistics")
            
        if c_type.lower() in ['edtech', 'ed tech']: score -= 10
        elif c_type.lower() in ['ai services', 'services', 'agency']: score -= 15
        elif c_type.lower() in ['fintech', 'finance']: score -= 5
        
        if not hw_match and not agent_match:
            score -= 10
            mismatch_reasons.append("General Tech Mismatch")
            
        reason_str = " & ".join(mismatch_reasons) if mismatch_reasons else "Low Technical Crossover"
        
        scored_list.append({
            "record": row.to_dict(),
            "score": score,
            "mismatch_reason": reason_str
        })
        
    scored_list.sort(key=lambda x: x["score"])
    top_40 = scored_list[:40]
    
    target_companies = []
    
    # Check current tracking sheet statuses to prevent duplicate sends
    CRM_STATUS_MAP = {}
    if os.path.exists(EXCEL_FILE):
        try:
            tracker_df = pd.read_excel(EXCEL_FILE, sheet_name="📧 Cold Mail Tracker", skiprows=1)
            tracker_df.columns = [c.strip() for c in tracker_df.columns]
            for _, r in tracker_df.iterrows():
                name_val = str(r.get("Company Name", "")).strip().lower()
                status_val = str(r.get("Status", "")).strip().lower()
                if name_val and status_val:
                    CRM_STATUS_MAP[name_val] = status_val
        except Exception:
            pass

    for item in top_40:
        c_data = item["record"]
        c_data["suitability_score"] = item["score"]
        c_data["mismatch_reason"] = item["mismatch_reason"]
        
        name_key = str(c_data["Company Name"]).strip().lower()
        current_status = CRM_STATUS_MAP.get(name_key, "")
        
        # Skip if already successfully sent or succeeded in previous attempts
        if current_status in ["sent", "success"]:
            tprint(Fore.GREEN + f"  [SKIP] {c_data['Company Name']} already successfully sent in previous run.")
            continue
            
        email = c_data.get("Email (if found)", "")
        if not pd.notna(email) or str(email).strip() == "":
            c_data["Email (if found)"] = "outreach@mismatched-demo.ai"
        target_companies.append(c_data)
        
    if not target_companies:
        tprint(Fore.GREEN + Style.BRIGHT + "\n[OK] All verified companies in the top 40 have already been emailed successfully! Exiting.")
        return
            
    tprint(Fore.CYAN + f"Personalizing remaining {len(target_companies)} pending/failed companies concurrently using {len(GEMINI_KEYS_POOL)} keys in ThreadPool...")

    
    settings = profile["email_settings"]
    dry_run = settings.get("dry_run", True)
    
    drafts = []
    
    # Run in parallel using thread executor
    with ThreadPoolExecutor(max_workers=7) as executor:
        futures = []
        for i, company in enumerate(target_companies, 1):
            key = GEMINI_KEYS_POOL[(i - 1) % len(GEMINI_KEYS_POOL)]
            futures.append(executor.submit(process_company_job, company, i, nim_key, llm_source, profile, key))
            
        for future in as_completed(futures):
            res = future.result()
            if res:
                drafts.append(res)
                
    # Update Excel sequential in main thread (thread-safe CRM update) and SEND them live if dry_run is False
    tprint(Fore.CYAN + "\nThread pool finished. Updating Excel status tracking sheet and executing outreach...")
    date_str = datetime.now().strftime("%d-%b-%Y")
    
    if not dry_run:
        tprint(Fore.RED + Style.BRIGHT + "\n  [WARNING] DRY RUN IS DISABLED! LIVE EMAILS WILL BE ACTIVELY SENT! [WARNING]\n")
        time.sleep(3) # Safe buffer
        
    success_count = 0
    fail_count = 0
    skipped_count = 0
    
    for idx, d in enumerate(drafts, 1):
        c_email = d["email"]
        c_name = d["company_name"]
        
        # Check if email is a placeholder demo email
        if not c_email or "@mismatched-demo.ai" in c_email or c_email.strip() == "":
            tprint(Fore.YELLOW + f"  [-] Skipping {c_name}: No active contact email found (demo placeholder).")
            update_excel_status_sequential(c_name, date_str, "Skipped", "No active email found (demo placeholder)")
            skipped_count += 1
            continue
            
        if not dry_run:
            tprint(Fore.YELLOW + f"\n[{idx}/{len(drafts)}] Sending live outreach email to {c_name} ({c_email})...")
            sent_ok, msg_or_err = send_email(profile, c_email, d["subject"], d["body"])
            
            if sent_ok:
                tprint(Fore.GREEN + Style.BRIGHT + f"  [SUCCESS] Email sent successfully to {c_name}!")
                update_excel_status_sequential(c_name, date_str, "Sent", f"Sent: {d['subject']}")
                success_count += 1
            else:
                tprint(Fore.RED + f"  [FAILED] Send failed for {c_name}: {msg_or_err}")
                update_excel_status_sequential(c_name, date_str, f"Failed: {msg_or_err[:30]}", f"Err: {msg_or_err}")
                fail_count += 1
                
            # Anti-spam delay between live sends (using a safe 6 to 12s sleep to make it efficient)
            if idx < len(drafts):
                sleep_time = random.uniform(6, 12)
                tprint(Fore.BLUE + f"  [Wait] Anti-spam delay: Sleeping for {sleep_time:.1f}s...")
                time.sleep(sleep_time)
        else:
            # Dry Run mode
            update_excel_status_sequential(c_name, date_str, "Draft Ready", f"Draft Subject: {d['subject']}")
            success_count += 1
            
    if drafts:
        generate_html_preview(drafts)
        
    tprint(Fore.CYAN + Style.BRIGHT + "\n=== LEAST SUITABLE PARALLEL OUTREACH PIPELINE COMPLETED ===")
    tprint(Fore.GREEN + f"  Outreach Processing Summary:")
    tprint(Fore.GREEN + f"    - Successful sends/drafts: {success_count}")
    tprint(Fore.RED + f"    - Failed sends: {fail_count}")
    tprint(Fore.YELLOW + f"    - Skipped (No email): {skipped_count}")
    if dry_run:
        tprint(Fore.YELLOW + "  [NOTICE] Pipeline ran in DRY RUN mode. No emails were actually transmitted.")
    else:
        tprint(Fore.GREEN + "  [NOTICE] Live emails were successfully transmitted to verified addresses.")
 
if __name__ == "__main__":
    run_least_suitable_pipeline()
