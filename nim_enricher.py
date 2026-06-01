"""
Parallel NVIDIA NIM enrichment layer.
All 6 discovery prompts + enrichment batches + cold mail fire simultaneously.
Uses ThreadPoolExecutor across 22 CPU cores.
"""

import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import concurrent.futures
from openai import OpenAI
from colorama import Fore, init
from config import (
    NIM_API_KEY, NIM_BASE_URL,
    NIM_DISCOVERY_MODEL, NIM_ENRICH_MODEL,
    NIM_COLDMAIL_MODEL, NIM_INDIA_MODEL,
    EXCEL_COLUMNS,
)

init(autoreset=True)

# NIM client — OpenAI-compatible, thread-safe
nim = OpenAI(base_url=NIM_BASE_URL, api_key=NIM_API_KEY)

_print_lock = threading.Lock()

def tprint(*args, **kwargs):
    with _print_lock:
        print(*args, **kwargs)


def _call_nim(model: str, prompt: str, max_tokens: int = 4096, temperature: float = 0.3) -> str:
    try:
        resp = nim.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        tprint(Fore.RED + f"  [NIM Error] {model.split('/')[-1]}: {e}")
        return ""


def _parse_json(text: str) -> list | dict:
    text = re.sub(r"```(?:json)?\s*", "", text)
    text = re.sub(r"```", "", text).strip()
    for pat in [r"\[.*\]", r"\{.*\}"]:
        m = re.search(pat, text, re.DOTALL)
        if m:
            try:
                r = json.loads(m.group())
                return r
            except Exception:
                pass
    try:
        return json.loads(text)
    except Exception:
        return []


def _norm(v) -> str:
    if isinstance(v, list): return ", ".join(str(x) for x in v)
    if isinstance(v, dict): return str(v)
    if v is None: return ""
    return str(v)


# ─── NIM Discovery Prompts ────────────────────────────────────────────────────
NIM_PROMPTS = [
    {
        "focus": "AI B2B SaaS startups",
        "model": NIM_DISCOVERY_MODEL,
        "prompt": """List 35 AI-native B2B SaaS startups in India (2019-2025). Include hubs like Bangalore, Hyderabad, Pune, Mumbai, Chennai, Delhi NCR.
Building: AI agents, LLM apps, vertical AI, AI copilots, AI automation.
Return ONLY a JSON array: name, website, linkedin, description, type, ai_tags
type="Startup". Only real Indian companies. ONLY JSON."""
    },
    {
        "focus": "AI Infrastructure and MLOps",
        "model": NIM_DISCOVERY_MODEL,
        "prompt": """List 25 AI infrastructure, MLOps, data platform companies in India (Bangalore, Pune, Hyderabad, Delhi NCR, Mumbai).
Model training, vector DBs, data labeling, AI monitoring, GPU cloud, ML pipelines.
Return ONLY a JSON array: name, website, linkedin, description, type, ai_tags
type="AI Infrastructure" or "MLOps". ONLY JSON."""
    },
    {
        "focus": "Cybersecurity AI",
        "model": NIM_DISCOVERY_MODEL,
        "prompt": """List 20 AI-powered cybersecurity companies in India.
AI for threat detection, SecOps, identity, fraud prevention, network security.
Return ONLY a JSON array: name, website, linkedin, description, type, ai_tags
type="AI Security". ONLY JSON."""
    },
    {
        "focus": "India-focused and Indic language AI",
        "model": NIM_INDIA_MODEL,
        "prompt": """List 20 companies in India working on:
- Indian language AI / Indic NLP / Bharat AI products
- AI for Indian government, agriculture, logistics, SMB market
- Vernacular content AI, regional language models
Return ONLY a JSON array: name, website, linkedin, description, type, ai_tags. ONLY JSON."""
    },
    {
        "focus": "AI consulting and services with strong ML teams",
        "model": NIM_ENRICH_MODEL,
        "prompt": """List 25 AI consulting, data science, ML engineering firms in India (Bangalore, Pune, Hyderabad, Delhi NCR, Mumbai).
Known for technical AI/ML teams, not just IT outsourcing.
Custom AI dev, model fine-tuning, AI integration.
Return ONLY a JSON array: name, website, linkedin, description, type, ai_tags
type="AI Services". ONLY JSON."""
    },
    {
        "focus": "Recently funded stealth AI startups 2023-2025",
        "model": NIM_DISCOVERY_MODEL,
        "prompt": """List 20 recently funded (2023-2025) or stealth AI startups in India (Bangalore, Hyderabad, Pune, Mumbai, Delhi NCR, Chennai).
Angel/seed/pre-seed funded. GenAI, Agentic AI, AI-first products.
Return ONLY a JSON array: name, website, linkedin, description, type, ai_tags
type="Early Stage". ONLY JSON."""
    },
]


