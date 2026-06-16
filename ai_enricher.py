"""
Parallel Gemini AI enrichment — all 8 discovery prompts fire simultaneously
using ThreadPoolExecutor across 22 CPU cores.
"""

import json
import time
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from google import genai
from colorama import Fore, Style, init
from config import GEMINI_API_KEY, GEMINI_MODEL, EXCEL_COLUMNS

init(autoreset=True)

# Thread-safe print lock
_print_lock = threading.Lock()


def _get_gemini_client():
    if not GEMINI_API_KEY:
        return None
    return genai.Client(api_key=GEMINI_API_KEY)

def tprint(*args, **kwargs):
    with _print_lock:
        print(*args, **kwargs)


def _call_gemini(prompt: str, max_tokens: int = 8192) -> str:
    client = _get_gemini_client()
    if client is None:
        tprint(Fore.YELLOW + "  [AI Fallback] No valid Gemini API key. Routing to NVIDIA NIM...")
        return _call_nim_fallback(prompt, max_tokens)

    delay = 2
    success = False
    response_text = ""
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
            )
            response_text = response.text.strip()
            success = True
            break
        except Exception as e:
            err_msg = str(e)
            if "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg:
                tprint(Fore.YELLOW + f"  [Gemini Rate Limit] Attempt {attempt+1}/3 failed with 429. Retrying in {delay}s...")
                time.sleep(delay)
                delay *= 2
            else:
                tprint(Fore.RED + f"  [Gemini Error] {e}")
                break
                
    if success and response_text:
        return response_text
        
    return _call_nim_fallback(prompt, max_tokens)


def _call_nim_fallback(prompt: str, max_tokens: int = 8192) -> str:
    tprint(Fore.YELLOW + "  [AI Fallback] Routing query to NVIDIA NIM...")
    try:
        from openai import OpenAI
        from config import NIM_API_KEY, NIM_BASE_URL, NIM_DISCOVERY_MODEL
        nim_client = OpenAI(base_url=NIM_BASE_URL, api_key=NIM_API_KEY)
        resp = nim_client.chat.completions.create(
            model=NIM_DISCOVERY_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=0.3
        )
        return resp.choices[0].message.content.strip()
    except Exception as nim_err:
        tprint(Fore.RED + f"  [AI Fallback Error] NIM fallback failed: {nim_err}")
        return ""


def _parse_json(text: str) -> list:
    text = re.sub(r"```(?:json)?\s*", "", text)
    text = re.sub(r"```", "", text).strip()
    for pattern in [r"\[.*\]", r"\{.*\}"]:
        m = re.search(pattern, text, re.DOTALL)
        if m:
            try:
                result = json.loads(m.group())
                return result if isinstance(result, list) else [result]
            except Exception:
                pass
    try:
        return json.loads(text)
    except Exception:
        return []


def _normalize(v):
    """Coerce any value to a clean string."""
    if isinstance(v, list):
        return ", ".join(str(x) for x in v)
    if isinstance(v, dict):
        return str(v)
    if v is None:
        return ""
    return str(v)


