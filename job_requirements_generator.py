"""
Internship Role & Job Requirements Generator for Bangalore AI Startups.
Uses Gemini or NVIDIA NIM to predict and generate detailed internship role requirements, 
required technical stack, interview screening focuses, and custom project ideas 
for each company in the database.
"""

import os
import sys
import re
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from google import genai
from openai import OpenAI
from colorama import Fore, Style, init

init(autoreset=True)

EXCEL_FILE = "bangalore_ai_companies_enriched.xlsx"
PROFILE_FILE = "user_profile.json"

# Load keys
def load_llm_client():
    if not os.path.exists(PROFILE_FILE):
        print(Fore.RED + f"[Error] Profile '{PROFILE_FILE}' not found! Please create it.")
        sys.exit(1)
        
    with open(PROFILE_FILE, "r", encoding="utf-8") as f:
        profile = json.load(f)
        
    gemini_key = profile["api_keys"].get("gemini_api_key")
    nim_key = profile["api_keys"].get("nvidia_api_key")
    
    if gemini_key and not "AIza" in gemini_key:
        print(Fore.GREEN + "  [Client] Loaded Gemini AI Engine.")
        return "Gemini", genai.Client(api_key=gemini_key)
    elif nim_key and not "nvapi" in nim_key:
        print(Fore.GREEN + "  [Client] Loaded NVIDIA NIM Engine.")
        return "NIM", OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=nim_key)
    else:
        # Fallback to defaults
        if gemini_key:
            return "Gemini", genai.Client(api_key=gemini_key)
        elif nim_key:
            return "NIM", OpenAI(base_url="https://integrate.api.nvidia.com/v1", api_key=nim_key)
        else:
            print(Fore.RED + "[Error] No LLM API keys found! Fill in your key in user_profile.json")
            sys.exit(1)

# Generate requirements for a batch of companies
def _generate_requirements_batch(client_type, client, batch):
    companies_str = "\n".join(
        f'- Name: {c["Company Name"]}\n  Type: {c.get("Type", "Startup")}\n  Description: {c.get("Description", "")[:120]}\n  AI Domain: {c.get("AI Domain / Tags", "")}'
        for c in batch
    )
    
    prompt = f"""You are an expert technical recruiter and lead ML engineering manager in Bangalore's AI startup ecosystem.
For each company listed below, define the exact typical internship/entry-level job requirements and screening criteria.

Return a JSON array containing one object per company. Each object must have these EXACT keys:
- "company_name": Exact name of the company
- "target_role": Likely technical role title they hire interns for (e.g. GenAI Engineer Intern, Computer Vision Intern, MLOps Intern)
- "tech_stack": Key languages, frameworks, vector databases, and tools they expect (e.g. PyTorch, FastAPI, Qdrant, HuggingFace)
- "domain_skills": Concrete technical concepts needed (e.g. RAG pipelines, fine-tuning, object detection, time-series forecasting)
- "interview_focus": What they screen for in their interview rounds (e.g. live coding, designing a vector index, model optimization)
- "standout_project_idea": A highly specific, unique portfolio project idea a B.Tech student can build to instantly impress this founder (be creative, align it with the company's core product!).

Companies list:
{companies_str}

Return ONLY a valid JSON array, do not wrap in markdown blocks.
JSON:"""

    try:
        if client_type == "Gemini":
            response = client.models.generate_content(
                model="models/gemma-4-31b-it",
                contents=prompt
            )
            raw = response.text.strip()
        else:
            resp = client.chat.completions.create(
                model="nvidia/nemotron-4-340b-instruct",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=4096,
                temperature=0.4
            )
            raw = resp.choices[0].message.content.strip()
            
        raw = re.sub(r"```(?:json)?\s*", "", raw)
        raw = re.sub(r"```", "", raw).strip()
        
        # Safe parse
        data = json.loads(raw)
        if isinstance(data, list):
            return data
        elif isinstance(data, dict):
            return [data]
    except Exception as e:
        print(Fore.RED + f"  [LLM Error] Failed batch: {e}")
        
    return []

