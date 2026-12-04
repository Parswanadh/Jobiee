"""
Complete outreach pipeline. DeepSeek V4 Flash (Go) primary.
- Deep-dive research (parallel agents)
- Hyper-personalized email generation from full profile
- Quality critique agent (ATS-style scoring)
- Dry run by default
"""

import json, os, re, sys, time
from collections import OrderedDict
from openai import OpenAI

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from env_loader import get_deepseek_api_key, get_deepseek_base_url, get_nvidia_api_key, get_nvidia_base_url

OUTPUT_FILE = "student_resources.xlsx"
PROFILE_FILE = "no_rel/complete oveer view.txt"

# ─── LLM ──────────────────────────────────────────────────────────────
def _llm(prompt, model="deepseek-v4-flash", max_tokens=16384, temperature=0.15, timeout=180):
    client = OpenAI(base_url=get_deepseek_base_url(), api_key=get_deepseek_api_key(), timeout=timeout)
    resp = client.chat.completions.create(
        model=model, messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens, temperature=temperature,
    )
    msg = resp.choices[0].message
    content = (msg.content or "").strip()
    if not content:
        raise RuntimeError(f"Empty response, finish={resp.choices[0].finish_reason}")
    return content


def _json(prompt, **kw):
    text = _llm(prompt, **kw)
    text = re.sub(r"```(?:json)?\s*", "", text)
    text = re.sub(r"```", "", text).strip()
    end = text.rfind("]")
    if end > 0: text = text[:end+1]
    data = json.loads(text)
    return data if isinstance(data, list) else [data]


# ─── PROFILE ──────────────────────────────────────────────────────────
def load_profile():
    with open(PROFILE_FILE) as f:
        return f.read()


# ─── RESEARCH ──────────────────────────────────────────────────────────
RESEARCH_CATEGORIES = [
    ("free_hardware", "Free Hardware / Dev Kits",
     "List companies giving free hardware/dev kits/boards to students. Raspberry Pi, Arduino, STM32, TI, Intel FPGA, Xilinx, NVIDIA Jetson, Google Coral, Digi-Key, Mouser, SparkFun, Adafruit, BeagleBoard, SiFive, AMD university program."),
    ("cloud_credits", "Free Cloud Credits / SaaS",
     "List companies giving free cloud credits/SaaS to students. AWS Educate, Google Cloud, Azure, GitHub Education Pack, DigitalOcean, Vercel, Netlify, MongoDB, Supabase, Railway, Fly.io, Neon, PlanetScale. Exact credit amounts."),
    ("software_tools", "Free Software / Tools / Licenses",
     "List companies giving free software/licenses to students. JetBrains, GitHub Copilot, Altium, MATLAB, Cadence, Synopsys, Ansys, Autodesk, Figma, Canva, Unity, Unreal, Docker, Postman, Tableau, Databricks, Wolfram."),
    ("courses_certs", "Free Courses / Certifications",
     "List companies giving free courses/certs to students. NVIDIA DLI, AWS Skill Builder, Google Cloud Skills, Microsoft Learn, Cisco Academy, IBM SkillsBuild, Linux Foundation, MongoDB University, DataCamp, Coursera, edX, Harvard CS50, Oracle Academy, Salesforce Trailhead, HubSpot Academy."),
    ("apis_services", "Free APIs / Services / Platforms",
     "List companies giving free API access/platform credits to students. OpenAI, Anthropic, Twilio, Stripe, Razorpay, Algolia, Pinecone, Weaviate, Qdrant, Redis, Upstash, Cloudflare, Clerk, Auth0, Mapbox, ElevenLabs, Replicate."),
    ("mentorship_grants", "Mentorship / Grants / Fellowships",
     "List organizations offering mentorship/grants/fellowships for students. Google Summer of Code, MLH, Outreachy, GitHub Campus Experts, GDSC, NVIDIA Developer, Intel Ambassador, ARM University, T-hub, CIE-IIITH, iCreate, StartupTN, KSUM, AICTE, SSIP."),
]

