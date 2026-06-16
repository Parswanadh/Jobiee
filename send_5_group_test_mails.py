"""
Polished test script to resolve real founder names, match projects, 
and send exactly 5 highly customized, placeholder-free test cold emails 
(one for each of the 5 strategic groups) directly to the user's email 
(venkataparswanadh@gmail.com) for evaluation.
"""

import os
import sys
import json
import time
import re
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from google import genai
from colorama import Fore, Style, init
from env_loader import get_smtp_password
from shared.exceptions import ScraperError

init(autoreset=True)

PROFILE_FILE = "user_profile.json"

# Exactly 5 target companies representing the 5 strategic groups
TEST_COMPANIES = [
    {
        "Group": "Group 1: Silicon Architecture & Edge Compute",
        "Company Name": "NVIDIA Bangalore",
        "Type": "MNC Semiconductors & GPU Compute",
        "Description": "Develops GPU-accelerated AI, high-performance CUDA computing architectures, custom ASICs, and hardware platforms for generative AI scaling.",
        "AI Domain / Tags": "ASIC Design, GPU Compute, CUDA, RTL verification, Digital circuits",
        "Website": "https://www.nvidia.com",
        "Target Role": "ASIC Design & GPU Architecture Intern",
        "Default Recipient": "NVIDIA Bangalore Team"
    },
    {
        "Group": "Group 2: Foundational AI Research & LLM Optimization",
        "Company Name": "Sarvam AI",
        "Type": "GenAI foundational startup",
        "Description": "Building foundational generative AI models for India, Indic NLP language processors, high-performance training, and custom lightweight model distillation.",
        "AI Domain / Tags": "Generative AI, Foundational LLMs, Indic NLP, Model Distillation, Deep Learning",
        "Website": "https://www.sarvam.ai",
        "Target Role": "AI/ML Model Architecture & NLP Research Intern",
        "Default Recipient": "Vivek"
    },
    {
        "Group": "Group 3: Robotics, Autonomous Systems & Drone CV",
        "Company Name": "ideaForge",
        "Type": "Unmanned Aerial Systems (UAS)",
        "Description": "Leading drone manufacturer in India, building autonomous aerial navigation, real-time drone computer vision, and embedded edge electronics.",
        "AI Domain / Tags": "Drones, Robotics, Embedded Systems, Computer Vision, YOLO",
        "Website": "https://www.ideaforge.co.in",
        "Target Role": "Embedded Systems & UAV Computer Vision Intern",
        "Default Recipient": "Ankit"
    },
    {
        "Group": "Group 4: Stateful Agentic Systems & Enterprise Software",
        "Company Name": "Yellow.ai",
        "Type": "Enterprise Conversational AI Unicorn",
        "Description": "Enterprise conversational agent platforms, orchestrating multi-agent state machines, LangGraph architectures, and large-scale NLP support.",
        "AI Domain / Tags": "AI Agents, LangGraph, Conversational AI, NLP, Vector DBs",
        "Website": "https://yellow.ai",
        "Target Role": "AI Agents & LangGraph Systems Intern",
        "Default Recipient": "Raghu"
    },
    {
        "Group": "Group 5: Industrial AI & Anomaly Detection",
        "Company Name": "Detect Technologies",
        "Type": "Industrial AI & Computer Vision",
        "Description": "Industrial predictive maintenance, sensor telemetry analytics, time-series anomaly detection, and CV monitoring for heavy industrial environments.",
        "AI Domain / Tags": "Predictive Maintenance, Anomaly Detection, LSTM, Computer Vision",
        "Website": "https://www.detect.com",
        "Target Role": "Industrial AI & Predictive Analytics Intern",
        "Default Recipient": "Daniel"
    }
]