def _run_nim_discovery(task: dict) -> tuple[str, list]:
    """Run one NIM discovery prompt."""
    focus = task["focus"]
    model = task["model"]
    raw = _call_nim(model, task["prompt"], max_tokens=6000)
    if not raw:
        return focus, []

    companies = _parse_json(raw)
    if not isinstance(companies, list):
        companies = []

    normalized = []
    for c in companies:
        if isinstance(c, dict) and c.get("name"):
            normalized.append({
                "name":        _norm(c.get("name", "")),
                "website":     _norm(c.get("website", "")),
                "linkedin":    _norm(c.get("linkedin", "")),
                "description": _norm(c.get("description", "")),
                "type":        _norm(c.get("type", "Startup")) or "Startup",
                "ai_tags":     _norm(c.get("ai_tags", "")),
                "source":      f"NIM {model.split('/')[-1]} ({focus})",
            })
    return focus, normalized


def nim_discover_parallel(max_workers: int = 6) -> list:
    """Fire all NIM discovery prompts simultaneously."""
    tprint(Fore.CYAN + f"\n[NIM] Firing {len(NIM_PROMPTS)} discovery prompts in parallel "
           f"({max_workers} threads, {len(set(t['model'] for t in NIM_PROMPTS))} models)...")

    all_found = []
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(_run_nim_discovery, t): t["focus"] for t in NIM_PROMPTS}
        for future in as_completed(futures):
            focus = futures[future]
            try:
                _, companies = future.result()
                tprint(Fore.GREEN + f"  [OK] {len(companies):>3} companies <- NIM: {focus}")
                all_found.extend(companies)
            except Exception as e:
                tprint(Fore.RED + f"  [ERR] NIM {focus}: {e}")

    tprint(Fore.GREEN + f"  [NIM] Discovery done: {len(all_found)} entries")
    return all_found


# ─── Parallel NIM Enrichment (Mistral Large 675B) ─────────────────────────────
def _nim_enrich_batch(batch: list, batch_idx: int) -> dict:
    names_str = "\n".join(f"- {c['Company Name']}" for c in batch)
    prompt = f"""For each AI company in India below, return accurate data.
JSON array, each object: name, website, linkedin, description, email_domain, ai_tags,
careers_url, company_size (e.g. "11-50"), internship_friendly ("Yes"/"No")
Empty string if unknown. ONLY JSON array.

Companies:
{names_str}"""

    raw = _call_nim(NIM_ENRICH_MODEL, prompt, max_tokens=5000, temperature=0.1)
    if not raw:
        return {}

    items = _parse_json(raw)
    result = {}
    if isinstance(items, list):
        for item in items:
            if isinstance(item, dict) and item.get("name"):
                result[item["name"].lower().strip()] = item
    return result


def nim_enrich_parallel(companies: list, max_workers: int = 10, batch_size: int = 12) -> list:
    """Enrich all companies with Mistral Large in parallel batches."""
    to_enrich = [c for c in companies
                 if not c.get("Website") or not c.get("Description")]

    tprint(Fore.CYAN + f"\n[NIM] Enriching {len(to_enrich)} companies with "
           f"{NIM_ENRICH_MODEL.split('/')[-1]} ({max_workers} threads)...")

    if not to_enrich:
        return companies

    capped = to_enrich[:84]
    batches = [capped[i:i + batch_size] for i in range(0, len(capped), batch_size)]

    enriched_map = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(_nim_enrich_batch, b, i): i for i, b in enumerate(batches)}
        for future in as_completed(futures):
            idx = futures[future]
            try:
                r = future.result()
                enriched_map.update(r)
                tprint(Fore.GREEN + f"  [OK] NIM enrich batch {idx+1}/{len(batches)} "
                       f"({len(r)} entries)")
            except Exception as e:
                tprint(Fore.RED + f"  [ERR] NIM enrich batch {idx}: {e}")

    # Merge
    for c in companies:
        key = c.get("Company Name", "").lower().strip()
        if key in enriched_map:
            e = enriched_map[key]
            if not c.get("Website")          and e.get("website"):      c["Website"]           = _norm(e["website"])
            if not c.get("LinkedIn URL")     and e.get("linkedin"):     c["LinkedIn URL"]      = _norm(e["linkedin"])
            if not c.get("Description")      and e.get("description"):  c["Description"]       = _norm(e["description"])
            if not c.get("AI Domain / Tags") and e.get("ai_tags"):      c["AI Domain / Tags"]  = _norm(e["ai_tags"])
            if not c.get("Email (if found)") and e.get("email_domain"): c["Email (if found)"]  = _norm(e["email_domain"])
            if not c.get("Internship / Jobs Link") and e.get("careers_url"): c["Internship / Jobs Link"] = _norm(e["careers_url"])
            size     = _norm(e.get("company_size", ""))
            friendly = _norm(e.get("internship_friendly", ""))
            if (size or friendly) and "Size:" not in c.get("Notes / Cold Mail Status", ""):
                existing = c.get("Notes / Cold Mail Status", "")
                c["Notes / Cold Mail Status"] = (
                    (existing + " | " if existing else "") + f"Size:{size} Intern:{friendly}"
                )

    tprint(Fore.GREEN + f"  [OK] NIM enrichment merged: {len(enriched_map)} companies")
    return companies


