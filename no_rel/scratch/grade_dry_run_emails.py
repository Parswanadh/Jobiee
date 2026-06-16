import os
import sys
import re
from bs4 import BeautifulSoup
from colorama import Fore, Style, init

init(autoreset=True)

HTML_FILE = "least_suitable_preview.html"

def analyze_and_score_drafts():
    if not os.path.exists(HTML_FILE):
        print(Fore.RED + f"[Error] Preview HTML file '{HTML_FILE}' not found! Please run the parallel script first.")
        return
        
    with open(HTML_FILE, "r", encoding="utf-8") as f:
        html = f.read()
        
    soup = BeautifulSoup(html, "lxml")
    cards = soup.select("div.draft-card")
    
    print(Fore.CYAN + f"\n=== ANALYZING DRY RUN PIPELINE QUALITY ({len(cards)} DRAFTS) ===")
    
    total_score = 0.0
    email_metrics = []
    
    whitelist = {
        "https://github.com/Parswanadh",
        "https://www.linkedin.com/in/parswanadh-balcha/",
        "https://parswanadh.netlify.app",
        "https://bitbybit-red.vercel.app",
        "https://autogit-pgi.vercel.app",
        "https://kalanjali.roviks.com"
    }
    
    for idx, card in enumerate(cards, 1):
        name = card.select_one("div.company-name").get_text(strip=True) if card.select_one("div.company-name") else f"Company {idx}"
        badge = card.select_one("span.company-badge").get_text(strip=True) if card.select_one("span.company-badge") else "N/A"
        
        subject_el = card.select_one("div.email-subject")
        body_el = card.select_one("div.email-body")
        
        subject = subject_el.get_text(strip=True).replace("Subject:", "").strip() if subject_el else ""
        body = body_el.get_text(strip=True) if body_el else ""
        
        # QUALITY METRIC EVALUATION (Start at 100)
        score = 100.0
        deductions = []
        
        # 1. Structure Check: Has bullet points?
        bullets = re.findall(r'^- ', body, re.MULTILINE)
        if len(bullets) < 2:
            score -= 15
            deductions.append("Missing formatted bullet points (-15)")
            
        # 2. Word Count Check: Is between 120 and 170 words? (body excluding signature)
        sig_marker = "Name: Balcha Venkata Parswanadh"
        body_text = body.split(sig_marker)[0].strip() if sig_marker in body else body
        word_count = len(body_text.split())
        
        if word_count < 110:
            score -= 10
            deductions.append(f"Too concise ({word_count} words) (-10)")
        elif word_count > 180:
            score -= 10
            deductions.append(f"Too wordy ({word_count} words) (-10)")
            
        # 3. Filename check: Robotic raw source files (.v, .py, etc.)
        robotic_files = re.findall(r'\b[a-zA-Z0-9_]+\.(?:v|py|tsx|vhd|cpp)\b', body_text)
        if robotic_files:
            score -= 20
            deductions.append(f"Contains raw robotic filenames: {robotic_files} (-20)")
            
        # 4. Whitelisted Link Check: Unauthorized links
        links = re.findall(r'https?://[a-zA-Z0-9./_#-]+', body)
        unauthorized = []
        for l in links:
            clean_link = re.sub(r'[.,;:)\]\s]+$', '', l)
            if clean_link not in whitelist:
                unauthorized.append(clean_link)
        if unauthorized:
            score -= 20
            deductions.append(f"Contains unauthorized links: {unauthorized} (-20)")
            
        # 5. Founder check: Contains placeholders or brackets
        placeholders = re.findall(r'\[.*?\]|\{.*?\}|founder|recip', body_text.split("\n")[0])
        if placeholders:
            score -= 15
            deductions.append("Placeholder in greeting greeting (-15)")
            
        # 6. Technical Crossover Check (Hallucinations)
        # E.g. attributing LangGraph to BitByBit
        crossovers = []
        body_lower = body_text.lower()
        if "bitbybit" in body_lower:
            if "langgraph" in body_lower or "chromadb" in body_lower:
                crossovers.append("Attributed LangGraph/ChromaDB to BitByBit silicon")
        if "auto-git" in body_lower:
            if "verilog" in body_lower or "multiplier-free" in body_lower:
                crossovers.append("Attributed Verilog/Silicon MACs to Auto-Git software DAG")
        if crossovers:
            score -= 25
            deductions.append(f"Factual Hallucinations: {crossovers} (-25)")
            
        score = max(0.0, score)
        total_score += score
        
        email_metrics.append({
            "name": name,
            "badge": badge,
            "score": score,
            "word_count": word_count,
            "deductions": deductions
        })
        
    avg_score = total_score / len(cards) if cards else 0
    
    print(f"\n=== AGGREGATE COLD OUTREACH QUALITY SCORE: {avg_score:.2f} / 100.0 ===")
    
    print("\nIndividual Grade Breakdown (Top 15 preview):")
    for m in email_metrics[:15]:
        score_val = m["score"]
        status = "EXCELLENT" if score_val >= 90 else ("GOOD" if score_val >= 75 else "FLAGGED")
        print(f"- {m['name']} ({m['badge']}) -> {score_val:.1f}/100.0 ({status}) | Words: {m['word_count']}")
        if m["deductions"]:
            print(f"   * Flags: {', '.join(m['deductions'])}")
            
    print("\nSummary Metrics:")
    perfect_count = sum(1 for m in email_metrics if m["score"] == 100.0)
    high_count = sum(1 for m in email_metrics if m["score"] >= 90.0)
    passed_count = sum(1 for m in email_metrics if m["score"] >= 75.0)
    failed_count = sum(1 for m in email_metrics if m["score"] < 75.0)
    
    print(f"  * Perfect Scores (100.0/100): {perfect_count} / {len(cards)}")
    print(f"  * Top-Tier Quality (>= 90.0/100): {high_count} / {len(cards)}")
    print(f"  * Acceptable Quality (>= 75.0/100): {passed_count} / {len(cards)}")
    print(f"  * Flagged/Hallucinated (< 75.0/100): {failed_count} / {len(cards)}")
    
if __name__ == "__main__":
    analyze_and_score_drafts()