def load_user_profile():
    with open(PROFILE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def get_founder_name(company_name, default_rec, gemini_key):
    """Query Gemini to resolve the actual founder/co-founder first name for the startup"""
    client = genai.Client(api_key=gemini_key)
    prompt = f"""You are an expert on the Indian startup ecosystem.
Who is the founder, co-founder, or prominent leader of the Bangalore AI startup or hardware office '{company_name}'?
Provide ONLY their first name (e.g. 'Saurabh' for Ati Motors, 'Vivek' or 'Pratyush' for Sarvam AI, 'Raghu' for Yellow.ai, 'Ankit' for ideaForge, 'Daniel' for Detect Technologies, 'Vishal' for NVIDIA).
If not highly confident of a specific person's name or if it is a major MNC like NVIDIA, return the company name followed by 'Team' (e.g. 'NVIDIA Bangalore Team' or '{company_name} Team').
Do not output any other text, punctuation, or explanations. Just the name.

Name:"""
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        name = response.text.strip().replace(".", "").replace(",", "")
        if name and len(name) < 30:
            return name
        return default_rec
    except Exception:
        return default_rec

def generate_mail_gemini(profile, company, founder_name, gemini_key):
    """Personalize email with Gemini gemini-2.5-flash using resolved founder name"""
    client = genai.Client(api_key=gemini_key)
    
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
            projects_str += "  Impact/Achievements:\n"
            for b in p["impact"]:
                projects_str += f"    - {b}\n"

    prompt = f"""You are a deeply passionate, enthusiastic 2nd-year B.Tech student applying for technical internships.
Your task is to write a highly tailored, engaging cold email and subject line from the candidate to the company listed below.

CANDIDATE INFORMATION:
- Name: {profile['personal_info']['full_name']}
- Education: {profile['personal_info']['degree']} in {profile['personal_info']['specialization']} at {profile['personal_info']['college']} (CGPA: {profile['personal_info']['gpa']}, Graduating: {profile['personal_info']['graduation_year']})
- Target Role: {company['Target Role']}
- Main Skills: {', '.join(profile['skills']['languages'] + profile['skills']['frameworks'] + profile['skills']['concepts'])}
- Contact Details: Email: {profile['personal_info']['email']}, Phone: {profile['personal_info']['phone']}

CANDIDATE'S ADVANCED PROJECTS:
{projects_str}

TARGET COMPANY DETAILS:
- Company Name: {company['Company Name']}
- Type: {company['Type']}
- Description: {company['Description']}
- AI Tags/Domain: {company['AI Domain / Tags']}
- Website: {company['Website']}
- Addressed Recipient: {founder_name}

INSTRUCTIONS:
1. Identify which 1 or 2 projects from the candidate's list are the ABSOLUTE best technical fit for this specific company and target role.
2. Write a highly tailored, engaging subject line. Keep it under 8 words. Mention the target role and a brief connection to the company.
3. Write a short, technically competent, polite, and requesting cold email that reflects the genuine excitement, eagerness, and passion of an ambitious B.Tech student who is fascinated by their technical work.
4. Greet the recipient by their resolved name: {founder_name}. E.g. 'Hi {founder_name},' or 'Dear {founder_name},'. Never use placeholders like '[Name]' or '[Founder]'. If founder_name contains "Team", greet them as "Dear {founder_name},".
5. DO NOT use generic corporate boilerplate ("I hope this email finds you well", "As a passionate student...", "value addition", "cutting edge").
6. Sound like an eager student expert. Refer specifically to what the company does and connect it to the selected project's mechanics (e.g. mention ternary MACs, RTL Page tables, LangGraph state management, Hebbian memory matrices, mutation testing). Show, don't tell!
7. CRITICAL: If you talk about a project in the email, you MUST explicitly include its live/deployed website link (e.g. `https://autogit-pgi.vercel.app` for Auto-Git, or `https://bitbybit-red.vercel.app` for BitByBit, or `https://kalanjali.roviks.com` for Kalanjali, or custom project GitHub links like `https://github.com/Parswanadh/bdh-model`) directly inside the email body text. Do not omit the project's link if you talk about it. Always prefix link with https://.
8. CRITICAL: Always append the candidate's professional contact details at the end of the email: Name, Phone, Email, GitHub ({profile['personal_info']['github_url']}), LinkedIn ({profile['personal_info']['linkedin_url']}), and Portfolio ({profile['personal_info']['portfolio_url']}).
9. Keep the email body strictly under 150 words.
10. Include a clear call to action (e.g. asking if they are taking interns this season, or if they have 5 minutes for a quick chat).

Return your response in a STRICT JSON format. Do NOT wrap in markdown block. The JSON must contain exactly three keys:
- "selected_projects": A list of strings of the title(s) of the projects you matched.
- "subject": The email subject line.
- "body": The personalized email body text (use '\\n' for line breaks).

JSON:"""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        text = response.text.strip()
        text = re.sub(r"```(?:json)?\s*", "", text)
        text = re.sub(r"```", "", text).strip()
        data = json.loads(text)
        return data
    except Exception as e:
        print(Fore.RED + f"  [Gemini Error] {e}")
        return None

def send_email_via_smtp(settings, recipient, group_name, company_name, subject, body, matched):
    """Sends email using native SMTP"""
    try:
        smtp_server = settings.get("smtp_server", "smtp.gmail.com")
        smtp_port = int(settings.get("smtp_port", 587))
        username = settings.get("smtp_username")
        password = settings.get("smtp_password") or get_smtp_password()
        sender_email = settings.get("sender_email")
        sender_name = settings.get("sender_name")
        
        msg = MIMEMultipart()
        msg['From'] = f"{sender_name} <{sender_email}>"
        msg['To'] = recipient
        msg['Subject'] = f"[{group_name}] Test Cold Outreach: {company_name}"
        
        # Prepend a header so the user knows which role this test was generated for
        full_body = (
            f"==================================================\n"
            f"📢 STRATEGIC GROUP: {group_name}\n"
            f"🏢 TARGET COMPANY: {company_name}\n"
            f"📋 MATCHED PROJECTS: {', '.join(matched)}\n"
            f"==================================================\n\n"
            f"{body}"
        )
        
        msg.attach(MIMEText(full_body, 'plain', 'utf-8'))
        
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(username, password)
        server.sendmail(sender_email, recipient, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print(Fore.RED + f"  [SMTP Error] Failed to send: {e}")
        return False

def run_test_pipeline():
    print(Fore.CYAN + Style.BRIGHT + "\n=== LAUNCHING TOP-TIER 5-GROUP COLD MAIL TEST SENDER ===")
    profile = load_user_profile()
    gemini_key = profile["api_keys"].get("gemini_api_key")
    recipient = "venkataparswanadh@gmail.com"
    
    if not gemini_key or "AIza" not in gemini_key:
        raise ScraperError("[Error] No valid Gemini API Key found in user_profile.json.")
        
    print(Fore.CYAN + f"Sending exactly 5 high-quality test cold emails to {recipient}...\n")
    
    output_file = "group_test_generated_emails.txt"
    out_data = ""
    
    for idx, company in enumerate(TEST_COMPANIES, 1):
        group_name = company["Group"]
        c_name = company["Company Name"]
        role = company["Target Role"]
        default_rec = company["Default Recipient"]
        
        print(Fore.WHITE + f"\n[{idx}/5] {Fore.YELLOW}{group_name}{Fore.WHITE}")
        print(Fore.WHITE + f"    Resolving founder name for {Fore.CYAN}{c_name}{Fore.WHITE}...")
        
        # Resolve real founder/co-founder name
        founder_name = get_founder_name(c_name, default_rec, gemini_key)
        print(Fore.GREEN + f"    [FOUNDER] Resolved to: {founder_name}")
        
        print(Fore.WHITE + f"    [~] Personalizing email for role: {Fore.BLUE}{role}{Fore.WHITE}...")
        
        # Generate personalized email
        mail_data = generate_mail_gemini(profile, company, founder_name, gemini_key)
        
        if not mail_data:
            print(Fore.RED + "    [-] Personalization failed. Skipping.")
            continue
            
        subject = mail_data.get("subject")
        body = mail_data.get("body")
        matched = mail_data.get("selected_projects", [])
        
        print(Fore.GREEN + f"    [+] AI Matched Projects: {', '.join(matched)}")
        print(Fore.GREEN + f"    [+] Subject: {subject}")
        
        # Capture for inspection
        out_data += f"====================================\n"
        out_data += f"GROUP: {group_name}\n"
        out_data += f"COMPANY: {c_name}\n"
        out_data += f"Target Role: {role}\n"
        out_data += f"Addressed to: {founder_name}\n"
        out_data += f"Matched Projects: {', '.join(matched)}\n"
        out_data += f"Subject: {subject}\n"
        out_data += f"Body:\n{body}\n"
        out_data += f"====================================\n\n"
        
        # Send email
        print(Fore.WHITE + f"    [~] Dispatching test email to {recipient}...")
        success = send_email_via_smtp(profile["email_settings"], recipient, group_name, c_name, subject, body, matched)
        if success:
            print(Fore.GREEN + Style.BRIGHT + "    [SUCCESS] Email sent successfully!")
        else:
            print(Fore.RED + "    [FAILED] Failed to send email.")
            
        # Small delay between runs to avoid prompt congestion
        if idx < 5:
            time.sleep(2)
            
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(out_data)
        
    print(Fore.CYAN + Style.BRIGHT + "\n=== PIPELINE COMPLETED ===")
    print(Fore.GREEN + f"Dispatched 5 top-of-the-line group test emails directly to {recipient}!")
    print(Fore.GREEN + f"Drafts saved locally to {output_file} for inspection.")

if __name__ == "__main__":
    run_test_pipeline()
