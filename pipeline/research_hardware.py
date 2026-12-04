"""
Student resource discovery pipeline. Finds EVERY company/program that gives
free things to students: hardware, cloud credits, software, courses, certs,
APIs, mentorship, dev kits — with proof of what was actually given.
Leverages 1M context — 1 comprehensive prompt per category.
Uses direct API calls (no adapter layer) for reliability.
"""

import json
import os
import re
import time

import pandas as pd
from colorama import Fore, Style, init
from openai import OpenAI

from pipeline.env_loader import (
    get_deepseek_api_key,
    get_deepseek_base_url,
    get_nvidia_api_key,
    get_nvidia_base_url,
)

init(autoreset=True)

OUTPUT_FILE = "student_resources.xlsx"

CATEGORIES = [
    {
        "key": "free_hardware",
        "name": "Free Hardware / Dev Kits",
        "instruction": """List EVERY company/program giving free hardware, dev boards, or kits to students globally with India access. Include:
- Raspberry Pi free program, Arduino Education, Arduino Starter Kits for students
- STM32/Nucleo/Discovery board student programs, Microchip PICkit student program
- Texas Instruments TI-RSLK robot kit free program, MSP430/LAUNCHXL student freebies
- Intel FPGA academic program free dev boards, Xilinx (AMD) University Program free boards
- NVIDIA Jetson Nano Developer Kit for educators/students free program
- Google Coral dev board program, SparkFun free educator program
- Digi-Key free samples for education, Mouser Education program
- Any Indian distributor giving free hardware samples for student projects
- BeagleBoard.org educational program, SiFive RISC-V educational program
- AMD university program free hardware, Qualcomm Innovation Platform
- Any contest/hackathon giving free hardware to participants in India

For EACH: state exactly what is given free, how to apply, eligibility."""
    },
    {
        "key": "cloud_credits",
        "name": "Free Cloud Credits / SaaS",
        "instruction": """List EVERY program giving free cloud credits or SaaS access to students. Include exact credit amounts:
- AWS Educate ($200+ credits), AWS Account with free tier
- Google Cloud for Education ($300 credits + free tier)
- Microsoft Azure for Students ($100 credits + free tier)
- GitHub Education Pack (free tools from 100+ partners - exact list)
- DigitalOcean student credits ($50-$200)
- Vercel for Education, Netlify educational program
- MongoDB Atlas free tier + $200 credits for students
- Supabase student credits, Railway.app free credits for students
- Oracle Cloud for Students ($300 credits)
- IBM Cloud for Education ($200 credits)
- DataStax Astra free credits, Neo4j student program
- Hasura Cloud free for students, PlanetScale student program
- Twilio educational grant ($50-$500)
- OpenAI API credits for researchers, Hugging Face zero-to-spaces
- Replit educational plan, Gitpod for Education
- Any Indian cloud provider with student programs

For EACH: state exact credits, duration, how to claim."""
    },
    {
        "key": "software_tools",
        "name": "Free Software / Tools / Licenses",
        "instruction": """List EVERY company giving free software, IDEs, tools, or licenses to students. Include:
- JetBrains free educational licenses (IntelliJ, PyCharm, CLion, etc.)
- GitHub Copilot free for verified students and teachers
- Altium Designer free student license, KiCad (already free)
- MATLAB/SIMULINK free for students (campus license + individual)
- Cadence academic program, Synopsys university program free tools
- Ansys student free download, SolidWorks student access
- Autodesk free educational access (Fusion 360, AutoCAD)
- Adobe Creative Cloud student discount (check for free tier)
- Figma free educational plan, Canva for Education
- Unity Pro free for students, Unreal Engine educational license
- Datadog free for students, New Relic free tier
- Docker free personal, plus educational program details
- Postman student program, Insomnia free for students
- Tableau Desktop free student license, Power BI free
- Databricks Community Edition free for learning
- Jupyter + Anaconda free (already), Google Colab free GPUs
- Wolfram Alpha Pro + Mathematica free for students
- Any EDA tool student program, any Indian software company student program

For EACH: state exact what is free, License duration, how to claim."""
    },
    {
        "key": "courses_certs",
        "name": "Free Courses / Certifications",
        "instruction": """List EVERY company giving free courses, certifications, or learning paths to students:
- NVIDIA DLI free courses + certificates (which ones exactly)
- AWS Skill Builder free digital training, AWS Certified Cloud Practitioner free
- Google Cloud Skills Boost free labs, Google Career Certificates
- Microsoft Learn free modules + certifications (Azure, Power Platform)
- Cisco Networking Academy free courses, Cisco Certifications
- IBM SkillsBuild free courses + credentials
- Red Hat Academy free courses, Red Hat Certified System Administrator
- Linux Foundation Training free courses, Linux Foundation Certifications
- MongoDB University free courses + certification
- DataCamp free for students, Kaggle free courses
- Coursera for Campus / Coursera student financial aid
- edX free courses (audit track)
- Stanford Online free courses, MIT OpenCourseWare
- Harvard CS50 free (certificate available)
- Oracle Academy free courses + certification
- Salesforce Trailhead free + superbadge certifications
- HubSpot Academy free certifications, Google Analytics free certs
- Meta Blueprint free courses, TikTok Shop Academy
- Any Indian platform offering free certified courses

For EACH: state what certification is earned, cost (free/details), duration."""
    },
    {
        "key": "apis_services",
        "name": "Free APIs / Services / Platforms",
        "instruction": """List EVERY company giving free API access or platform credits to students:
- OpenAI API free tier + credits for researchers
- Anthropic Claude API credits for academic research
- Google Maps API $200 monthly free credit, Google Cloud free tier
- Twilio SendGrid free for students (15K emails/month)
- Stripe student account, Razorpay student program
- Algolia free tier for learning, Meilisearch free
- Pinecone vector database free tier (for RAG projects)
- Weaviate free sandbox, Qdrant free cluster for students
- Redis Cloud free tier (30MB), Upstash free tier for students
- Fly.io free credits for students ($10-15/month)
- Heroku educational credits, Railway.app student free
- Supabase free tier + educational grants
- PlanetScale free database for students
- Neon serverless Postgres free tier + education credits
- CockroachDB free serverless for learning
- Cloudflare Workers free tier + educational program
- Vercel + Netlify free hosting for student projects
- Clerk Auth free for education, Auth0 student program
- Mapbox free tier for education, HERE Maps student program
- ElevenLabs free API credits for students
- Replicate free credits for running AI models
- Any Indian API/platform with student programs

For EACH: state exact free quota, how to apply."""
    },
    {
        "key": "mentorship_grants",
        "name": "Mentorship / Grants / Fellowships",
        "instruction": """List EVERY company/organization offering mentorship, grants, or fellowships for students:
- Google Summer of Code (GSoC) — exact stipend amounts
- MLH Fellowship (formerly) — current equivalent programs
- Microsoft Research Fellowship, Google PhD Fellowship
- Linux Foundation mentorship programs + stipend details
- Outreachy internship (remote, paid) — exact stipend
- Major League Hacking (MLH) events + free hardware
- Hackathons with free hardware kits in India (Hackathon.gov.in, etc.)
- Thiel Fellowship, Peterson's scholarship programs
- GitHub Campus Experts program — free swag + training
- Google Developer Student Clubs (DSC) — free resources + training
- AWS User Group India events with free access
- NVIDIA Developer Program — free SDK access + training
- Intel Student Ambassador program — free hardware + training
- ARM University Ambassador program
- India-specific: T-hub, CIE-IIITH, iCreate, StartupTN, KSUM fellowships
- AICTE internship programs, SSIP Gujarat student grants
- Any company offering physical/virtual mentorship programs for Indian students

For EACH: state stipend/benefits exactly, eligibility, how to apply."""
    },
]


