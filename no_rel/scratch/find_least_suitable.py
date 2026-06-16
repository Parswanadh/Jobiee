import pandas as pd
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

excel_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "bangalore_ai_companies_enriched.xlsx"))
df = pd.read_excel(excel_path, sheet_name="🏢 All Companies", skiprows=2)

# Clean column names
df.columns = [c.strip() for c in df.columns]

print("Total companies loaded:", len(df))

# Standardize text for analysis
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

least_suitable_list = []

for idx, row in df.iterrows():
    name = row['Company Name']
    c_type = row['Type']
    desc = row['Description']
    tags = row['AI Domain / Tags']
    
    # Filter out empty or duplicate rows or community headers
    if not name or name.strip() == "" or "Use the 'Notes" in name or "Company Name" in name:
        continue
    if "community" in c_type.lower() or "ecosystem" in desc.lower() or "networking" in tags.lower():
        # Community platforms aren't really companies hiring technical staff
        continue

    score = 50.0
    mismatch_reasons = []
    
    # Analyze Hardware Match
    hw_match = False
    for kw in hardware_keywords:
        if kw in desc.lower() or kw in tags.lower() or kw in c_type.lower():
            score += 25
            hw_match = True
            break
            
    # Analyze Agent Match
    agent_match = False
    for kw in agent_keywords:
        if kw in desc.lower() or kw in tags.lower() or kw in c_type.lower():
            score += 15
            agent_match = True
            break
            
    # Analyze EdTech Mismatch
    is_edtech = False
    for kw in edtech_keywords:
        if kw in desc.lower() or kw in tags.lower() or kw in c_type.lower():
            score -= 25
            is_edtech = True
            mismatch_reasons.append("EdTech focus: Concentrated on student curricula, tutoring platforms, or courseware which lacks advanced digital design or deep ML engineering.")
            break
            
    # Analyze CRM/SaaS/HR Mismatch
    is_sales_saas = False
    for kw in sales_saas_keywords:
        if kw in desc.lower() or kw in tags.lower() or kw in c_type.lower():
            score -= 20
            is_sales_saas = True
            mismatch_reasons.append("Enterprise Operations/SaaS: Focus is on standard sales enablement, salon management, HR administration, or customer loyalty databases rather than deep tech co-design.")
            break
            
    # Analyze Consultancy/Services Mismatch
    is_consultancy = False
    for kw in consultancy_keywords:
        if kw in desc.lower() or kw in tags.lower() or kw in c_type.lower():
            score -= 20
            is_consultancy = True
            mismatch_reasons.append("IT Services/Consulting: Primarily a client-facing services firm, implementing standard integrations or outsourced analytics reporting with very low core hardware or ML R&D.")
            break
            
    # Analyze Fintech Mismatch
    is_fintech = False
    for kw in fintech_keywords:
        if kw in desc.lower() or kw in tags.lower() or kw in c_type.lower():
            score -= 15
            is_fintech = True
            mismatch_reasons.append("Traditional Fintech/Taxation: Dominated by transactional accounting, tax filing automation, lending portals, or credit card billing systems which offer zero hardware or agent framework involvement.")
            break
            
    # Analyze E-commerce Mismatch
    is_ecommerce = False
    for kw in ecommerce_keywords:
        if kw in desc.lower() or kw in tags.lower() or kw in c_type.lower():
            score -= 15
            is_ecommerce = True
            mismatch_reasons.append("Logistics/E-Commerce: Centered around consumer-facing delivery networks, cab routing, or retail marketplaces where tech is standard CRUD/web-ops without specialized silicon/agentic focus.")
            break
            
    # General type penalties
    if c_type.lower() in ['edtech', 'ed tech']:
        score -= 10
    elif c_type.lower() in ['ai services', 'services', 'agency']:
        score -= 15
    elif c_type.lower() in ['fintech', 'finance']:
        score -= 5
        
    # If no positive matches at all, penalize
    if not hw_match and not agent_match:
        score -= 10
        mismatch_reasons.append("Profile Mismatch: Complete absence of digital circuit design, RTL/Verilog hardware architecture, or advanced stateful agent (LangGraph/DAG) systems in the core offering.")

    # Deduplicate mismatch reasons
    seen_reasons = []
    for r in mismatch_reasons:
        if r not in seen_reasons:
            seen_reasons.append(r)
            
    if not seen_reasons:
        seen_reasons.append("Standard business SaaS model with low technical crossover for hardware or generative AI systems.")

    least_suitable_list.append({
        "Company Name": name,
        "Type": c_type or "N/A",
        "Description": desc or "No description available",
        "AI Domain / Tags": tags or "N/A",
        "Website": row['Website'] if pd.notna(row['Website']) else "N/A",
        "Score": score,
        "Mismatch Reasons": " and ".join(seen_reasons)
    })

