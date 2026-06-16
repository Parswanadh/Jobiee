"""
Excel exporter for scraped Bangalore AI companies.
Creates a beautifully formatted Excel file with multiple sheets.
"""

import pandas as pd
import openpyxl
from openpyxl import Workbook
from openpyxl.styles import (
    PatternFill, Font, Alignment, Border, Side, GradientFill
)
from openpyxl.utils import get_column_letter
from datetime import datetime
from colorama import Fore, Style
from config import EXCEL_COLUMNS
from shared.utils import norm
from excel_layout import LAYOUT

# ─── Color Palette ────────────────────────────────────────────────────────────
HEADER_BG   = "1a1a2e"   # Deep navy
HEADER_FG   = "e0e0e0"   # Light gray text
ROW_ALT     = "f0f4ff"   # Light blue-white alt row
ROW_NORMAL  = "ffffff"   # White
ACCENT_1    = "4361ee"   # Electric blue
ACCENT_2    = "7209b7"   # Purple
ACCENT_3    = "3a86ff"   # Sky blue
TYPE_COLORS = {
    "Unicorn":         "ffd700",  # Gold
    "Scale-up":        "a8dadc",  # Teal
    "Startup":         "90e0ef",  # Light blue
    "GenAI Startup":   "c77dff",  # Purple
    "Healthtech":      "b7e4c7",  # Mint
    "Fintech":         "ffd166",  # Amber
    "Agritech":        "a7c957",  # Green
    "Defense Tech":    "e76f51",  # Coral
    "Robotics":        "f4a261",  # Orange
    "MNC Satellite":   "dee2e6",  # Gray
    "Enterprise":      "ced4da",  # Cool gray
    "EdTech":          "d4e6f1",  # Powder blue
    "Community":       "f8d7da",  # Rose
}


def get_type_color(company_type):
    for key, color in TYPE_COLORS.items():
        if key.lower() in company_type.lower():
            return color
    return "e2e8f0"  # Default light gray


def thin_border():
    side = Side(border_style="thin", color="d0d0d0")
    return Border(left=side, right=side, top=side, bottom=side)


def make_header_fill(color=HEADER_BG):
    return PatternFill(start_color=color, end_color=color, fill_type="solid")


def make_fill(color):
    return PatternFill(start_color=color, end_color=color, fill_type="solid")