def _nim_client():
    return OpenAI(base_url=get_nvidia_base_url(), api_key=get_nvidia_api_key(), timeout=60)


def _ds_client():
    return OpenAI(base_url=get_deepseek_base_url(), api_key=get_deepseek_api_key(), timeout=60)


def _generate(prompt, max_tokens=16384):
    for name, client, model in [
        ("NIM 8b", _nim_client(), "meta/llama-3.1-8b-instruct"),
        ("DS free", _ds_client(), "deepseek-v4-flash-free"),
    ]:
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=0.15,
            )
            text = resp.choices[0].message.content.strip()
            if text and len(text) >= 50:
                return text
        except Exception as e:
            print(Fore.YELLOW + f"    {name} failed: {str(e)[:60]}")
    return ""


def _batch_research(cat) -> list[dict]:
    prompt = 'CATEGORY: ' + cat['name'] + '\n' + cat['instruction']
    prompt += '\n\nReturn JSON array. Every object MUST have: name, description, free_stuff, proven_giveaways, website, category, location, email, how_to_apply, source, notes. Be exhaustive. Include specific amounts/durations. For proven_giveaways, cite known distributions. Return ONLY valid JSON array.'

    print(Fore.CYAN + f"  [Research] {cat['name']}...")
    for attempt in range(3):
        text = _generate(prompt)
        if not text:
            continue
        try:
            text = re.sub(r"```(?:json)?\s*", "", text)
            text = re.sub(r"```", "", text).strip()
            end = text.rfind("]")
            if end > 0:
                text = text[:end+1]
            data = json.loads(text)
            if isinstance(data, dict):
                data = [data]
            print(Fore.GREEN + f"  [OK] {cat['name']}: {len(data)} entities")
            return data
        except Exception:
            continue
    print(Fore.RED + f"  [FAIL] {cat['name']}")
    return []


def _dedup(entities):
    seen = set()
    result = []
    for e in entities:
        key = e.get("name", "").lower().strip()
        if key and key not in seen:
            seen.add(key)
            result.append(e)
    return result


