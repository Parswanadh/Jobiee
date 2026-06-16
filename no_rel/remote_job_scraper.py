import os
import sys
import json
import time
import re
import requests
from bs4 import BeautifulSoup
import pandas as pd
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from colorama import Fore, Style, init
from collections import Counter

init(autoreset=True)

OUTPUT_EXCEL = "remote_ai_jobs.xlsx"
OUTPUT_MD = "remote_jobs_analysis.md"
ARTIFACT_DIR = os.path.join(os.path.expanduser("~"), ".gemini", "antigravity-cli", "brain", "643ab40b-3c0d-4b8f-88bd-1f579c782cc6")

def clean_html(html_str):
    if not html_str:
        return ""
    soup = BeautifulSoup(html_str, "lxml")
    return soup.get_text(separator=" ", strip=True)

def extract_tech_stack(text):
    text_lower = text.lower()
    tech_tools = {
        "Python": r'\bpython\b',
        "PyTorch": r'\bpytorch\b',
        "TensorFlow": r'\btensorflow\b',
        "Verilog": r'\bverilog\b',
        "VHDL": r'\bvhdl\b',
        "FastAPI": r'\bfastapi\b',
        "LangGraph": r'\blanggraph\b',
        "LangChain": r'\blangchain\b',
        "ChromaDB": r'\bchromadb\b',
        "FAISS": r'\bfaiss\b',
        "Redis": r'\bredis\b',
        "PostgreSQL": r'\bpostgresql\b|\bpostgres\b',
        "SQLite": r'\bsqlite\b',
        "React": r'\breact\b|\breact\.js\b',
        "C/C++": r'\bc\+\+|\bc\b',
        "Docker": r'\bdocker\b',
        "CUDA": r'\bcuda\b',
        "ONNX": r'\bonnx\b|\bonnx runtime\b',
        "HuggingFace": r'\bhuggingface\b|\bhugging face\b',
        "Git": r'\bgit\b|\bgithub\b',
        "SQL": r'\bsql\b',
        "Groq": r'\bgroq\b',
        "Ollama": r'\bollama\b',
        "Nginx": r'\bnginx\b'
    }
    extracted = []
    for name, pattern in tech_tools.items():
        if re.search(pattern, text_lower):
            extracted.append(name)
    return extracted

def calculate_compatibility(title, desc_text, tech_stack):
    title_lower = title.lower()
    desc_lower = desc_text.lower()
    
    score = 50.0
    
    # 1. Hardware/RTL boosts (Rarest & most valuable co-design match)
    hw_kws = ['rtl', 'verilog', 'vhdl', 'fpga', 'silicon', 'hardware accelerator', 'digital design', 'co-design', 'soc', 'system-on-chip', 'asic', 'semiconductor', 'vlsi']
    hw_match = any(kw in title_lower or kw in desc_lower for kw in hw_kws)
    if hw_match:
        score += 35
        
    # 2. Generative AI/Agent boosts
    agent_kws = ['agent', 'langgraph', 'llm', 'generative ai', 'genai', 'rag', 'conversational', 'nlp', 'vector db', 'chatgpt', 'openai', 'claude', 'prompt engineering']
    agent_match = any(kw in title_lower or kw in desc_lower for kw in agent_kws)
    if agent_match:
        score += 20
        
    # 3. Core ML boosts
    ml_kws = ['machine learning', 'ml ', 'deep learning', 'pytorch', 'tensorflow', 'model architecture', 'neural network', 'distillation', 'quantization', 'transformers', 'huggingface']
    ml_match = any(kw in title_lower or kw in desc_lower for kw in ml_kws)
    if ml_match:
        score += 15
        
    # 4. Standard developer skills match
    if "Python" in tech_stack: score += 5
    if "C/C++" in tech_stack: score += 5
    if "FastAPI" in tech_stack: score += 5
    if "LangGraph" in tech_stack: score += 5
    if "PyTorch" in tech_stack: score += 5
    
    # 5. Classify role type
    if hw_match:
        role_type = "Hardware / RTL Co-Design"
    elif agent_match:
        role_type = "Generative AI & Agent Systems"
    elif ml_match:
        role_type = "General ML / Deep Learning"
    elif "FastAPI" in tech_stack or "Python" in tech_stack:
        role_type = "Full-Stack / Python Backend"
    else:
        role_type = "General Remote Developer"
        score -= 15 # Penalize general dev roles that have no AI or hardware crossover
        
    return min(100.0, max(0.0, score)), role_type