# ─── India Insights (Sarvam-M) ───────────────────────────────────────────────
def _nim_india_insights_batch(batch: list) -> dict:
    names_str = "\n".join(f"- {c['Company Name']}" for c in batch)
    prompt = f"""You are an expert on India's AI startup ecosystem.
For each startup below, give a 1-sentence insider tip for a B.Tech student trying to get an internship.
What's special about their culture / hiring? How to stand out?
Return ONLY a JSON object: {{"Company Name": "tip"}}

Companies:
{names_str}"""

    raw = _call_nim(NIM_INDIA_MODEL, prompt, max_tokens=2000, temperature=0.5)
    if not raw:
        return {}
    raw = re.sub(r"```(?:json)?\s*", "", raw)
    raw = re.sub(r"```", "", raw).strip()
    try:
        result = json.loads(raw)
        return result if isinstance(result, dict) else {}
    except Exception:
        return {}


def nim_india_insights_parallel(companies: list, max_workers: int = 4) -> dict:
    """Run Sarvam-M India insights in parallel batches."""
    startups = [c for c in companies if "startup" in c.get("Type", "").lower()][:40]
    if not startups:
        return {}

    batches = [startups[i:i+10] for i in range(0, len(startups), 10)]
    tprint(Fore.CYAN + f"\n[NIM] India insights with Sarvam-M "
           f"({len(batches)} batches, {max_workers} threads)...")

    all_insights = {}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(_nim_india_insights_batch, b) for b in batches]
        for future in as_completed(futures):
            try:
                all_insights.update(future.result())
            except Exception as e:
                tprint(Fore.RED + f"  [ERR] Sarvam: {e}")

    tprint(Fore.GREEN + f"  [OK] India insights: {len(all_insights)} companies")
    return all_insights


# ─── Cold Mail Pack (Nemotron 340B) ──────────────────────────────────────────
def nim_generate_cold_mail_pack() -> str:
    tprint(Fore.CYAN + f"\n[NIM] Writing 3-variant cold mail pack with Nemotron-340B...")
    prompt = """Write a complete cold email pack for a B.Tech 2nd year Indian student
seeking AI/ML internships (remote or onsite) at Indian companies.

3 VARIANTS:
VARIANT A: Early-stage startups (founder reads directly) — casual, punchy, bold, <150 words
VARIANT B: Mid-size companies with HR — professional but personalized, <170 words
VARIANT C: MNC AI labs / research offices — formal, research-angle, <180 words

Each variant:
SUBJECT: [compelling subject line]
BODY: [full email with [PLACEHOLDER] for: Company, Specific_Work, College, Project1, Project2, Skills, Name, LinkedIn, Phone]

Make them genuinely excellent. A real student's career depends on these."""
    return _call_nim(NIM_COLDMAIL_MODEL, prompt, max_tokens=3000, temperature=0.75)


# ─── Main NIM Pipeline ────────────────────────────────────────────────────────
def run_nim_enrichment(companies: list) -> tuple[list, str]:
    """Full parallel NIM enrichment pipeline."""
    CPU_WORKERS = min(20, 22)

    seen_keys = {c.get("Company Name", "").lower().strip() for c in companies}

    # PARALLEL: Discovery + Cold Mail simultaneously (both are I/O bound)
    tprint(Fore.CYAN + "\n[NIM] Launching discovery + cold mail generation simultaneously...")
    with ThreadPoolExecutor(max_workers=2) as meta:
        disc_future = meta.submit(nim_discover_parallel, len(NIM_PROMPTS))
        mail_future = meta.submit(nim_generate_cold_mail_pack)

        discovered   = disc_future.result()
        cold_mail    = mail_future.result()

    # Merge new companies
    new_count = 0
    for d in discovered:
        name = d.get("name", "").strip()
        key  = name.lower().strip()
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
        entry["Source"]           = d.get("source", "NIM")
        companies.append(entry)
        new_count += 1
    tprint(Fore.CYAN + f"  NIM added {new_count} new companies. Total: {len(companies)}")

    # PARALLEL: Enrichment + India insights simultaneously
    tprint(Fore.CYAN + "\n[NIM] Running enrichment + India insights simultaneously...")
    with ThreadPoolExecutor(max_workers=2) as meta:
        enrich_future  = meta.submit(nim_enrich_parallel, companies, CPU_WORKERS, 12)
        insights_future = meta.submit(nim_india_insights_parallel, companies, 4)

        companies = enrich_future.result()
        insights  = insights_future.result()

    # Inject India tips
    for c in companies:
        name = c.get("Company Name", "")
        if name in insights:
            tip = insights[name]
            existing = c.get("Notes / Cold Mail Status", "")
            if tip and "Tip:" not in existing:
                c["Notes / Cold Mail Status"] = (
                    (existing + " | " if existing else "") + f"Tip: {tip}"
                )

    return companies, cold_mail
