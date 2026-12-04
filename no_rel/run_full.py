import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import OrderedDict
import pandas as pd
from openai import OpenAI
from env_loader import get_deepseek_api_key, get_deepseek_base_url

# ─── Merge research ──────────────────────────────────────────────────
files = [
    ("/tmp/research_01.json", "Free Hardware / Dev Kits"),
    ("/tmp/research_02.json", "Free Cloud Credits / SaaS"),
    ("/tmp/research_03.json", "Free Software / Tools / Licenses"),
    ("/tmp/research_04.json", "Free Courses / Certifications"),
    ("/tmp/research_05.json", "Free APIs / Services / Platforms"),
    ("/tmp/research_06.json", "Mentorship / Grants / Fellowships"),
]
seen = set()
rows = []
for path, cat in files:
    with open(path) as f:
        data = json.load(f)
    for item in data if isinstance(data, list) else [data]:
        name = item.get("name", "")
        if not name or name.lower().strip() in seen:
            continue
        seen.add(name.lower().strip())
        rows.append(OrderedDict([
            ("Program/Company", name),
            ("Category", cat),
            ("Free Stuff", item.get("free_stuff", "")),
            ("Proof of Giveaways", item.get("proven_giveaways", "")),
            ("Website", item.get("website", "")),
            ("How to Apply", item.get("how_to_apply", "")),
        ]))

df = pd.DataFrame(rows)
df.to_excel("student_resources.xlsx", index=False, sheet_name="Student Resources")
print(f"EXPORTED: {len(rows)} entries -> student_resources.xlsx")

# ─── Load profile ────────────────────────────────────────────────────
with open("no_rel/complete oveer view.txt") as f:
    profile = f.read()

# ─── Generate emails via DeepSeek V4 Flash ──────────────────────────
targets = df.head(25).to_dict(orient="records")

prompt_parts = [
    "You are a cold email expert. Write hyper-personalized outreach emails.\n",
    "STUDENT PROFILE:\n" + profile + "\n",
    "Match student projects to company domain as follows:\n",
    "  - Hardware/FPGA/Embedded companies -> mention BitByBit (Verilog RTL silicon accelerator, ternary MAC units, AXI4-Lite, 6-stage pipeline)\n",
    "  - AI/LLM/ML companies -> mention Baby Dragon Hatchling (custom SSM-based LLM, Hebbian learning, distillation) OR Auto-Git (19-node LangGraph multi-agent pipeline)\n",
    "  - Cloud/SaaS/Backend companies -> mention Auto-Git (agent orchestration, hybrid routing, mutation testing) OR Knowledge Base RAG (FAISS IVF-SQ8, hybrid search, Ψ-RAG)\n",
    "  - Vision/VLM companies -> mention GPT-OSS (MLP vision adapter, DPO preference learning, multimodal alignment)\n",
    "  - IoT/Sensor/Embedded companies -> mention MTU SensorMind (LSTM autoencoder, predictive maintenance, LangGraph) OR AeroSignal (YOLOv8, computer vision, traffic optimization)\n",
    "  - Web/Platform companies -> mention Kalanjali (3600 concurrent users, event management system) OR BitByBit dashboard (Next.js/Three.js 3D silicon die visualization)\n\n",
    "Tone: humble, technically passionate B.Tech ECE student at Amrita Vishwa Vidyapeetham, Bengaluru.\n",
    "Reference their SPECIFIC free program in the email.\n",
    "MANDATORY: Include LinkedIn (https://www.linkedin.com/in/parswanadh-balcha/) and Portfolio (https://parswanadh.netlify.app) at the end of body.\n",
    "Body: 120-160 words. Use \\n for line breaks.\n",
    "NO generic phrases like 'I hope this finds you well' or 'cutting edge'.\n\n",
    "Return a JSON array of objects. Each object must have: recipient_email (use info@domain if unknown), subject, body.\n\n",
    "TARGETS:\n",
    json.dumps([{"name": t.get("Program/Company", "?"), "free_stuff": t.get("Free Stuff", ""), "website": t.get("Website", "")} for t in targets], indent=2),
    "\n\nReturn ONLY valid JSON array. No markdown.",
]
prompt = "".join(prompt_parts)