def standardize_location(loc_str):
    if not loc_str:
        return "Worldwide"
    loc = loc_str.strip().lower()
    if "india" in loc:
        return "India"
    elif "worldwide" in loc or "anywhere" in loc or "global" in loc:
        return "Worldwide"
    elif "united states" in loc or "usa" in loc or "us " in loc or "america" in loc:
        return "United States"
    elif "canada" in loc:
        return "Canada"
    elif "europe" in loc or "eu " in loc or "uk" in loc or "united kingdom" in loc or "germany" in loc or "france" in loc:
        return "Europe / UK"
    else:
        return loc_str.strip()

def scrape_remotive_jobs():
    print(Fore.CYAN + "[Remotive] Fetching active remote jobs...")
    url = "https://remotive.com/api/remote-jobs"
    try:
        resp = requests.get(url, timeout=15)
        if resp.status_code == 200:
            jobs = resp.json().get("jobs", [])
            print(Fore.GREEN + f"[Remotive] Successfully fetched {len(jobs)} active jobs.")
            return jobs
    except Exception as e:
        print(Fore.RED + f"[Remotive Error] Failed to fetch: {e}")
    return []

def scrape_weworkremotely_jobs():
    print(Fore.CYAN + "[WeWorkRemotely] Parsing public RSS feed...")
    # Fetch programming remote jobs feed
    url = "https://weworkremotely.com/categories/remote-programming-jobs.rss"
    jobs = []
    try:
        resp = requests.get(url, timeout=15)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "xml")
            items = soup.find_all("item")
            print(Fore.GREEN + f"[WeWorkRemotely] Parsed {len(items)} items from feed.")
            for item in items:
                title = item.find("title").text if item.find("title") else "Programming Role"
                link = item.find("link").text if item.find("link") else "https://weworkremotely.com"
                desc = item.find("description").text if item.find("description") else ""
                category = item.find("category").text if item.find("category") else "Programming"
                
                # WWR titles usually look like: "Company: Job Title"
                comp_name = "WeWorkRemotely Employer"
                job_title = title
                if ":" in title:
                    parts = title.split(":", 1)
                    comp_name = parts[0].strip()
                    job_title = parts[1].strip()
                    
                jobs.append({
                    "id": link,
                    "url": link,
                    "title": job_title,
                    "company_name": comp_name,
                    "category": category,
                    "candidate_required_location": "Worldwide",
                    "description": desc
                })
    except Exception as e:
        print(Fore.RED + f"[WeWorkRemotely Error] Feed parsing failed: {e}")
    return jobs