def research_category(cat_key, cat_name, instruction):
    prompt = f"""You are an exhaustive researcher on student benefits. I need EVERY company/program.

CATEGORY: {cat_name}
{instruction}

Return a JSON array. Every object MUST have these exact keys:
- "name": Company/program name
- "free_stuff": EXACTLY what is free — specific amounts, durations, items
- "proven_giveaways": Specific documented proof of what they've given to students
- "website": Full URL
- "category": "{cat_key}"
- "location": Country / "Global" / "India"
- "email": Contact email if known
- "how_to_apply": Brief application process

Be EXHAUSTIVE. List every program you reasonably know about. Include specific dollar amounts, credit values, and quantities.
Include Indian programs and global programs accessible from India.
Return ONLY valid JSON array. No explanations."""
    return _json(prompt, max_tokens=16384)


def run_research():
    print("=== DEEP RESEARCH (DeepSeek V4 Flash via Go) ===")
    all_data = {}
    for key, name, instr in RESEARCH_CATEGORIES:
        print(f"  Researching {name}...", end=" ", flush=True)
        try:
            data = research_category(key, name, instr)
            all_data[key] = data
            print(f"{len(data)} entities")
        except Exception as e:
            print(f"FAILED: {e}")
            all_data[key] = []
        time.sleep(1)
    return all_data


def merge_and_export(all_data, path=OUTPUT_FILE):
    import pandas as pd
    seen = set()
    rows = []
    for key, entities in all_data.items():
        name_map = dict(RESEARCH_CATEGORIES)
        cat_name = name_map.get(key, key)
        for e in entities:
            n = e.get("name", "")
            if not n or n.lower().strip() in seen:
                continue
            seen.add(n.lower().strip())
            rows.append(OrderedDict([
                ("Program/Company", n),
                ("Category", cat_name),
                ("Free Stuff", e.get("free_stuff", "")),
                ("Proof of Giveaways", e.get("proven_giveaways", "")),
                ("Website", e.get("website", "")),
                ("How to Apply", e.get("how_to_apply", "")),
            ]))
    df = pd.DataFrame(rows)
    df.to_excel(path, index=False, sheet_name="Student Resources")
    print(f"\nExported {len(rows)} entries -> {path}")
    for k, name in [(k, dict(RESEARCH_CATEGORIES)[k]) for k,_ in RESEARCH_CATEGORIES]:
        c = sum(1 for r in rows if r["Category"] == name)
        print(f"  {name}: {c}")
    return path


# ─── EMAIL GENERATION ────────────────────────────────────────────────
def generate_emails(profile_text, excel_path, limit=30, dry_run=True):
    import pandas as pd

    print("\n=== HYPER-PERSONALIZED EMAIL GENERATION ===")
    df = pd.read_excel(excel_path, sheet_name="Student Resources")
    targets = df.head(limit).to_dict(orient="records")

    # Build project matching prompt
    prompt = f"""You are an expert cold email writer. Generate hyper-personalized outreach emails.

STUDENT PROFILE:
{profile_text}

For each target below, write a cold email where the student asks about their free resources for students.
CRITICAL: Match the student's SPECIFIC projects to each company's domain. For example:
- Hardware/FPGA companies -> mention BitByBit (Verilog silicon accelerator, RTL design, ternary MAC)
- AI/LLM companies -> mention Baby Dragon Hatchling (custom LLM, distillation, Hebbian learning) or Auto-Git (LangGraph multi-agent pipeline)
- Cloud/SaaS companies -> mention Auto-Git or MTU SensorMind or Knowledge Base RAG
- Vision/VLM companies -> mention GPT-OSS (vision adapter, DPO)
- IoT/Embedded companies -> mention AeroSignal or MTU SensorMind
- Web/Platform companies -> mention Kalanjali (3600 concurrent users) or BitByBit dashboard (Next.js/Three.js)

Tone: Humble, technically passionate B.Tech student. NO generic phrases. Reference their specific program.
Include LinkedIn: https://www.linkedin.com/in/parswanadh-balcha/ and Portfolio: https://parswanadh.netlify.app in signature.
Body 120-160 words. Use \\n for line breaks.

TARGETS (return JSON array, each with: recipient_email, subject, body):
{json.dumps([{"name":t.get("Program/Company","?"), "free_stuff":t.get("Free Stuff",""), "website":t.get("Website","")} for t in targets], indent=2)}

Return ONLY valid JSON array."""

    print("  Generating all emails in 1 LLM call...", flush=True)
    emails = _json(prompt, max_tokens=32768)

    print(f"\n  Generated {len(emails)} email drafts\n")
    for i, m in enumerate(emails):
        n = targets[i].get("Program/Company","?") if i < len(targets) else "?"
        r = m.get("recipient_email","")
        s = m.get("subject","")
        b = m.get("body","")
        print(f"  [{i+1}] {n}")
        print(f"       To: {r}")
        print(f"       Subj: {s[:80]}")
        if dry_run:
            print(f"       [DRY RUN - not sent]")
        else:
            from cold_mail_automation import load_user_profile, send_email
            profile = load_user_profile()
            ok, msg = send_email(profile, r, s, b)
            print(f"       {'SENT' if ok else 'FAIL'}: {msg}")
        print()

    return emails


