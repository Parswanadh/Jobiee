"""
Main entry point - India AI Company Scraper
Dual-AI Pipeline: Gemini gemma-4-31b-it + NVIDIA NIM (Nemotron, Mistral, Sarvam)
Run: python -X utf8 main.py
"""

import os
import sys
import time
from datetime import datetime

from colorama import Fore, Style, init

from pipeline.excel_layout import LAYOUT
from shared.exceptions import ScraperError
from shared.utils import norm

init(autoreset=True)

BANNER = """
+======================================================================+
|  INDIA AI COMPANY SCRAPER                                            |
|  Powered by: Gemini gemma-4-31b-it  x  NVIDIA NIM                   |
|  Models: Nemotron-Ultra-253B, Mistral-Large-675B, Nemotron-340B,     |
|          Sarvam-M (India AI), gemma-4-31b-it                         |
+======================================================================+
"""


def main():
    print(Fore.CYAN + Style.BRIGHT + BANNER)
    print(Fore.WHITE + f"  Started: {datetime.now().strftime('%d %b %Y %H:%M:%S')}")
    print(Fore.WHITE + "  Pipeline: Web Scraping -> Gemini AI -> NVIDIA NIM -> Excel\n")
    start_time = time.time()

    # ── [Merge Setup] Load existing companies from database first to prevent duplicate work! ──
    try:
        import pandas as pd

        from pipeline.scraper import SCRAPED_COMPANIES, _lock, add_company
        db_path = "data/samples/bangalore_ai_companies_enriched.xlsx"
        if os.path.exists(db_path):
            print(Fore.CYAN + f"  [Merge Setup] Loading existing companies from '{db_path}'...")
            df_existing = pd.read_excel(db_path, sheet_name=LAYOUT.all_companies.name, skiprows=LAYOUT.all_companies.header_row - 1)
            df_existing.columns = [c.strip() for c in df_existing.columns]
            loaded_count = 0
            for idx, row in df_existing.iterrows():
                name = row.get("Company Name")
                if name and isinstance(name, str) and len(name.strip()) >= 3:
                    add_company(
                        name=name,
                        website=row.get("Website", "") if pd.notna(row.get("Website")) else "",
                        linkedin=row.get("LinkedIn URL", "") if pd.notna(row.get("LinkedIn URL")) else "",
                        description=row.get("Description", "") if pd.notna(row.get("Description")) else "",
                        company_type=row.get("Type", "") if pd.notna(row.get("Type")) else "",
                        source=row.get("Source", "") if pd.notna(row.get("Source")) else "Existing DB",
                        ai_tags=row.get("AI Domain / Tags", "") if pd.notna(row.get("AI Domain / Tags")) else "",
                        email=row.get("Email (if found)", "") if pd.notna(row.get("Email (if found)")) else ""
                    )
                    # Preserve careers link and status
                    key = name.lower().strip().replace("  ", " ")
                    if key in SCRAPED_COMPANIES:
                        if pd.notna(row.get("Internship / Jobs Link")):
                            SCRAPED_COMPANIES[key]["Internship / Jobs Link"] = row.get("Internship / Jobs Link")
                        if pd.notna(row.get("Notes / Cold Mail Status")):
                            SCRAPED_COMPANIES[key]["Notes / Cold Mail Status"] = row.get("Notes / Cold Mail Status")
                    loaded_count += 1
            print(Fore.GREEN + f"  [Merge Setup] Successfully loaded {loaded_count} existing companies into memory!")
    except ScraperError as e:
        print(Fore.RED + f"  [Merge Setup Error] {e}")
    except Exception as e:
        print(Fore.RED + f"  [Merge Setup Error] Failed to load existing companies: {e}")

    # ── PHASE 1: Web Scraping ─────────────────────────────────────────────────
    print(Fore.CYAN + Style.BRIGHT + "\n== PHASE 1: Web Scraping (Curated + Live Sources) ==")
    try:
        from pipeline.scraper import SCRAPED_COMPANIES, run_all_scrapers
        run_all_scrapers()
    except ScraperError as e:
        print(Fore.RED + f"[Scraper Error] {e}")
    except Exception as e:
        print(Fore.RED + f"[Error] Scraper: {e}")

    with _lock:
        companies = list(SCRAPED_COMPANIES.values())
    companies = [
        c for c in companies
        if c.get("Company Name") and len(c["Company Name"].strip()) >= 3
        and not c["Company Name"].strip().isdigit()
        and not c["Company Name"].strip().startswith("http")
    ]
    print(Fore.CYAN + f"\n  Phase 1: {len(companies)} companies in memory after web scraping")

    # ── PHASE 2: Gemini AI Discovery + Enrichment ─────────────────────────────
    print(Fore.CYAN + Style.BRIGHT + "\n== PHASE 2: Gemini AI Discovery (gemma-4-31b-it) ==")
    gemini_cold_mail = ""
    try:
        from pipeline.ai_enricher import run_ai_enrichment
        companies, gemini_cold_mail = run_ai_enrichment(companies)
        print(Fore.CYAN + f"  Phase 2: {len(companies)} companies after Gemini")
    except ScraperError as e:
        print(Fore.RED + f"[Scraper Error] {e}")
    except Exception as e:
        print(Fore.RED + f"[Error] Gemini enrichment: {e}")
        import traceback; traceback.print_exc()

    # ── PHASE 3: NVIDIA NIM Deep Enrichment ───────────────────────────────────
    print(Fore.CYAN + Style.BRIGHT + "\n== PHASE 3: NVIDIA NIM Deep Enrichment ==")
    nim_cold_mail = ""
    try:
        from pipeline.nim_enricher import run_nim_enrichment
        companies, nim_cold_mail = run_nim_enrichment(companies)
        print(Fore.CYAN + f"  Phase 3: {len(companies)} companies after NIM")
    except ScraperError as e:
        print(Fore.RED + f"[Scraper Error] {e}")
    except Exception as e:
        print(Fore.RED + f"[Error] NIM enrichment: {e}")
        import traceback; traceback.print_exc()

    # ── PHASE 4: Deduplicate, sanitize & sort ─────────────────────────────────
    seen = set()
    final = []
    for c in companies:
        key = c.get("Company Name", "").lower().strip()
        if key and key not in seen and len(key) >= 3:
            seen.add(key)
            # Sanitize ALL fields — coerce lists/dicts to strings
            for field in list(c.keys()):
                c[field] = norm(c[field])
            final.append(c)

    def sort_key(c):
        priority = 0 if "Curated" in c.get("Source", "") else 1
        return (priority, c.get("Company Name", "").lower())
    final.sort(key=sort_key)

    print(Fore.CYAN + Style.BRIGHT + f"\n  FINAL: {len(final)} unique companies ready")

    # ── PHASE 5: Export to Excel ───────────────────────────────────────────────
    print(Fore.CYAN + Style.BRIGHT + "\n== PHASE 5: Exporting to Excel (6 Sheets) ==")
    try:
        from pipeline.excel_exporter import export_to_excel
        output_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data/samples/bangalore_ai_companies_enriched.xlsx")
        export_to_excel(
            final, output_path,
            cold_mail_template=gemini_cold_mail,
            nim_cold_mail_pack=nim_cold_mail,
        )
    except ScraperError as e:
        print(Fore.RED + f"[Scraper Error] {e}")
        sys.exit(1)
    except Exception as e:
        print(Fore.RED + f"[Error] Excel export: {e}")
        import traceback; traceback.print_exc()
        sys.exit(1)

    elapsed = time.time() - start_time
    print(Fore.YELLOW + Style.BRIGHT + f"\n  Done in {elapsed:.1f}s ({elapsed/60:.1f} min)")
    print(Fore.GREEN + f"  File: {os.path.abspath(output_path)}")
    print()
    print(Fore.CYAN + "-" * 68)
    print(Fore.WHITE + "  EXCEL SHEETS:")
    print(Fore.WHITE + "  1. All Companies     - Full list with filters, links, AI tags")
    print(Fore.WHITE + "  2. By Category       - Grouped by type (Unicorn/Startup/etc.)")
    print(Fore.WHITE + "  3. Cold Mail Tracker - Track status per company")
    print(Fore.WHITE + "  4. How To Use        - Strategy guide")
    print(Fore.WHITE + "  5. AI Cold Mail      - Gemini-written template")
    print(Fore.WHITE + "  6. NIM Cold Mail Pack- 3 VARIANTS by Nemotron 340B (best one!)")
    print(Fore.CYAN + "-" * 68)
    print()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--pipeline":
        from core.cli import main as cli_main
        sys.argv.pop(1)
        cli_main()
        sys.exit(0)
    main()