def parse_and_enrich_jobs(raw_jobs):
    enriched = []
    seen_keys = set()
    
    for job in raw_jobs:
        title = job.get("title", "Remote Engineer")
        company = job.get("company_name", "AI Startup")
        
        # Deduplicate by normalize title + company
        key = f"{title.lower().strip()}|{company.lower().strip()}"
        if key in seen_keys:
            continue
        seen_keys.add(key)
        
        desc_raw = job.get("description", "")
        desc_clean = clean_html(desc_raw)
        
        # Check relevance
        combined_text = (title + " " + desc_clean).lower()
        relevance_kws = ['software', 'engineer', 'developer', 'ml', 'ai', 'artificial intelligence', 'machine learning', 'hardware', 'rtl', 'verilog', 'vhdl', 'fpga', 'data', 'coder', 'programmer', 'python', 'pytorch']
        if not any(kw in combined_text for kw in relevance_kws):
            continue
            
        tech_stack = extract_tech_stack(title + " " + desc_clean)
        comp_score, role_type = calculate_compatibility(title, desc_clean, tech_stack)
        
        # Filter out extremely low matching non-tech or general IT roles
        if comp_score < 40.0:
            continue
            
        loc_raw = job.get("candidate_required_location", "Worldwide")
        loc_std = standardize_location(loc_raw)
        
        enriched.append({
            "Job Title": title,
            "Company Name": company,
            "Location": loc_raw,
            "Geographic Segment": loc_std,
            "Role Type": role_type,
            "Compatibility Score": comp_score,
            "Target Tech Stack": ", ".join(tech_stack) if tech_stack else "Python",
            "Job Details Link": job.get("url", "https://remotive.com"),
            "Description Snippet": desc_clean[:220] + "..." if len(desc_clean) > 220 else desc_clean,
            "Source": "Remotive API" if "remotive" in job.get("url", "") else "WeWorkRemotely RSS"
        })
        
    # Sort by Compatibility Score descending
    enriched.sort(key=lambda x: x["Compatibility Score"], reverse=True)
    return enriched

def export_to_excel_formatted(jobs_list):
    print(Fore.CYAN + f"\nExporting {len(jobs_list)} enriched remote jobs to formatted Excel sheet...")
    
    # 1. Sheet 1: All Remote Jobs
    df_all = pd.DataFrame(jobs_list)
    
    # 2. Sheet 2: Group by Location (India first, then others)
    india_jobs = [j for j in jobs_list if j["Geographic Segment"] == "India"]
    worldwide_jobs = [j for j in jobs_list if j["Geographic Segment"] == "Worldwide"]
    us_jobs = [j for j in jobs_list if j["Geographic Segment"] == "United States"]
    canada_jobs = [j for j in jobs_list if j["Geographic Segment"] == "Canada"]
    europe_jobs = [j for j in jobs_list if j["Geographic Segment"] == "Europe / UK"]
    others_jobs = [j for j in jobs_list if j["Geographic Segment"] not in ("India", "Worldwide", "United States", "Canada", "Europe / UK")]
    
    grouped_list = india_jobs + worldwide_jobs + us_jobs + canada_jobs + europe_jobs + others_jobs
    df_grouped = pd.DataFrame(grouped_list)
    
    # 3. Sheet 3: Tech Stack demand
    tech_all = []
    for j in jobs_list:
        for t in j["Target Tech Stack"].split(", "):
            if t and t != "":
                tech_all.append(t)
    tech_counts = Counter(tech_all).most_common()
    df_tech = pd.DataFrame(tech_counts, columns=["Tech Stack Tool", "Job Demand Count"])
    
    # Write using openpyxl for premium formatting
    with pd.ExcelWriter(OUTPUT_EXCEL, engine="openpyxl") as writer:
        df_all.to_excel(writer, sheet_name="📋 Remote AI & Hardware Jobs", index=False, startrow=2)
        df_grouped.to_excel(writer, sheet_name="📊 By Country", index=False, startrow=2)
        df_tech.to_excel(writer, sheet_name="🛠️ In-Demand Tech Skills", index=False, startrow=2)
        
        # Styles
        wb = writer.book
        
        # Header configurations
        header_fill = PatternFill(start_color="1f2937", end_color="1f2937", fill_type="solid") # dark slate
        header_font = Font(name="Segoe UI", size=11, bold=True, color="ffffff")
        
        banner_fill = PatternFill(start_color="eff6ff", end_color="eff6ff", fill_type="solid") # light blue
        banner_font = Font(name="Segoe UI", size=12, bold=True, color="1e40af")
        
        border_thin = Border(
            left=Side(style='thin', color='e5e7eb'),
            right=Side(style='thin', color='e5e7eb'),
            top=Side(style='thin', color='e5e7eb'),
            bottom=Side(style='thin', color='e5e7eb')
        )
        
        green_fill = PatternFill(start_color="d4edda", end_color="d4edda", fill_type="solid")
        green_font = Font(name="Segoe UI", bold=True, color="155724")
        
        blue_fill = PatternFill(start_color="dbeafe", end_color="dbeafe", fill_type="solid")
        blue_font = Font(name="Segoe UI", bold=True, color="1e40af")
        
        for name in wb.sheetnames:
            ws = wb[name]
            
            # Setup instructions banner in Row 0-1
            ws.merge_cells("A1:J1" if name != "🛠️ In-Demand Tech Skills" else "A1:B1")
            cell = ws["A1"]
            if name == "📋 Remote AI & Hardware Jobs":
                cell.value = "🚀 Personal Remote AI/ML & RTL Hardware Co-Design Remote Job Opportunities"
            elif name == "📊 By Country":
                cell.value = "🌍 Geographic Segments: Sorted beginning with India, then Worldwide and different Countries"
            else:
                cell.value = "🛠️ Top In-Demand Remote Tech stack tools mapped from descriptions"
            cell.fill = banner_fill
            cell.font = banner_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            ws.row_dimensions[1].height = 30
            
            # Format Headers
            ws.row_dimensions[3].height = 25
            for col in range(1, ws.max_column + 1):
                c = ws.cell(row=3, column=col)
                c.fill = header_fill
                c.font = header_font
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                
            # Format data rows
            for row in range(4, ws.max_row + 1):
                ws.row_dimensions[row].height = 20
                for col in range(1, ws.max_column + 1):
                    c = ws.cell(row=row, column=col)
                    c.border = border_thin
                    c.alignment = Alignment(vertical="center")
                    c.font = Font(name="Segoe UI", size=10)
                    
                    # Highlight Compatibility Score column (column 6 in Sheet 1 & 2)
                    if name in ("📋 Remote AI & Hardware Jobs", "📊 By Country") and col == 6:
                        val = c.value
                        if val and isinstance(val, (int, float)):
                            if val >= 85:
                                c.fill = green_fill
                                c.font = green_font
                            else:
                                c.fill = blue_fill
                                c.font = blue_font
                            c.alignment = Alignment(horizontal="center", vertical="center")
                            
                    # Highlight Geographic segment 'India' in sheet 2
                    if name == "📊 By Country" and col == 4:
                        if c.value == "India":
                            c.fill = green_fill
                            c.font = green_font
                            
            # Auto-fit columns
            for col in ws.columns:
                max_len = 0
                for c in col:
                    if c.row > 1 and c.value:
                        max_len = max(max_len, len(str(c.value)))
                col_letter = openpyxl.utils.get_column_letter(col[0].column)
                ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 40)
                
    print(Fore.GREEN + Style.BRIGHT + f"[Excel] Successfully exported formatted database to: {OUTPUT_EXCEL}")