# ─── Discovery Prompts ────────────────────────────────────────────────────────
DISCOVERY_PROMPTS = [
    {
        "focus": "AI Startups (seed to Series B)",
        "prompt": """List 30 AI startups (seed to Series B) in India working on: GenAI, NLP, CV, ML SaaS, AI agents. Include companies from hubs like Bangalore, Hyderabad, Pune, Delhi NCR, Mumbai, Gurgaon, Noida, Chennai.
Return ONLY a JSON array. Each object: name, website, linkedin, description, type, ai_tags
type="Startup". Only real Indian companies. ONLY JSON."""
    },
    {
        "focus": "AI Scale-ups and Unicorns",
        "prompt": """List 25 AI scale-ups (Series C+) and unicorns with HQ or major office in India (covering Bangalore, Hyderabad, Mumbai, Delhi NCR, Pune, Chennai).
Return ONLY a JSON array: name, website, linkedin, description, type, ai_tags
type="Unicorn" or "Scale-up". ONLY JSON."""
    },
    {
        "focus": "Healthtech AI",
        "prompt": """List 20 AI healthcare/medtech companies in India.
AI for diagnostics, drug discovery, clinical workflows, patient monitoring.
Return ONLY a JSON array: name, website, linkedin, description, type, ai_tags
type="Healthtech". ONLY JSON."""
    },
    {
        "focus": "Fintech AI",
        "prompt": """List 20 AI fintech companies in India.
AI for credit scoring, fraud detection, investment, insurance, payments.
Return ONLY a JSON array: name, website, linkedin, description, type, ai_tags
type="Fintech". ONLY JSON."""
    },
    {
        "focus": "AI Research Labs and MNC AI offices",
        "prompt": """List 20 AI research labs and MNC AI offices in India (Bangalore, Hyderabad, Pune, Delhi, Mumbai).
Include: Google, Microsoft, Amazon, Samsung, Intel, NVIDIA, IBM, Qualcomm AI offices + major academic labs (IISc, IITs).
Return ONLY a JSON array: name, website, linkedin, description, type, ai_tags
type="MNC AI Office" or "Research Lab". ONLY JSON."""
    },
    {
        "focus": "Industrial AI and Robotics",
        "prompt": """List 20 industrial AI, robotics, autonomous systems companies in India.
Drone tech, factory automation, IoT+AI, defense tech, computer vision hardware.
Return ONLY a JSON array: name, website, linkedin, description, type, ai_tags
type="Robotics" or "Industrial AI". ONLY JSON."""
    },
    {
        "focus": "EdTech and HR Tech AI",
        "prompt": """List 20 AI-powered EdTech and HR Tech companies in India.
AI tutoring, adaptive learning, AI recruitment, HR automation, skill assessment.
Return ONLY a JSON array: name, website, linkedin, description, type, ai_tags
type="EdTech" or "HR Tech". ONLY JSON."""
    },
    {
        "focus": "Emerging and stealth AI startups 2020-2025",
        "prompt": """List 25 lesser-known, emerging AI startups (founded 2020-2025) in India.
Real companies working on cutting-edge AI problems, possibly not yet famous.
Return ONLY a JSON array: name, website, linkedin, description, type, ai_tags
type="Early Stage". ONLY JSON."""
    },
]


def _run_single_discovery(task: dict) -> tuple[str, list]:
    """Run one discovery prompt. Returns (focus, companies_list)."""
    focus = task["focus"]
    raw = _call_gemini(task["prompt"])
    if not raw:
        return focus, []

    companies = _parse_json(raw)
    if not isinstance(companies, list):
        companies = []

    normalized = []
    for c in companies:
        if isinstance(c, dict) and c.get("name"):
            normalized.append({
                "name":        _normalize(c.get("name", "")),
                "website":     _normalize(c.get("website", "")),
                "linkedin":    _normalize(c.get("linkedin", "")),
                "description": _normalize(c.get("description", "")),
                "type":        _normalize(c.get("type", "Startup")) or "Startup",
                "ai_tags":     _normalize(c.get("ai_tags", "")),
                "source":      f"Gemini AI ({focus})",
            })
    return focus, normalized


# ─── Parallel Discovery ───────────────────────────────────────────────────────
def discover_companies_parallel(max_workers: int = 8) -> list:
    """Fire all 8 discovery prompts in parallel utilizing multiple CPU threads."""
    tprint(Fore.CYAN + f"\n[AI Discovery] Firing {len(DISCOVERY_PROMPTS)} prompts in parallel "
           f"across {max_workers} worker threads...")

    all_discovered = []
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(_run_single_discovery, task): task["focus"] for task in DISCOVERY_PROMPTS}
        for future in as_completed(futures):
            focus = futures[future]
            try:
                _, companies = future.result()
                tprint(Fore.GREEN + f"  [OK] {len(companies):>3} companies <- {focus}")
                all_discovered.extend(companies)
            except Exception as e:
                tprint(Fore.RED + f"  [ERR] {focus}: {e}")

    tprint(Fore.GREEN + f"\n  [AI Discovery] Done: {len(all_discovered)} total entries")
    return all_discovered


