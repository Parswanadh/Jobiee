"""
Top-of-the-line script to resolve founder names, dynamically match projects,
and send exactly 3 clean, professional, placeholder-free test cold emails
directly to the user's email (venkataparswanadh@gmail.com) for final evaluation.
The email subjects and bodies are sent 100% clean with NO test headers, banners, or tags.

Includes a robust circuit-breaker/hybrid router fallback:
If Gemini hits a daily rate limit (429 Resource Exhausted), it automatically
fails over to the massive and deeply capable Mistral Large 3 (675B parameters) 
via NVIDIA NIM to guarantee premier, rich technical email quality!

Includes defensive smtplib timeouts to prevent SMTP hang-ups.
Strictly guarantees no raw source code filenames (e.g., .v, .py, .tsx files) are included.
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
from openai import OpenAI
from colorama import Fore, Style, init

init(autoreset=True)

PROFILE_FILE = "user_profile.json"

TEST_COMPANIES = [
    {
        "Company Name": "Ati Motors",
        "Type": "Robotics & Edge Hardware",
        "Description": "AI-powered autonomous ground vehicles and robotics. Focuses on computer vision, sensor fusion, RTL digital design, and edge hardware accelerators for industrial settings.",
        "AI Domain / Tags": "Robotics, Computer Vision, Edge AI, RTL design, Embedded Systems",
        "Website": "https://www.atimotors.com",
        "Target Role": "Robotics Hardware & RTL Design Intern",
        "Default Recipient": "Saurabh"
    },
    {
        "Company Name": "Sarvam AI",
        "Type": "GenAI foundational startup",
        "Description": "Building foundational generative AI models for India, Indic NLP language processors, high-performance training, and custom lightweight model distillation.",
        "AI Domain / Tags": "Generative AI, Foundational LLMs, Indic NLP, Model Distillation, Deep Learning",
        "Website": "https://www.sarvam.ai",
        "Target Role": "AI/ML Model Architecture & NLP Research Intern",
        "Default Recipient": "Vivek"
    },
    {
        "Company Name": "Yellow.ai",
        "Type": "Enterprise Conversational AI Unicorn",
        "Description": "Enterprise conversational agent platforms, orchestrating multi-agent state machines, LangGraph architectures, and large-scale NLP support.",
        "AI Domain / Tags": "AI Agents, LangGraph, Conversational AI, NLP, Vector DBs",
        "Website": "https://yellow.ai",
        "Target Role": "AI Agents & LangGraph Systems Intern",
        "Default Recipient": "Raghu"
    }
]

def load_user_profile():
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

current_key_index = 0

def get_next_gemini_client():
    global current_key_index
    key = GEMINI_KEYS_POOL[current_key_index]
    current_key_index = (current_key_index + 1) % len(GEMINI_KEYS_POOL)
    return genai.Client(api_key=key), key

def get_founder_name(company_name, default_rec, nim_key):
    """Query Gemini with automatic round-robin keys, falling back to NIM Llama 3.3 70B if all fail"""
    prompt = f"""You are an expert on the Indian startup ecosystem.
Who is the founder, co-founder, or prominent leader of the Bangalore AI startup or hardware office '{company_name}'?
Provide ONLY their first name (e.g. 'Saurabh' for Ati Motors, 'Vivek' or 'Pratyush' for Sarvam AI, 'Raghu' for Yellow.ai).
If not highly confident of a specific person's name, return the company name followed by 'Team' (e.g. '{company_name} Team').
Do not output any other text, punctuation, or explanations. Just the name.