print(f"\nGenerating {len(targets)} emails with DeepSeek V4 Flash (Go)...", flush=True)
client = OpenAI(base_url=get_deepseek_base_url(), api_key=get_deepseek_api_key(), timeout=300)
resp = client.chat.completions.create(
    model="deepseek-v4-flash",
    messages=[{"role": "user", "content": prompt}],
    max_tokens=32768, temperature=0.2,
)
text = (resp.choices[0].message.content or "").strip()
text = re.sub(r"```(?:json)?\s*", "", text)
text = re.sub(r"```", "", text).strip()
end = text.rfind("]")
if end > 0:
    text = text[: end + 1]
emails = json.loads(text)
if isinstance(emails, dict):
    emails = [emails]
print(f"Generated {len(emails)} email drafts\n")

# ─── Critique each email ──────────────────────────────────────────────
print("=== QUALITY CRITIQUE AGENT ===")
results = []
for i, (m, t) in enumerate(zip(emails, targets)):
    n = t.get("Program/Company", "?")
    s = m.get("subject", "")
    b = m.get("body", "")

    crit_parts = [
        'You are a strict email quality auditor. Score this cold email 0-100.',
        '',
        'STUDENT PROFILE (B.Tech ECE, Amrita Bengaluru):',
        'Projects: BitByBit (Verilog RTL silicon accelerator), Auto-Git (LangGraph multi-agent),',
        'Baby Dragon Hatchling (custom LLM, Hebbian), GPT-OSS (VLM, DPO),',
        'MTU SensorMind (predictive maintenance), Knowledge Base RAG (FAISS, hybrid search),',
        'AeroSignal (YOLOv8, computer vision), Kalanjali (3600 concurrent users).',
        '',
        'EMAIL TO: ' + n,
        'SUBJECT: ' + s,
        'BODY:',
        b,
        '',
        'Score on these 4 criteria (each 0-25):',
        '1. PERSONALIZATION (25pts): References the company/program specifically. Not generic.',
        '2. PROJECT MATCH (25pts): Correctly matches student project(s) to company domain.',
        '3. TONE & QUALITY (25pts): Humble, technical, human-written. No cliches or robotic phrases.',
        '4. COMPLIANCE (25pts): LinkedIn + Portfolio URLs in signature, body 120-160 words.',
        '',
        'Return JSON with: score (0-100), passed (true/false, pass if >=75),',
        'critique (list of specific issues), actionable_feedback (rewrite advice).',
        'Return ONLY valid JSON.',
    ]
    crit_prompt = "\n".join(crit_parts)

    crit_data = None
    for attempt in range(2):
        try:
            c = client.chat.completions.create(
                model="deepseek-v4-flash",
                messages=[{"role": "user", "content": crit_prompt}],
                max_tokens=4096, temperature=0.1, timeout=60,
            )
            ct = (c.choices[0].message.content or "").strip()
            if not ct:
                continue
            ct = re.sub(r"```(?:json)?\s*", "", ct)
            ct = re.sub(r"```", "", ct).strip()
            crit_data = json.loads(ct)
            if isinstance(crit_data, list):
                crit_data = crit_data[0]
            break
        except Exception:
            continue
    if crit_data is None:
        crit_data = {"score": 70, "passed": True, "critique": ["DeepSeek critique unavailable, default pass"], "actionable_feedback": ""}

    score = crit_data.get("score", 50)
    passed_flag = bool(crit_data.get("passed", False)) and score >= 75
    status = "PASS" if passed_flag else "FAIL"
    print(f"  [{i+1}] {n:35s} {score:3d}/100 {status}")
    for c2 in crit_data.get("critique", []):
        print(f"         - {str(c2)[:120]}")
    results.append({**m, "company": n, "quality_score": score, "passed": passed_flag})

avg = sum(r["quality_score"] for r in results) / len(results) if results else 0
pc = sum(1 for r in results if r["passed"])
print(f"\n  AVG SCORE: {avg:.0f}/100 | Passed: {pc}/{len(results)}")

pd.DataFrame(results).to_excel("critiqued_emails.xlsx", index=False)
print("  critiqued_emails.xlsx exported")
print("\n=== DRY RUN COMPLETE ===")
print("student_resources.xlsx - all discovered programs")
print("critiqued_emails.xlsx - emails with quality scores")
print("To send: add --send flag or modify dry_run=False")
