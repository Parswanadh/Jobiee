"""
Playwright + OCR Scraper for Hiding-Resilient Email Extraction.
Runs a headless browser using Playwright to render JavaScript and takes high-resolution screenshots 
of contact pages, running Tesseract OCR to extract emails hidden as images, canvas, or obfuscated blocks.

Dependencies:
pip install playwright pytesseract pillow openpyxl pandas
playwright install chromium
(Requires Tesseract-OCR binary installed on your local Windows system)
"""

import os
import sys
import re
import time
import asyncio
from PIL import Image
import pandas as pd
import openpyxl
from openpyxl.styles import Font
from playwright.async_api import async_playwright
import pytesseract

# Set Tesseract binary path if it is not in your system PATH (typical Windows default paths)
TESSERACT_CMD_CANDIDATES = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Users\parshu\AppData\Local\Programs\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"
]
for path in TESSERACT_CMD_CANDIDATES:
    if os.path.exists(path):
        pytesseract.pytesseract.tesseract_cmd = path
        break

EXCEL_FILE = "bangalore_ai_companies_enriched.xlsx"
EMAIL_REGEX = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b'
SCREENSHOT_DIR = "scratch/screenshots"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

def clean_ocr_text(text):
    """Clean common OCR mistakes (e.g. spaces around @, 0 instead of o)."""
    # Replace common spacing errors
    text = text.replace(" [at] ", "@").replace(" (at) ", "@").replace(" at ", "@")
    text = text.replace(" [dot] ", ".").replace(" (dot) ", ".").replace(" dot ", ".")
    text = re.sub(r'\s+@\s+', '@', text)
    return text

def extract_emails_from_text(text):
    """Extract and validate emails using standard regex on OCR results."""
    cleaned_text = clean_ocr_text(text)
    emails = set()
    for match in re.findall(EMAIL_REGEX, cleaned_text):
        email = match.lower().strip().rstrip('.,;:-_')
        # Basic static asset checks
        if not any(email.endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.gif', '.svg', '.js', '.css', '.pdf']):
            emails.add(email)
    return list(emails)

async def crawl_site_with_playwright_ocr(playwright, name, url):
    """Loads website, renders JS, scrolls, takes screenshot, and runs OCR to extract emails."""
    if not url or not isinstance(url, str) or not url.startswith("http"):
        return ""
        
    print(f"[Playwright] Crawling {name} -> {url}...")
    browser = await playwright.chromium.launch(headless=True)
    
    # Use realistic mobile/desktop browser context
    context = await browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        viewport={"width": 1280, "height": 800},
        device_scale_factor=2 # Higher resolution for better OCR accuracy
    )
    
    page = await context.new_page()
    emails = set()
    
    try:
        # Load page with 15 second timeout
        await page.goto(url, wait_until="load", timeout=15000)
        
        # 1. Check raw page content first (Playwright gets dynamically loaded HTML!)
        html_content = await page.content()
        for mail in re.findall(EMAIL_REGEX, html_content):
            emails.add(mail.lower().strip())
            
        # 2. Look for contact/about/support buttons and click them if visible
        for selector in ["a:has-text('Contact')", "a:has-text('About')", "a:has-text('Support')", "button:has-text('Show Email')"]:
            try:
                el = page.locator(selector)
                if await el.count() > 0 and await el.first.is_visible():
                    await el.first.click(timeout=3000)
                    await page.wait_for_timeout(1000) # Wait for animation / popup
            except Exception:
                pass
                
        # 3. Take a screenshot of the entire viewport for OCR (renders canvas, images, and obfuscated text)
        shot_path = os.path.join(SCREENSHOT_DIR, f"{name.lower().replace(' ', '_')}.png")
        await page.screenshot(path=shot_path, full_page=True)
        
        # 4. Perform OCR on the screenshot
        if os.path.exists(shot_path):
            loop = asyncio.get_event_loop()
            # Run blocking OCR in an executor to prevent freezing the event loop
            ocr_text = await loop.run_in_executor(None, pytesseract.image_to_string, Image.open(shot_path))
            
            ocr_emails = extract_emails_from_text(ocr_text)
            for m in ocr_emails:
                emails.add(m)
                print(f"  [OCR FOUND] {name} -> {m}")
                
    except Exception as e:
        print(f"  [Playwright Error] Failed {name}: {e}")
    finally:
        await context.close()
        await browser.close()
        
    return ", ".join(emails) if emails else ""

async def main():
    if not os.path.exists(EXCEL_FILE):
        print(f"Error: Database '{EXCEL_FILE}' not found!")
        return
        
    df = pd.read_excel(EXCEL_FILE, sheet_name="🏢 All Companies", skiprows=2)
    df.columns = [c.strip() for c in df.columns]
    
    # Isolate targets with no emails
    missing_df = df[df["Email (if found)"].isna() | (df["Email (if found)"].astype(str).str.strip() == "")]
    targets = missing_df.head(5).to_dict(orient="records") # Test first 5 targets as a pilot run
    
    if not targets:
        print("[OK] No missing emails in database.")
        return
        
    print(f"Starting Playwright + OCR enrichment pipeline for {len(targets)} target websites...")
    results = {}
    
    async with async_playwright() as playwright:
        for t in targets:
            name = t["Company Name"]
            url = t.get("Website", "")
            emails = await crawl_site_with_playwright_ocr(playwright, name, url)
            if emails:
                results[name.lower().strip()] = emails
                
    # Update spreadsheet if emails found
    if results:
        print("\nUpdating Excel database with new Playwright OCR leads...")
        try:
            wb = openpyxl.load_workbook(EXCEL_FILE)
            for sheet_name in ["🏢 All Companies", "📧 Cold Mail Tracker"]:
                if sheet_name not in wb.sheetnames:
                    continue
                ws = wb[sheet_name]
                col_map = {ws.cell(row=3 if sheet_name == "🏢 All Companies" else 2, column=col).value: col 
                           for col in range(1, ws.max_column + 1)}
                
                name_col = col_map.get("Company Name")
                email_col = col_map.get("Email (if found)")
                
                if not name_col or not email_col:
                    continue
                
                start_row = 4 if sheet_name == "🏢 All Companies" else 3
                updated = 0
                for row in range(start_row, ws.max_row + 1):
                    n_val = ws.cell(row=row, column=name_col).value
                    if n_val:
                        key = str(n_val).strip().lower()
                        if key in results:
                            ws.cell(row=row, column=email_col, value=results[key])
                            updated += 1
                            
                print(f"  Updated sheet '{sheet_name}': {updated} new entries.")
            wb.save(EXCEL_FILE)
            print("[OK] Excel updated in place!")
        except Exception as e:
            print(f"[Excel Error] Failed to write back: {e}")

if __name__ == "__main__":
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