def _export(entities, path):
    df = pd.DataFrame(entities)
    cols = ["name", "category", "description", "free_stuff", "proven_giveaways",
            "website", "how_to_apply", "location", "email", "notes", "source"]
    for c in cols:
        if c not in df.columns:
            df[c] = ""
    df = df[cols]
    df.columns = ["Program/Company", "Category", "Description", "What You Get Free",
                  "Proof of Giveaways", "Website", "How to Apply", "Location",
                  "Contact Email", "Notes", "Source"]
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Student Resources", index=False)
        ws = writer.sheets["Student Resources"]
        for col in ws.columns:
            max_len = 0
            letter = col[0].column_letter
            for cell in col:
                try:
                    max_len = max(max_len, len(str(cell.value or "")))
                except Exception:
                    pass
            ws.column_dimensions[letter].width = min(max_len + 3, 70)
    print(Fore.GREEN + f"  Exported {len(entities)} entries to {path}")


def run_research(output_path=OUTPUT_FILE):
    print(Fore.CYAN + Style.BRIGHT + "\n=== STUDENT RESOURCES DISCOVERY ===")
    print(Fore.WHITE + "  Finding everything free for students — hardware, cloud, software, courses, certs, APIs\n")

    all_entities = []
    for cat in CATEGORIES:
        entities = _batch_research(cat)
        all_entities.extend(entities)
        time.sleep(0.5)

    print(Fore.CYAN + f"\n  Raw: {len(all_entities)}")
    deduped = _dedup(all_entities)
    print(Fore.CYAN + f"  Unique: {len(deduped)}")
    _export(deduped, output_path)
    return output_path


def batch_emails(input_path=OUTPUT_FILE, dry_run=True, limit=20):
    from pipeline.cold_mail_automation import load_user_profile, send_email

    print(Fore.CYAN + Style.BRIGHT + "\n=== BATCH EMAILS ===")
    profile = load_user_profile()
    llm = LLMClient()
    models = _models()

    if not os.path.exists(input_path):
        print(Fore.RED + f"  No file: {input_path}")
        return

    df = pd.read_excel(input_path, sheet_name="Student Resources")
    targets = df.head(limit).to_dict(orient="records")

    projects = profile.get("projects", [])
    projects_str = "\n".join(
        f"- {p['title']}: {p['description']} | {', '.join(p.get('tech_stack', []))}"
        for p in projects[:4]
    )
    info = f"{profile['personal_info']['full_name']} | {profile['personal_info']['degree']} in {profile['personal_info']['specialization']} @ {profile['personal_info']['college']} | {profile['personal_info']['email']} | LinkedIn: {profile['personal_info']['linkedin_url']} | Portfolio: {profile['personal_info'].get('portfolio_url', 'https://parswanadh.netlify.app')}\nSkills: {', '.join(profile['skills'].get('languages', []) + profile['skills'].get('frameworks', []) + profile['skills'].get('concepts', []))}\nProjects:\n{projects_str}"

    targets_json = json.dumps([{
        "name": t.get("Program/Company", ""),
        "category": t.get("Category", ""),
        "free_stuff": t.get("What You Get Free", ""),
        "website": t.get("Website", ""),
    } for t in targets], indent=2)

    prompt = f"""You are a cold email expert. Student seeking resources wants to contact these organizations.

PROFILE:
{info}

TARGET ORGANIZATIONS (generate personalized emails asking about their student programs):
{targets_json}

For EACH, return JSON: recipient_email, subject, body.

Rules: personal, technical, humble. Reference their specific free program. Mention your relevant projects. Ask about applying/eligibility. 
Include LinkedIn + Portfolio in signature. Body 120-160 words. \\n for line breaks.

Return ONLY valid JSON array."""

    print(Fore.CYAN + "  Generating emails...")
    text = _generate(llm, prompt, models, max_tokens=32768)
    if not text:
        print(Fore.RED + "  Failed")
        return
    text = re.sub(r"```(?:json)?\s*", "", text)
    text = re.sub(r"```", "", text).strip()
    end = text.rfind("]")
    if end > 0:
        text = text[:end+1]
    try:
        emails = json.loads(text)
        if isinstance(emails, dict):
            emails = [emails]
    except Exception as e:
        print(Fore.RED + f"  JSON error: {e}")
        return

    print(Fore.GREEN + f"  {len(emails)} drafts\n")
    ok = 0
    for i, m in enumerate(emails):
        r = m.get("recipient_email", "")
        s = m.get("subject", "")
        b = m.get("body", "")
        n = targets[i].get("Program/Company", "?") if i < len(targets) else "?"
        if not r or "@" not in r:
            print(Fore.YELLOW + f"  [{i+1}] {n}: no email")
            continue
        if dry_run:
            print(Fore.GREEN + f"  [{i+1}] DRY -> {r}: {s[:70]}")
            ok += 1
        else:
            sent, msg = send_email(profile, r, s, b)
            if sent:
                print(Fore.GREEN + f"  [{i+1}] SENT -> {r}")
                ok += 1
            else:
                print(Fore.RED + f"  [{i+1}] FAIL -> {r}: {msg}")
    print(Fore.CYAN + f"\n{ok}/{len(emails)} done" + (" (dry)" if dry_run else ""))


if __name__ == "__main__":
    import sys
    dry = "--dry-run" in sys.argv or "-d" in sys.argv
    run_research()
    if not dry:
        batch_emails(dry_run=False)
    else:
        batch_emails(dry_run=True)