def generate_requirements_parallel(limit=150):
    print(Fore.CYAN + Style.BRIGHT + "\n=== STEP 2: GENERATING TYPICAL INTERNSHIP JOB REQUIREMENTS ===")
    
    if not os.path.exists(EXCEL_FILE):
        print(Fore.RED + f"[Error] File '{EXCEL_FILE}' not found! Run the main scraper first.")
        sys.exit(1)
        
    client_type, client = load_llm_client()
    
    # Read the master sheet
    load_path = "india_ai_companies_enriched.xlsx" if os.path.exists("india_ai_companies_enriched.xlsx") else EXCEL_FILE
    df = pd.read_excel(load_path, sheet_name="🏢 All Companies", header=2)
    
    # We prioritize Startups, Unicorns, and Scale-ups where internships are most common
    def prioritizer(row):
        t = str(row["Type"]).lower()
        if "startup" in t or "unicorn" in t or "scale-up" in t:
            return 0
        return 1
        
    df["Priority"] = df.apply(prioritizer, axis=1)
    df_sorted = df.sort_values(by=["Priority", "Company Name"])
    companies = df_sorted.head(limit).to_dict(orient="records")
    
    print(Fore.CYAN + f"  Analyzing top {len(companies)} high-priority AI startups in India...")
    
    # Batch companies into groups of 8 to avoid hitting token limits
    batch_size = 8
    batches = [companies[i:i + batch_size] for i in range(0, len(companies), batch_size)]
    
    all_requirements = {}
    
    with ThreadPoolExecutor(max_workers=22) as pool:
        futures = {pool.submit(_generate_requirements_batch, client_type, client, b): idx 
                   for idx, b in enumerate(batches)}
                   
        for future in as_completed(futures):
            idx = futures[future]
            try:
                res_list = future.result()
                for item in res_list:
                    if isinstance(item, dict) and item.get("company_name"):
                        all_requirements[item["company_name"].lower().strip()] = item
                print(Fore.GREEN + f"  [OK] Processed batch {idx + 1}/{len(batches)} ({len(res_list)} companies)")
            except Exception as e:
                print(Fore.RED + f"  [Batch {idx} Fail] {e}")
                
    print(Fore.GREEN + f"\n  [OK] Generated typical job profiles for {len(all_requirements)} companies. Writing new sheet to spreadsheet...")
    
    # Write to Excel
    try:
        load_path = "india_ai_companies_enriched.xlsx" if os.path.exists("india_ai_companies_enriched.xlsx") else EXCEL_FILE
        wb = openpyxl.load_workbook(load_path)
        
        # Remove old sheet if it exists
        sheet_name = "📋 Internship Requirements"
        if sheet_name in wb.sheetnames:
            wb.remove(wb[sheet_name])
            
        ws = wb.create_sheet(sheet_name)
        ws.sheet_properties.tabColor = "4361ee" # Electric blue
        
        # Design Excel Headers
        ws.merge_cells("A1:F1")
        title = ws["A1"]
        title.value = "🤖 India AI Startups — Internship Roles & Interview Requirements Guide"
        title.font = Font(name="Segoe UI", bold=True, size=14, color="ffffff")
        title.fill = PatternFill(start_color="1a1a2e", end_color="1a1a2e", fill_type="solid")
        title.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 36
        
        headers = [
            "Company Name", "Typical Internship Role", 
            "Target Tech Stack", "Required Domain Concepts", 
            "Interview Technical Focus", "Stand-Out Portfolio Project Idea"
        ]
        
        for col_idx, h in enumerate(headers, start=1):
            cell = ws.cell(row=2, column=col_idx, value=h)
            cell.font = Font(name="Segoe UI", bold=True, size=11, color="ffffff")
            cell.fill = PatternFill(start_color="4361ee", end_color="4361ee", fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            border_side = Side(border_style="thin", color="ffffff")
            cell.border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)
        ws.row_dimensions[2].height = 24
        
        # Populate Data
        border_side = Side(border_style="thin", color="d0d0d0")
        thin_border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)
        
        row_idx = 3
        for comp in companies:
            c_name = comp["Company Name"]
            key = c_name.lower().strip()
            
            is_alt = (row_idx % 2 == 0)
            row_bg = "f0f4ff" if is_alt else "ffffff"
            bg_fill = PatternFill(start_color=row_bg, end_color=row_bg, fill_type="solid")
            
            # Default values if LLM failed
            role = "AI/ML Software Intern"
            stack = "Python, PyTorch, Scikit-Learn"
            skills = "Machine Learning pipelines, Data Analysis"
            interview = "Coding algorithm questions, basic ML theory"
            project = f"Build a custom ML classification tool relevant to {c_name}'s domain."
            
            if key in all_requirements:
                req = all_requirements[key]
                role = req.get("target_role", role)
                stack = req.get("tech_stack", stack)
                skills = req.get("domain_skills", skills)
                interview = req.get("interview_focus", interview)
                project = req.get("standout_project_idea", project)
                
            # Clean values (coerce list to comma-joined string)
            def clean_val(v):
                if isinstance(v, list): return ", ".join(str(x) for x in v)
                return str(v)
                
            ws.cell(row=row_idx, column=1, value=c_name).font = Font(name="Segoe UI", bold=True, size=10)
            ws.cell(row=row_idx, column=2, value=clean_val(role)).font = Font(name="Segoe UI", size=10)
            ws.cell(row=row_idx, column=3, value=clean_val(stack)).font = Font(name="Segoe UI", size=10)
            ws.cell(row=row_idx, column=4, value=clean_val(skills)).font = Font(name="Segoe UI", size=10)
            ws.cell(row=row_idx, column=5, value=clean_val(interview)).font = Font(name="Segoe UI", size=10)
            ws.cell(row=row_idx, column=6, value=clean_val(project)).font = Font(name="Segoe UI", size=10)
            
            for col in range(1, 7):
                c_cell = ws.cell(row=row_idx, column=col)
                c_cell.fill = bg_fill
                c_cell.border = thin_border
                c_cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
                
            ws.row_dimensions[row_idx].height = 42 # generous spacing for text wrap
            row_idx += 1
            
        # Set Widths
        col_widths = [22, 24, 28, 28, 28, 48]
        for idx, w in enumerate(col_widths, start=1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(idx)].width = w
            
        ws.freeze_panes = "A3"
        
        try:
            wb.save(EXCEL_FILE)
            safe_sheet_name = sheet_name.encode('ascii', 'ignore').decode('ascii').strip()
            print(Fore.GREEN + Style.BRIGHT + f"  [Spreadsheet] Successfully added sheet '{safe_sheet_name}' with job role details for {len(companies)} companies!")
        except PermissionError:
            alternative_file = EXCEL_FILE.replace(".xlsx", "_enriched.xlsx")
            wb.save(alternative_file)
            safe_sheet_name = sheet_name.encode('ascii', 'ignore').decode('ascii').strip()
            print(Fore.YELLOW + Style.BRIGHT + f"  [WARNING] Permission denied on {EXCEL_FILE} (it is currently open in Excel). Saved as {alternative_file} instead!")
    except Exception as e:
        print(Fore.RED + f"  [Spreadsheet Error] Failed to write back to Excel: {e}")

if __name__ == "__main__":
    generate_requirements_parallel(limit=150)