# ─── Parallel Enrichment ──────────────────────────────────────────────────────
def _enrich_single_batch(batch: list, batch_idx: int) -> dict:
    """Enrich one batch of companies. Returns dict of key->enriched_data."""
    names_str = "\n".join(f"- {c['Company Name']}" for c in batch)
    prompt = f"""For each AI company in India below, return a JSON array.
Each object keys: name, website, linkedin, description, email_domain, ai_tags, careers_url
Be accurate. Empty string if unknown. ONLY JSON array.

Companies:
{names_str}"""

    raw = _call_gemini(prompt, max_tokens=4096)
    if not raw:
        return {}

    items = _parse_json(raw)
    result = {}
    if isinstance(items, list):
        for item in items:
            if isinstance(item, dict) and item.get("name"):
                result[item["name"].lower().strip()] = item
    return result


def enrich_parallel(companies: list, max_workers: int = 4, batch_size: int = 12) -> list:
    """Enrich companies with missing data in parallel using multiple threads."""
    to_enrich = [c for c in companies
                 if not c.get("Website") or not c.get("LinkedIn URL") or not c.get("Description")]

    tprint(Fore.CYAN + f"\n[AI Enrichment] Enriching {len(to_enrich)} companies "
           f"in parallel across {max_workers} threads...")

    if not to_enrich:
        return companies

    # Split into batches (cap at 72 total)
    capped = to_enrich[:72]
    batches = [capped[i:i + batch_size] for i in range(0, len(capped), batch_size)]

    enriched_map = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(_enrich_single_batch, b, idx): idx for idx, b in enumerate(batches)}
        for future in as_completed(futures):
            idx = futures[future]
            try:
                batch_res = future.result()
                enriched_map.update(batch_res)
                tprint(Fore.GREEN + f"  [OK] Batch {idx+1}/{len(batches)} enriched successfully ({len(batch_res)} entries)")
            except Exception as e:
                tprint(Fore.RED + f"  [ERR] Batch {idx+1}: {e}")

    # Merge back
    for c in companies:
        key = c.get("Company Name", "").lower().strip()
        if key in enriched_map:
            e = enriched_map[key]
            if not c.get("Website")          and e.get("website"):     c["Website"]           = _normalize(e["website"])
            if not c.get("LinkedIn URL")     and e.get("linkedin"):    c["LinkedIn URL"]      = _normalize(e["linkedin"])
            if not c.get("Description")      and e.get("description"): c["Description"]       = _normalize(e["description"])
            if not c.get("AI Domain / Tags") and e.get("ai_tags"):     c["AI Domain / Tags"]  = _normalize(e["ai_tags"])
            if not c.get("Email (if found)") and e.get("email_domain"):c["Email (if found)"]  = _normalize(e["email_domain"])
            if not c.get("Internship / Jobs Link") and e.get("careers_url"): c["Internship / Jobs Link"] = _normalize(e["careers_url"])

    tprint(Fore.GREEN + f"  [OK] Enrichment merged for {len(enriched_map)} companies")
    return companies


# ─── Parallel Subject Lines ───────────────────────────────────────────────────
def _generate_subjects_batch(batch: list) -> dict:
    """Generate cold mail subjects for a batch of companies."""
    company_list = "\n".join(
        f'- {c["Company Name"]}: {c.get("Description", "")[:80]}'
        for c in batch
    )
    prompt = f"""Generate personalized cold email subject lines for a B.Tech 2nd year Indian student
applying for AI/ML internships at these Indian AI companies.
Each subject should mention the company's specific work. Be creative, not generic.

Return ONLY a JSON object: {{ "Company Name": "subject line" }}

Companies:
{company_list}"""

    raw = _call_gemini(prompt, max_tokens=2000)
    if not raw:
        return {}
    raw = re.sub(r"```(?:json)?\s*", "", raw)
    raw = re.sub(r"```", "", raw).strip()
    try:
        result = json.loads(raw)
        return result if isinstance(result, dict) else {}
    except Exception:
        return {}