# ─── CRITIQUE AGENT ──────────────────────────────────────────────────
def critique_emails(emails, targets, profile_text):
    print("\n=== EMAIL QUALITY CRITIQUE AGENT ===")

    # Score each email
    results = []
    for i, m in enumerate(emails):
        n = targets[i].get("Program/Company","?") if i < len(targets) else "?"
        r = m.get("recipient_email","")
        s = m.get("subject","")
        b = m.get("body","")

        prompt = f"""You are a strict email quality auditor. Score this cold email 0-100.

STUDENT PROFILE (for reference):
{profile_text[:2000]}

EMAIL TO: {n}
SUBJECT: {s}
BODY:
{b}

Score on these criteria (each 0-25):
1. PERSONALIZATION (25pts): References the company's specific program/domain. Not generic.
2. PROJECT MATCH (25pts): Matches student's projects to company's domain correctly.
3. TONE & QUALITY (25pts): Humble, technical, human-written. No clichés.
4. COMPLIANCE (25pts): LinkedIn + Portfolio in signature, proper length, no hallucinated claims.

Return JSON: {{"score": 0-100, "passed": true/false, "critique": ["issue1","issue2"], "actionable_feedback": "specific rewrite advice"}}
Return ONLY valid JSON."""

        try:
            crit = _json(prompt, max_tokens=2000, temperature=0.1)
            if isinstance(crit, list):
                crit = crit[0]
        except Exception as e:
            crit = {"score": 50, "passed": False, "critique": [f"Critique failed: {e}"], "actionable_feedback": ""}

        passed = crit.get("passed", False) and crit.get("score", 0) >= 75
        print(f"  [{i+1}] {n}: {crit.get('score',0):3d}/100 {'PASS' if passed else 'FAIL'}")
        for c in crit.get("critique", []):
            print(f"       - {c}")
        if crit.get("actionable_feedback"):
            print(f"       Fix: {crit['actionable_feedback'][:120]}")

        results.append({**m, "quality_score": crit.get("score",0), "passed": passed})
        time.sleep(0.3)

    avg = sum(r["quality_score"] for r in results) / len(results) if results else 0
    passed_count = sum(1 for r in results if r["passed"])
    print(f"\n  AVG SCORE: {avg:.0f}/100 | Passed: {passed_count}/{len(results)}")

    # Export critiqued emails
    import pandas as pd
    df = pd.DataFrame(results)
    df.to_excel("critiqued_emails.xlsx", index=False)
    print(f"  Critiqued emails exported -> critiqued_emails.xlsx")
    return results


# ─── MAIN ──────────────────────────────────────────────────────────────
def main():
    dry_run = "--send" not in sys.argv

    print("=" * 60)
    print("STUDENT RESOURCES OUTREACH PIPELINE")
    print(f"Model: DeepSeek V4 Flash (Go subscription)")
    print(f"Mode: {'DRY RUN' if dry_run else 'LIVE SEND'}")
    print("=" * 60)

    profile = load_profile()
    print(f"\nLoaded profile ({len(profile)} chars)")

    # Phase 1: Research
    all_data = run_research()

    # Phase 2: Export
    path = merge_and_export(all_data)

    # Phase 3: Email generation
    import pandas as pd
    df = pd.read_excel(path, sheet_name="Student Resources")
    targets = df.head(30).to_dict(orient="records")

    emails = generate_emails(profile, path, limit=30, dry_run=dry_run)

    # Phase 4: Critique
    results = critique_emails(emails, targets, profile)

    print("\n=== PIPELINE COMPLETE ===")
    avg = sum(r["quality_score"] for r in results) / len(results) if results else 0
    print(f"  Avg email quality: {avg:.0f}/100")
    print(f"  File: student_resources.xlsx ({len(df)} entries)")
    print(f"  Critiques: critiqued_emails.xlsx")
    if dry_run:
        print("  Mode: DRY RUN (add --send to actually send)")


if __name__ == "__main__":
    main()