def write_companies_sheet(wb: Workbook, companies: list):
    ws = wb.active
    ws.title = LAYOUT.all_companies.name

    # ── Title row ─────────────────────────────────────────────────────────────
    ws.merge_cells("A1:K1")
    title_cell = ws["A1"]
    title_cell.value = f"🤖 AI Companies & Startups — India  |  Scraped: {datetime.now().strftime('%d %b %Y %H:%M')}"
    title_cell.font = Font(name="Segoe UI", bold=True, size=14, color=HEADER_FG)
    title_cell.fill = make_fill(HEADER_BG)
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 32

    # ── Subtitle row ──────────────────────────────────────────────────────────
    ws.merge_cells("A2:K2")
    sub = ws["A2"]
    sub.value = (
        "  Use the 'Notes / Cold Mail Status' column to track your outreach. "
        "Filter by Type to find startups. Click LinkedIn URLs to visit company pages."
    )
    sub.font = Font(name="Segoe UI", italic=True, size=10, color="555577")
    sub.fill = make_fill("f5f5ff")
    sub.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 22

    # ── Column headers ─────────────────────────────────────────────────────────
    for col_idx, col_name in enumerate(EXCEL_COLUMNS, start=1):
        cell = ws.cell(row=LAYOUT.all_companies.header_row, column=col_idx)
        cell.value = col_name
        cell.font = Font(name="Segoe UI", bold=True, size=11, color=HEADER_FG)
        cell.fill = make_fill(HEADER_BG)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border()
    ws.row_dimensions[LAYOUT.all_companies.header_row].height = 28

    # ── Data rows ─────────────────────────────────────────────────────────────
    col_map = {name: idx for idx, name in enumerate(EXCEL_COLUMNS, start=1)}

    for row_idx, company in enumerate(companies, start=LAYOUT.all_companies.data_start_row):
        is_alt = (row_idx % 2 == 0)
        company_type = company.get("Type", "")
        type_color = get_type_color(company_type)

        for col_name in EXCEL_COLUMNS:
            col_idx = col_map[col_name]
            cell = ws.cell(row=row_idx, column=col_idx)
            raw_value = company.get(col_name, "")
            value = norm(raw_value)
            cell.value = value

            # Hyperlinks for URLs
            if col_name in ("Website", "LinkedIn URL", "Internship / Jobs Link") and value:
                if value.startswith("http://") or value.startswith("https://"):
                    cell.hyperlink = value
                    cell.font = Font(name="Segoe UI", size=10, color=ACCENT_1, underline="single")
                else:
                    cell.hyperlink = None
            else:
                cell.font = Font(name="Segoe UI", size=10)

            # Company Name – bold
            if col_name == "Company Name":
                cell.font = Font(name="Segoe UI", bold=True, size=10)

            # Type column – color-coded background
            if col_name == "Type" and company_type:
                cell.fill = make_fill(type_color)
                cell.font = Font(name="Segoe UI", bold=True, size=9, color="222222")
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                row_bg = ROW_ALT if is_alt else ROW_NORMAL
                if col_name not in ("Website", "LinkedIn URL", "Internship / Jobs Link"):
                    if not (col_name == "Type" and company_type):
                        cell.fill = make_fill(row_bg)

            cell.border = thin_border()
            cell.alignment = Alignment(
                horizontal="left", vertical="top", wrap_text=(col_name == "Description")
            )

        ws.row_dimensions[row_idx].height = 18

    # ── Column widths ─────────────────────────────────────────────────────────
    col_widths = {
        "Company Name":            28,
        "Type":                    14,
        "Description":             45,
        "Website":                 32,
        "LinkedIn URL":            38,
        "Location":                18,
        "AI Domain / Tags":        22,
        "Email (if found)":        28,
        "Internship / Jobs Link":  32,
        "Notes / Cold Mail Status":30,
        "Source":                  16,
    }
    for col_name, width in col_widths.items():
        col_idx = col_map[col_name]
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    # ── Freeze panes ──────────────────────────────────────────────────────────
    ws.freeze_panes = f"A{LAYOUT.all_companies.data_start_row}"

    # ── Auto-filter ───────────────────────────────────────────────────────────
    last_col = get_column_letter(len(EXCEL_COLUMNS))
    ws.auto_filter.ref = f"A{LAYOUT.all_companies.header_row}:{last_col}{LAYOUT.all_companies.header_row + len(companies)}"

    print(Fore.GREEN + f"  [OK] Main sheet written: {len(companies)} companies.")