# Convert to DataFrame and sort by score ascending (lowest score = least suitable)
least_suitable_df = pd.DataFrame(least_suitable_list)
least_suitable_df = least_suitable_df.sort_values(by="Score", ascending=True)

# Select top 40 least suitable
top_40_least = least_suitable_df.head(40)

# Generate Markdown Report
md = """# 📊 Analysis of Top 40 Least Suitable Companies

This report provides a strict technical audit of the **top 40 least suitable companies** in the Bangalore AI ecosystem for **Balcha Venkata Parswanadh**.

## ⚖️ Methodology & Profiles
The candidate's core expertise lies at the absolute bleeding-edge of two domains:
1. **AI/ML & RTL Hardware Co-Design**: Custom SoC design, RTL, Verilog-2005, Digital Pipelines, Ternary MAC units, and GPU-efficient acceleration.
2. **Advanced Generative AI Systems**: Stateful 19-node LangGraph DAGs, multi-agent frameworks, dense-sparse vector DB indexing, and custom knowledge distillation models.

Therefore, companies are graded as **"Least Suitable"** if they represent:
- **Traditional SaaS/HR Tech**: General customer loyalty, payroll management, or CRM platforms.
- **EdTech**: Simple curriculum delivery, student assessment tools, or tutoring systems.
- **Transactional Fintech/Tax**: Credit card billing, tax preparation software, or basic loan lending portals.
- **IT Consultancies & Outsourcing Services**: Service firms that build standard client websites, custom dashboards, or database aggregators with zero native hardware or deep R&D.
- **E-Commerce & Logistics Marketplace**: Cab booking, food delivery, or digital marketplace routing.

---

## 🚫 Top 40 Least Suitable Companies List

| # | Company Name | Type | Description / Mismatch Rationale | Website |
|---|---|---|---|---|
"""

for i, (_, row) in enumerate(top_40_least.iterrows(), 1):
    desc_cleaned = row['Description'].replace("\n", " ").strip()
    reason_cleaned = row['Mismatch Reasons'].replace("\n", " ").strip()
    # Replace pipe characters to avoid breaking the markdown table format
    desc_cleaned = desc_cleaned.replace("|", "\\|")
    reason_cleaned = reason_cleaned.replace("|", "\\|")
    md += f"| {i} | **{row['Company Name']}** | `{row['Type']}` | **Description:** {desc_cleaned}<br><br>⚠️ **Mismatch:** {reason_cleaned} | [{row['Website']}]({row['Website']}) |\n"

# Paths to write
local_md_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "top_40_least_suitable_companies.md"))
artifact_md_path = r"C:\Users\parshu\.gemini\antigravity-cli\brain\643ab40b-3c0d-4b8f-88bd-1f579c782cc6\top_40_least_suitable_companies.md"

with open(local_md_path, "w", encoding="utf-8") as f:
    f.write(md)
print("Successfully generated report at:", local_md_path)

try:
    with open(artifact_md_path, "w", encoding="utf-8") as f:
        f.write(md)
    print("Successfully generated artifact at:", artifact_md_path)
except Exception as ae:
    print("Artifact write failed (might need permissions or path doesn't exist yet):", ae)

print("\nTop 10 least suitable list preview:")
for idx, r in top_40_least.head(10).iterrows():
    print(f"- {r['Company Name']} (Score: {r['Score']})")