def generate_markdown_report(jobs_list):
    india_jobs = [j for j in jobs_list if j["Geographic Segment"] == "India"]
    worldwide_jobs = [j for j in jobs_list if j["Geographic Segment"] == "Worldwide"]
    hardware_jobs = [j for j in jobs_list if "Hardware" in j["Role Type"]]
    agent_jobs = [j for j in jobs_list if "Agent" in j["Role Type"]]
    general_ml = [j for j in jobs_list if "ML / Deep Learning" in j["Role Type"]]
    
    md = f"""# 🌍 Global Remote AI & Hardware Jobs Scraper Analysis

This analysis maps active remote job listings scraped globally, categorized by compatibility with your professional ECE RTL and Generative AI/Agent portfolio.

---

## 📊 Summary Metrics
* **Total Remote Openings Analyzed**: **{len(jobs_list)}**
* **Direct Match for India Segment**: **{len(india_jobs)}**
* **Worldwide / Anywhere Segment**: **{len(worldwide_jobs)}**
* **Top-Tier Hardware / RTL Co-Design matches**: **{len(hardware_jobs)}**
* **Stateful Generative AI & Agent Systems matches**: **{len(agent_jobs)}**
* **General Deep Learning & ML Research matches**: **{len(general_ml)}**

---

## 🌍 Geographic Match breakdown

### 🇮🇳 Segment 1: Remote Jobs in India
"""
    if not india_jobs:
        md += "_No active specialized India remote listings found in this sweep._\n"
    else:
        md += "| # | Job Title | Company | Role Category | Compatibility | Tech Stack | Apply |\n"
        md += "|---|---|---|---|---|---|---|\n"
        for i, j in enumerate(india_jobs[:10], 1):
            md += f"| {i} | **{j['Job Title']}** | {j['Company Name']} | `{j['Role Type']}` | **{j['Compatibility Score']}%** | {j['Target Tech Stack']} | [View]({j['Job Details Link']}) |\n"
            
    md += """
### 🌐 Segment 2: Worldwide / Anywhere Remote
"""
    if not worldwide_jobs:
        md += "_No active worldwide listings found in this sweep._\n"
    else:
        md += "| # | Job Title | Company | Geographic Scope | Compatibility | Tech Stack | Apply |\n"
        md += "|---|---|---|---|---|---|---|\n"
        for i, j in enumerate(worldwide_jobs[:15], 1):
            md += f"| {i} | **{j['Job Title']}** | {j['Company Name']} | {j['Location']} | **{j['Compatibility Score']}%** | {j['Target Tech Stack']} | [View]({j['Job Details Link']}) |\n"

    md += """
---

## 🛠️ Highest Demanded Remote Tech Stack Tools
"""
    tech_all = []
    for j in jobs_list:
        for t in j["Target Tech Stack"].split(", "):
            if t and t != "":
                tech_all.append(t)
    tech_counts = Counter(tech_all).most_common(12)
    
    md += "| Rank | Tech Stack Tool | Job Demand Count |\n"
    md += "|---|---|---|\n"
    for i, (tool, count) in enumerate(tech_counts, 1):
        md += f"| {i} | `{tool}` | **{count}** jobs |\n"
        
    md += "\n\n_Note: Detailed geographic mappings and snippets are fully structured inside your local Excel database: [remote_ai_jobs.xlsx](file:///D:/projects/scripts/bangalore_ai_scraper/remote_ai_jobs.xlsx)_"

    # Save locally
    with open(OUTPUT_MD, "w", encoding="utf-8") as f:
        f.write(md)
    print(Fore.GREEN + f"[Markdown] Saved local analysis to: {OUTPUT_MD}")
    
    # Save as artifact
    try:
        artifact_path = os.path.join(ARTIFACT_DIR, "remote_jobs_analysis.md")
        with open(artifact_path, "w", encoding="utf-8") as f:
            f.write(md)
        print(Fore.GREEN + f"[Artifact] Saved persistent report artifact to: {artifact_path}")
    except Exception as ae:
        print("Artifact write failed:", ae)

def main():
    print(Fore.CYAN + Style.BRIGHT + "=== GLOBAL REMOTE JOB SCRAPER ENGINE ===")
    
    # 1. Fetch raw listings from multiple sources
    remotive_raw = scrape_remotive_jobs()
    wwr_raw = scrape_weworkremotely_jobs()
    
    all_raw = remotive_raw + wwr_raw
    print(Fore.GREEN + f"Fetched a combined total of {len(all_raw)} raw listings. Running deduplication & parsing...")
    
    # 2. Enrich, score, and filter
    enriched_jobs = parse_and_enrich_jobs(all_raw)
    print(Fore.GREEN + f"Deduplicated and filtered down to {len(enriched_jobs)} highly matching remote engineering listings.")
    
    if not enriched_jobs:
        print(Fore.RED + "[-] No relevant jobs found. Exiting.")
        return
        
    # 3. Export to Excel
    export_to_excel_formatted(enriched_jobs)
    
    # 4. Generate Markdown report
    generate_markdown_report(enriched_jobs)
    
    print(Fore.CYAN + Style.BRIGHT + "\n=== REMOTE SCRAPER PIPELINE RUN COMPLETED ===")

if __name__ == "__main__":
    main()