def write_by_type_sheet(wb: Workbook, companies: list):
    """Summary sheet grouped by company type."""
    ws = wb.create_sheet(LAYOUT.by_category.name)
    ws.merge_cells("A1:C1")
    ws["A1"].value = "Companies by Category"
    ws["A1"].font = Font(name="Segoe UI", bold=True, size=13, color=HEADER_FG)
    ws["A1"].fill = make_fill(ACCENT_2)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    headers = ["Category", "Count", "Companies"]
    for col, h in enumerate(headers, 1):
        c = ws.cell(row=LAYOUT.by_category.header_row, column=col, value=h)
        c.font = Font(name="Segoe UI", bold=True, size=11, color=HEADER_FG)
        c.fill = make_fill("2d2d5a")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = thin_border()
    ws.row_dimensions[LAYOUT.by_category.header_row].height = 22

    # Group companies by type
    from collections import defaultdict
    type_groups = defaultdict(list)
    for c in companies:
        ctype = c.get("Type", "Unknown") or "Unknown"
        type_groups[ctype].append(c.get("Company Name", ""))

    type_groups_sorted = sorted(type_groups.items(), key=lambda x: -len(x[1]))

    for row_idx, (ctype, names) in enumerate(type_groups_sorted, start=LAYOUT.by_category.data_start_row):
        color = get_type_color(ctype)
        is_alt = (row_idx % 2 == 0)

        ws.cell(row=row_idx, column=1, value=ctype).font = Font(name="Segoe UI", bold=True, size=10)
        ws.cell(row=row_idx, column=1).fill = make_fill(color)
        ws.cell(row=row_idx, column=1).border = thin_border()
        ws.cell(row=row_idx, column=1).alignment = Alignment(horizontal="left", vertical="center")

        ws.cell(row=row_idx, column=2, value=len(names)).font = Font(name="Segoe UI", bold=True, size=10)
        ws.cell(row=row_idx, column=2).fill = make_fill(color)
        ws.cell(row=row_idx, column=2).border = thin_border()
        ws.cell(row=row_idx, column=2).alignment = Alignment(horizontal="center", vertical="center")

        names_cell = ws.cell(row=row_idx, column=3, value=", ".join(sorted(names)))
        names_cell.font = Font(name="Segoe UI", size=9)
        names_cell.fill = make_fill(ROW_ALT if is_alt else ROW_NORMAL)
        names_cell.border = thin_border()
        names_cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        ws.row_dimensions[row_idx].height = max(18, 15 * (len(", ".join(names)) // 80 + 1))

    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 10
    ws.column_dimensions["C"].width = 80
    print(Fore.GREEN + "  [OK] Category summary sheet written.")


def write_cold_mail_tracker(wb: Workbook, companies: list):
    """Cold mail outreach tracker sheet."""
    ws = wb.create_sheet(LAYOUT.tracker.name)

    ws.merge_cells("A1:G1")
    ws["A1"].value = "📧 Cold Mail Outreach Tracker — AI Companies India"
    ws["A1"].font = Font(name="Segoe UI", bold=True, size=13, color=HEADER_FG)
    ws["A1"].fill = make_fill("0f3460")
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    headers = [
        "Company Name", "Website", "LinkedIn URL",
        "Email (if found)", "Date Sent", "Status", "Response / Notes"
    ]
    statuses = ["Not Sent", "Draft Ready", "Sent", "Replied ✅", "No Reply", "Interview 🎉", "Rejected ❌"]

    for col, h in enumerate(headers, 1):
        c = ws.cell(row=LAYOUT.tracker.header_row, column=col, value=h)
        c.font = Font(name="Segoe UI", bold=True, size=11, color=HEADER_FG)
        c.fill = make_fill("16213e")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = thin_border()
    ws.row_dimensions[LAYOUT.tracker.header_row].height = 22

    for row_idx, company in enumerate(companies, start=LAYOUT.tracker.data_start_row):
        is_alt = (row_idx % 2 == 0)
        bg = ROW_ALT if is_alt else ROW_NORMAL

        ws.cell(row=row_idx, column=1, value=company.get("Company Name", "")).font = Font(name="Segoe UI", bold=True, size=10)
        ws.cell(row=row_idx, column=1).fill = make_fill(bg)
        ws.cell(row=row_idx, column=1).border = thin_border()

        website = company.get("Website", "")
        wcell = ws.cell(row=row_idx, column=2, value=website)
        if website and website.startswith("http"):
            wcell.hyperlink = website
            wcell.font = Font(name="Segoe UI", size=10, color=ACCENT_1, underline="single")
        else:
            wcell.font = Font(name="Segoe UI", size=10)
        wcell.fill = make_fill(bg)
        wcell.border = thin_border()

        linkedin = company.get("LinkedIn URL", "")
        lcell = ws.cell(row=row_idx, column=3, value=linkedin)
        if linkedin and linkedin.startswith("http"):
            lcell.hyperlink = linkedin
            lcell.font = Font(name="Segoe UI", size=10, color=ACCENT_3, underline="single")
        else:
            lcell.font = Font(name="Segoe UI", size=10)
        lcell.fill = make_fill(bg)
        lcell.border = thin_border()

        ws.cell(row=row_idx, column=4, value=company.get("Email (if found)", "")).font = Font(name="Segoe UI", size=10)
        ws.cell(row=row_idx, column=4).fill = make_fill(bg)
        ws.cell(row=row_idx, column=4).border = thin_border()

        # Date Sent – empty for user to fill
        ws.cell(row=row_idx, column=5, value="").fill = make_fill(bg)
        ws.cell(row=row_idx, column=5).border = thin_border()

        # Status – dropdown-style hint
        status_cell = ws.cell(row=row_idx, column=6, value="Not Sent")
        status_cell.font = Font(name="Segoe UI", size=10, color="888888")
        status_cell.fill = make_fill("fff9e6")
        status_cell.border = thin_border()
        status_cell.alignment = Alignment(horizontal="center")

        # Notes
        ws.cell(row=row_idx, column=7, value="").fill = make_fill(bg)
        ws.cell(row=row_idx, column=7).border = thin_border()
        ws.row_dimensions[row_idx].height = 18

    # Column widths
    widths = [28, 32, 38, 28, 14, 16, 35]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    ws.freeze_panes = f"A{LAYOUT.tracker.data_start_row}"
    ws.auto_filter.ref = f"A{LAYOUT.tracker.header_row}:G{LAYOUT.tracker.header_row + len(companies)}"

    # Hint row
    note_row = len(companies) + 4
    ws.merge_cells(f"A{note_row}:G{note_row}")
    hint = ws.cell(row=note_row, column=1)
    hint.value = (
        "💡 STATUS OPTIONS: Not Sent | Draft Ready | Sent | Replied ✅ | No Reply | Interview 🎉 | Rejected ❌"
    )
    hint.font = Font(name="Segoe UI", italic=True, size=9, color="555555")
    hint.fill = make_fill("f0f4ff")
    hint.alignment = Alignment(horizontal="center")

    print(Fore.GREEN + "  [OK] Cold mail tracker sheet written.")


def write_instructions_sheet(wb: Workbook):
    ws = wb.create_sheet("📖 How To Use")
    ws.column_dimensions["A"].width = 100

    content = [
        ("🤖 India AI Company Scraper — How To Use This File", "title"),
        ("", "blank"),
        ("📋 SHEET OVERVIEW", "section"),
        ("  1. 🏢 All Companies  — Full list of every AI company/startup found in India", "text"),
        ("  2. 📊 By Category    — Companies grouped by type (Unicorn, Startup, Fintech, etc.)", "text"),
        ("  3. 📧 Cold Mail Tracker — Track your cold email outreach status per company", "text"),
        ("  4. 📖 How To Use     — This guide", "text"),
        ("", "blank"),
        ("🎯 STRATEGY FOR INTERNSHIP COLD MAILING", "section"),
        ("  Step 1 → Filter '🏢 All Companies' by Type = 'Startup' or 'Scale-up' (easier to get intern responses)", "text"),
        ("  Step 2 → Visit LinkedIn URL → Find 'People' tab → Search for HR/Recruiter/Founder", "text"),
        ("  Step 3 → Visit company Website → Look for /careers or /jobs page", "text"),
        ("  Step 4 → Find email via: LinkedIn DM / Hunter.io / RocketReach / Clearbit", "text"),
        ("  Step 5 → Fill in 'Email (if found)' column and update status in 📧 Cold Mail Tracker", "text"),
        ("", "blank"),
        ("📧 COLD MAIL TEMPLATE (copy and customize)", "section"),
        ("  Subject: B.Tech 2nd Year Student — AI/ML Internship Inquiry", "tip"),
        ("", "blank"),
        ("  Hi [Name],", "body"),
        ("", "blank"),
        ("  I'm a second-year B.Tech student specializing in [your specialization] at [your college],", "body"),
        ("  with a strong passion for AI/ML. I've been following [Company Name]'s work in [specific area]", "body"),
        ("  and would love to contribute as an intern (remote or onsite in India).", "body"),
        ("", "blank"),
        ("  I've worked on: [Project 1], [Project 2] — links: [GitHub / Portfolio]", "body"),
        ("  Skills: Python, TensorFlow/PyTorch, [mention relevant skills]", "body"),
        ("", "blank"),
        ("  I'd be thrilled to discuss how I can add value to your team.", "body"),
        ("  Are you open to taking on interns this season?", "body"),
        ("", "blank"),
        ("  Best regards,", "body"),
        ("  [Your Name] | [LinkedIn] | [Phone]", "body"),
        ("", "blank"),
        ("🔍 FINDING MORE COMPANIES", "section"),
        ("  • Tracxn: https://tracxn.com/d/geographical-hubs/ai-startups-in-india", "text"),
        ("  • Wellfound: https://wellfound.com/companies?locations[]=India", "text"),
        ("  • LinkedIn: Search 'AI India' under Companies filter", "text"),
        ("  • YourStory: https://yourstory.com/tag/artificial-intelligence", "text"),
        ("  • Internshala: https://internshala.com/internships/ai-internship", "text"),
        ("  • Instahyre: https://www.instahyre.com/jobs/artificial-intelligence-india/", "text"),
        ("", "blank"),
        ("✅ STATUS LEGEND (use in Cold Mail Tracker)", "section"),
        ("  Not Sent → Draft Ready → Sent → Replied ✅ → Interview 🎉 → Offer 🎊", "text"),
        ("  Not Sent → Sent → No Reply → Follow Up Sent → Rejected ❌", "text"),
    ]

    row = 1
    for text, style in content:
        cell = ws.cell(row=row, column=1, value=text)
        if style == "title":
            cell.font = Font(name="Segoe UI", bold=True, size=16, color=HEADER_FG)
            cell.fill = make_fill(HEADER_BG)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            ws.row_dimensions[row].height = 36
        elif style == "section":
            cell.font = Font(name="Segoe UI", bold=True, size=12, color=HEADER_FG)
            cell.fill = make_fill(ACCENT_1)
            ws.row_dimensions[row].height = 24
        elif style == "tip":
            cell.font = Font(name="Segoe UI", italic=True, size=11, color="1a1a2e")
            cell.fill = make_fill("ffd166")
            ws.row_dimensions[row].height = 20
        elif style == "body":
            cell.font = Font(name="Segoe UI", size=10, color="2d2d5a")
            cell.fill = make_fill("fafbff")
            ws.row_dimensions[row].height = 18
        elif style == "text":
            cell.font = Font(name="Segoe UI", size=10)
            cell.fill = make_fill(ROW_ALT if row % 2 == 0 else ROW_NORMAL)
            ws.row_dimensions[row].height = 18
        else:
            ws.row_dimensions[row].height = 10
        row += 1

    print(Fore.GREEN + "  [OK] Instructions sheet written.")


def write_ai_cold_mail_sheet(wb: Workbook, cold_mail_template: str):
    """Sheet with AI-generated cold mail template."""
    ws = wb.create_sheet("AI Cold Mail")
    ws.column_dimensions["A"].width = 100
    ws.row_dimensions[1].height = 36

    # Title
    ws.merge_cells("A1:A1")
    t = ws.cell(row=1, column=1, value="AI-Written Cold Mail Template  (Generated by Gemini gemma-4-31b-it)")
    t.font = Font(name="Segoe UI", bold=True, size=14, color=HEADER_FG)
    t.fill = make_fill(ACCENT_2)
    t.alignment = Alignment(horizontal="center", vertical="center")

    ws.cell(row=2, column=1, value="Customize the [PLACEHOLDERS] with your own details before sending.").font = Font(
        name="Segoe UI", italic=True, size=10, color="555577")
    ws.cell(row=2, column=1).fill = make_fill("f5f5ff")
    ws.row_dimensions[2].height = 20

    if cold_mail_template:
        lines = cold_mail_template.split("\n")
        for row_idx, line in enumerate(lines, start=4):
            cell = ws.cell(row=row_idx, column=1, value=line)
            cell.font = Font(name="Segoe UI", size=10, color="1a1a2e")
            cell.fill = make_fill("fafbff" if row_idx % 2 == 0 else "ffffff")
            cell.alignment = Alignment(wrap_text=True)
            ws.row_dimensions[row_idx].height = 18
    else:
        ws.cell(row=4, column=1, value="[AI template not generated — re-run with Gemini API key]").font = Font(
            name="Segoe UI", italic=True, size=10, color="999999")

    print(Fore.GREEN + "  [OK] AI Cold Mail sheet written.")


def write_nim_cold_mail_sheet(wb: Workbook, nim_cold_mail_pack: str):
    """Sheet with NIM-generated 3-variant cold mail pack."""
    ws = wb.create_sheet("NIM Cold Mail Pack")
    ws.column_dimensions["A"].width = 105
    ws.row_dimensions[1].height = 40

    t = ws.cell(row=1, column=1,
        value="3-Variant Cold Mail Pack  (NVIDIA Nemotron-4 340B)  |  Copy, fill placeholders, send!")
    t.font = Font(name="Segoe UI", bold=True, size=14, color=HEADER_FG)
    t.fill = make_fill("0f3460")
    t.alignment = Alignment(horizontal="center", vertical="center")

    sub = ws.cell(row=2, column=1,
        value="  VARIANT A = Early-stage startups  |  VARIANT B = Mid-size companies  |  VARIANT C = MNC AI labs")
    sub.font = Font(name="Segoe UI", italic=True, size=10, color="445566")
    sub.fill = make_fill("f0f4ff")
    ws.row_dimensions[2].height = 20

    if nim_cold_mail_pack:
        row = 4
        for line in nim_cold_mail_pack.split("\n"):
            cell = ws.cell(row=row, column=1, value=line)
            is_header = any(line.strip().startswith(h) for h in
                            ["VARIANT", "SUBJECT:", "---", "==="])
            if is_header:
                cell.font = Font(name="Segoe UI", bold=True, size=11, color=HEADER_FG)
                cell.fill = make_fill(ACCENT_1 if "VARIANT" in line else "2d4a7a")
                ws.row_dimensions[row].height = 24
            else:
                cell.font = Font(name="Segoe UI", size=10, color="1a1a2e")
                cell.fill = make_fill("fafbff" if row % 2 == 0 else "f5f5ff")
                cell.alignment = Alignment(wrap_text=True)
                ws.row_dimensions[row].height = 18
            row += 1
    else:
        ws.cell(row=4, column=1,
            value="[NIM cold mail pack not generated - check NIM API key]").font = Font(
            name="Segoe UI", italic=True, size=10, color="999999")

    print(Fore.GREEN + "  [OK] NIM Cold Mail Pack sheet written.")


def export_to_excel(companies: list, output_path: str,
                    cold_mail_template: str = "", nim_cold_mail_pack: str = ""):
    """Create and save the formatted Excel workbook."""
    print(Fore.CYAN + f"\n[XLS] Exporting {len(companies)} companies to Excel...")

    wb = Workbook()

    write_companies_sheet(wb, companies)
    write_by_type_sheet(wb, companies)
    write_cold_mail_tracker(wb, companies)
    write_instructions_sheet(wb)
    write_ai_cold_mail_sheet(wb, cold_mail_template)
    write_nim_cold_mail_sheet(wb, nim_cold_mail_pack)

    # Tab colors
    colors = [ACCENT_1, ACCENT_2, ACCENT_3, "27ae60", "e84393", "ff6b00"]
    for ws, color in zip(wb.worksheets, colors):
        ws.sheet_properties.tabColor = color

    wb.save(output_path)
    print(Fore.GREEN + Style.BRIGHT + f"\n[DONE] Excel file saved: {output_path}")
    print(Fore.YELLOW + f"   -> {len(companies)} companies | 6 sheets | Dual-AI powered!")

