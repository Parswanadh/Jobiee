import json
import re

with open("temp_companies.json", "r", encoding="utf-8") as f:
    companies = json.load(f)

# Core profile categories and keywords
rtl_keywords = ["rtl", "verilog", "silicon", "hardware", "fpga", "embedded", "robotics", "edge ai", "asic", "processor", "chip", "semiconductor"]
research_keywords = ["llm", "foundational", "generative ai", "indic", "nlp", "distillation", "quantization", "attention", "pytorch", "deep learning", "machine learning", "computer vision"]
agents_keywords = ["ai agents", "langgraph", "rag", "conversational", "saas", "vector", "search", "copilot", "orchestration", "agentic"]

def score_company(c):
    desc = str(c.get("Description", "")).lower()
    tags = str(c.get("AI Domain / Tags", "")).lower()
    name = str(c.get("Company Name", "")).lower()
    combined = f"{name} {desc} {tags}"
    
    scores = {"rtl": 0, "research": 0, "agents": 0}
    
    for kw in rtl_keywords:
        if kw in combined:
            scores["rtl"] += combined.count(kw)
    for kw in research_keywords:
        if kw in combined:
            scores["research"] += combined.count(kw)
    for kw in agents_keywords:
        if kw in combined:
            scores["agents"] += combined.count(kw)
            
    total_score = scores["rtl"] * 3.0 + scores["research"] * 2.0 + scores["agents"] * 1.5
    # Boost if it has an email!
    email = c.get("Email (if found)", "")
    has_email = email and "@" in str(email) and "demo-startup" not in str(email)
    
    return total_score, scores, has_email

scored_list = []
for c in companies:
    total, breakdown, has_email = score_company(c)
    if total > 0:
        scored_list.append({
            "company": c,
            "total_score": total,
            "breakdown": breakdown,
            "has_email": has_email
        })

# Sort by has_email first (priority since we want companies we can reach), then by total score descending
scored_list.sort(key=lambda x: (x["has_email"], x["total_score"]), reverse=True)

print(f"Total scored companies: {len(scored_list)}")
print("\n--- TOP 35 MATCHED COMPANIES (WITH EMAILS) ---")
count = 0
for item in scored_list:
    c = item["company"]
    email = c.get("Email (if found)", "")
    if not email or "@" not in str(email) or "demo-startup" in str(email):
        continue
    count += 1
    if count > 35:
        break
    print(f"{count}. {c['Company Name']} ({c['Type']})")
    print(f"   Email: {email} | Website: {c['Website']}")
    print(f"   Score: {item['total_score']} (RTL: {item['breakdown']['rtl']}, Research: {item['breakdown']['research']}, Agents: {item['breakdown']['agents']})")
    print(f"   Description: {c['Description']}")
    print(f"   Tags: {c['AI Domain / Tags']}\n")