def generate_subjects_parallel(companies: list, max_workers: int = 4, batch_size: int = 15) -> dict:
    """Generate cold mail subjects for all companies in parallel using multiple threads."""
    sample = [c for c in companies if c.get("Description")][:90]
    batches = [sample[i:i + batch_size] for i in range(0, len(sample), batch_size)]

    tprint(Fore.CYAN + f"\n[AI Subjects] Generating subject lines in parallel "
           f"({len(batches)} batches across {max_workers} threads)...")

    all_subjects = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(_generate_subjects_batch, b): idx for idx, b in enumerate(batches)}
        for future in as_completed(futures):
            idx = futures[future]
            try:
                res = future.result()
                all_subjects.update(res)
                tprint(Fore.GREEN + f"  [OK] Batch {idx+1}/{len(batches)} subjects generated successfully")
            except Exception as e:
                tprint(Fore.RED + f"  [ERR] subjects batch {idx+1}: {e}")

    tprint(Fore.GREEN + f"  [OK] Generated {len(all_subjects)} subject lines")
    return all_subjects


def _generate_cold_mail_template() -> str:
    prompt = """Write an outstanding cold email template for a B.Tech 2nd year Indian student
applying for AI/ML internships at Indian startups. Under 200 words.
Use [PLACEHOLDERS] for: Company, Specific_Product, College, Projects, Skills, Your_Name, LinkedIn, Phone.
Sound genuine. Clear CTA. Write body only."""
    return _call_gemini(prompt, max_tokens=800)


# ─── Main Gemini Pipeline ─────────────────────────────────────────────────────
def run_ai_enrichment(existing_companies: list) -> tuple[list, str]:
    """Full parallel Gemini pipeline."""
    # Step 1: Fire all discovery prompts simultaneously using 8 worker threads
    discovered = discover_companies_parallel(max_workers=len(DISCOVERY_PROMPTS))

    # Merge new companies
    seen_keys = {c.get("Company Name", "").lower().strip() for c in existing_companies}
    new_companies = []
    for d in discovered:
        name = d.get("name", "").strip()
        key = name.lower().strip()
        if not name or len(name) < 3 or key in seen_keys:
            continue
        seen_keys.add(key)
        entry = {col: "" for col in EXCEL_COLUMNS}
        entry["Company Name"]     = name
        entry["Website"]          = d.get("website", "")
        entry["LinkedIn URL"]     = d.get("linkedin", "")
        entry["Description"]      = d.get("description", "")
        entry["Type"]             = d.get("type", "Startup")
        entry["AI Domain / Tags"] = d.get("ai_tags", "")
        entry["Location"]         = "India"
        entry["Source"]           = d.get("source", "Gemini AI")
        new_companies.append(entry)

    all_companies = existing_companies + new_companies
    tprint(Fore.CYAN + f"  Gemini added {len(new_companies)} new | Total: {len(all_companies)}")

    # Step 2 + 3: Enrichment AND subject lines in parallel using multiple threads
    all_companies = enrich_parallel(all_companies, max_workers=4, batch_size=12)
    subjects = generate_subjects_parallel(all_companies, max_workers=4, batch_size=15)
    
    cold_mail = _generate_cold_mail_template()

    # Inject subjects into Notes column
    for c in all_companies:
        name = c.get("Company Name", "")
        if name in subjects and not c.get("Notes / Cold Mail Status"):
            c["Notes / Cold Mail Status"] = f"Subject: {subjects[name]}"

    tprint(Fore.GREEN + f"  [OK] Gemini pipeline complete: {len(all_companies)} companies")
    return all_companies, cold_mail