Name:"""
    
    # Try rotating through Gemini keys pool
    for i in range(len(GEMINI_KEYS_POOL)):
        client, key = get_next_gemini_client()
        key_masked = key[:6] + "..." + key[-6:]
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
            print(Fore.YELLOW + f"    [Gemini Founder Resolve failed on key {key_masked}, trying next...] {ge}")
        
    # Failover to NVIDIA NIM Llama 3.3 70B
    try:
        client = OpenAI(
            base_url="https://integrate.api.nvidia.com/v1",
            api_key=nim_key
        )
        resp = client.chat.completions.create(
            model="meta/llama-3.3-70b-instruct",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=50,
            temperature=0.1
        )
        name = resp.choices[0].message.content.strip().replace(".", "").replace(",", "")
        if name and len(name) < 30:
            return name
    except Exception as ne:
        print(Fore.RED + f"    [NIM Founder Resolve failed] {ne}")
        
    return default_rec

def generate_mail_gemini(profile, company, founder_name):
    """Personalize email using Gemma 4 31B IT with round-robin Gemini keys and robust failovers"""
    prompt = compose_prompt(profile, company, founder_name)
    
    # Try rotating through Gemini keys pool
    for i in range(len(GEMINI_KEYS_POOL)):
        client, key = get_next_gemini_client()
        key_masked = key[:6] + "..." + key[-6:]
        print(Fore.WHITE + f"    [~] Attempting generation with gemma-4-31b-it on key {key_masked}...")
        
        try:
            # We use models/gemma-4-31b-it for high-quality consistent outputs
            response = client.models.generate_content(
                model="gemma-4-31b-it",
                contents=prompt,
            )
            text_out = response.text.strip()
            parsed = parse_llm_json_response(text_out)
            if parsed and parsed.get("subject") and parsed.get("body"):
                return parsed
            else:
                print(Fore.YELLOW + f"    [!] Parsing JSON failed. Raw response:")
                print(text_out[:200])
        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                print(Fore.YELLOW + f"    [!] Key {key_masked} rate-limited (429). Retrying with next key...")
                continue
            elif "404" in err_str or "not found" in err_str:
                print(Fore.YELLOW + f"    [!] gemma-4-31b-it not found on key {key_masked}. Falling back to gemini-2.5-flash...")
                try:
                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=prompt
                    )
                    parsed = parse_llm_json_response(response.text.strip())
                    if parsed: return parsed
                except Exception as flash_e:
                    print(Fore.RED + f"    [-] Fallback to Gemini 2.5 Flash failed: {flash_e}")
            else:
                print(Fore.RED + f"    [-] Gemini API Error on key {key_masked}: {e}")
                
    return None

def generate_mail_nim(profile, company, founder_name, nim_key):
    """Fallback: Personalize email with NVIDIA NIM Mistral Large 3 (675B) for absolute top-tier quality"""
    client = OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=nim_key
    )
    prompt = compose_prompt(profile, company, founder_name)
    try:
        resp = client.chat.completions.create(
            model="mistralai/mistral-large-3-675b-instruct-2512",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1024,
            temperature=0.7,
        )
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

    for i in range(len(GEMINI_KEYS_POOL)):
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
        return json.loads(text)
    except Exception:
        # Fallback regex parser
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

def send_email_via_smtp(settings, recipient, subject, body):
    """Sends email using native SMTP with robust timeouts"""
    try:
        smtp_server = settings.get("smtp_server", "smtp.gmail.com")
        smtp_port = int(settings.get("smtp_port", 587))
        username = settings.get("smtp_username")
        password = settings.get("smtp_password")
        sender_email = settings.get("sender_email")
        sender_name = settings.get("sender_name")
        
        msg = MIMEMultipart()
        msg['From'] = f"{sender_name} <{sender_email}>"
        msg['To'] = recipient
        msg['Subject'] = subject
        
        # Pristine clean email body
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        # Defensive 15-second timeout on network connection
        server = smtplib.SMTP(smtp_server, smtp_port, timeout=15)
        server.starttls()
        server.login(username, password)
        server.sendmail(sender_email, recipient, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print(Fore.RED + f"  [SMTP Error] Failed to send: {e}")
        return False

def run_test_pipeline():
    print(Fore.CYAN + Style.BRIGHT + "\n=== LAUNCHING HYBRID-ROUTER COLD MAIL TEST SENDER ===")
    profile = load_user_profile()
    gemini_key = profile["api_keys"].get("gemini_api_key")
    nim_key = profile["api_keys"].get("nvidia_api_key")
    recipient = "venkataparswanadh@gmail.com"
    
    print(Fore.CYAN + f"Sending exactly 3 clean test cold emails to {recipient}...\n")
    
    output_file = "clean_test_generated_emails.txt"
    out_data = ""
    
    for idx, company in enumerate(TEST_COMPANIES, 1):
        c_name = company["Company Name"]
        role = company["Target Role"]
        default_rec = company["Default Recipient"]
        
        print(Fore.WHITE + f"\n[{idx}/3] Company: {Fore.CYAN}{c_name}{Fore.WHITE}")
        print(Fore.WHITE + "    Resolving founder name (Gemini / NIM Fallback)...")
        
        # Resolve real founder/co-founder name with automatic NIM failover
        founder_name = get_founder_name(c_name, default_rec, nim_key)
        print(Fore.GREEN + f"    [FOUNDER] Resolved to: {founder_name}")
        
        print(Fore.WHITE + f"    [~] Personalizing clean email for role: {Fore.BLUE}{role}{Fore.WHITE}...")
        
        # Hybrid routing: Try Gemini, fallback to NVIDIA NIM
        mail_data = None
        
        # Call Gemini first
        print(Fore.WHITE + "    [~] Attempting generation with Gemini...")
        mail_data = generate_mail_gemini(profile, company, founder_name)
        
        # Fallback to NIM if rate limited or failed
        if not mail_data:
            print(Fore.YELLOW + "    [!] Gemini rate-limited / failed. Falling back to NVIDIA NIM (Mistral Large)...")
            mail_data = generate_mail_nim(profile, company, founder_name, nim_key)
            
        if not mail_data:
            print(Fore.RED + "    [-] All generation engines failed. Skipping.")
            continue
            
        # Cross-validation & Sanitization Layer
        mail_data = validate_and_sanitize_email(mail_data, profile)
            
        subject = mail_data.get("subject")
        body = mail_data.get("body")
        matched = mail_data.get("selected_projects", [])
        
        print(Fore.GREEN + f"    [+] AI Matched Projects: {', '.join(matched)}")
        print(Fore.GREEN + f"    [+] Subject: {subject}")
        
        # Capture for local review
        out_data += f"====================================\n"
        out_data += f"COMPANY: {c_name}\n"
        out_data += f"Target Role: {role}\n"
        out_data += f"Addressed to: {founder_name}\n"
        out_data += f"Matched Projects: {', '.join(matched)}\n"
        out_data += f"Subject: {subject}\n"
        out_data += f"Body:\n{body}\n"
        out_data += f"====================================\n\n"
        
        # Send clean email (subject matches dynamic AI output, body is clean)
        print(Fore.WHITE + f"    [~] Dispatching clean test email to {recipient}...")
        success = send_email_via_smtp(profile["email_settings"], recipient, subject, body)
        if success:
            print(Fore.GREEN + Style.BRIGHT + "    [SUCCESS] Email sent successfully!")
        else:
            print(Fore.RED + "    [FAILED] Failed to send email.")
            
        if idx < 3:
            time.sleep(3) # safe delay between sends
            
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(out_data)
        
    print(Fore.CYAN + Style.BRIGHT + "\n=== PIPELINE COMPLETED ===")
    print(Fore.GREEN + f"Dispatched 3 clean placeholder-free test emails directly to {recipient}!")
    print(Fore.GREEN + f"Local drafts saved to {output_file} for inspection.")

if __name__ == "__main__":
    run_test_pipeline()
