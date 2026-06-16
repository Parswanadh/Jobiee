"""
Gmail IMAP Bounce & Reply Analyzer.
Connects via IMAP to scan your inbox for bounce notifications (Mailer-Daemon, Delivery Failure)
and actual human responses, mapping them back to your Bangalore AI CRM.
"""

import os
import sys
import json
import imaplib
import email
from email.header import decode_header
import re
import pandas as pd
import openpyxl
from colorama import Fore, Style, init
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from env_loader import get_smtp_password

init(autoreset=True)

PROFILE_FILE = "user_profile.json"
EXCEL_FILE = "india_ai_companies_enriched.xlsx"

def load_user_profile():
    if not os.path.exists(PROFILE_FILE):
        print(Fore.RED + f"[Error] Profile file '{PROFILE_FILE}' not found!")
        sys.exit(1)
    with open(PROFILE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def clean_header(header_val):
    """Decode email header values safely."""
    if not header_val:
        return ""
    decoded = decode_header(header_val)
    parts = []
    for val, encoding in decoded:
        if isinstance(val, bytes):
            try:
                parts.append(val.decode(encoding or 'utf-8', errors='ignore'))
            except Exception:
                parts.append(val.decode('latin1', errors='ignore'))
        else:
            parts.append(str(val))
    return "".join(parts).strip()

def extract_bounced_email(body_text):
    """Scan email body for the failed recipient address."""
    # Look for standard "To: xxx@xxx.com" or "Failed recipient: xxx@xxx.com" patterns
    patterns = [
        r'To:\s*([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7})',
        r'failed:\s*([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7})',
        r'recipient:\s*([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7})',
        r'\b([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7})\b\s+Address not found',
        r'Diagnostic-Code:.*?([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7})'
    ]
    for pattern in patterns:
        matches = re.findall(pattern, body_text, re.IGNORECASE | re.DOTALL)
        if matches:
            return matches[0].lower().strip()
    
    # Generic email regex fallback in body
    all_emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b', body_text)
    # Filter out system or sender emails
    filtered = [e.lower().strip() for e in all_emails if not any(x in e.lower() for x in ['gmail.com', 'google.com', 'mailer-daemon'])]
    if filtered:
        return filtered[0]
    return ""

def main():
    print(Fore.CYAN + Style.BRIGHT + "\n=== LAUNCHING GMAIL INBOX BOUNCE & REPLY ANALYZER ===")
    
    profile = load_user_profile()
    settings = profile["email_settings"]
    
    username = settings.get("smtp_username")
    password = settings.get("smtp_password") or get_smtp_password()
    
    if not username or not password:
        print(Fore.RED + "[Error] Email credentials missing from user_profile.json or .env")
        return
        
    print(Fore.CYAN + f"  Connecting to Gmail IMAP server (imap.gmail.com) for {username}...")
    
    try:
        # Connect to Gmail IMAP
        mail = imaplib.IMAP4_SSL("imap.gmail.com", 993)
        mail.login(username, password)
        
        # 1. Fetch Inbox emails
        mail.select("inbox")
        
        # Search for bounce messages (received from mailer-daemon or containing typical failure terms)
        # Search options: FROM mailer-daemon, SUBJECT "Failure", SUBJECT "Undeliverable", SUBJECT "Delivery"
        status, data = mail.search(None, '(OR (FROM "mailer-daemon@googlemail.com") (OR (SUBJECT "Failure") (OR (SUBJECT "Undeliverable") (SUBJECT "Delivery Status"))))')
        
        bounces = []
        human_replies = []
        
        if status == 'OK' and data[0]:
            mail_ids = data[0].split()
            print(Fore.CYAN + f"  Found {len(mail_ids)} potential delivery report/bounce emails in your inbox.")
            
            # Read last 30 bounce emails (most recent first)
            for m_id in reversed(mail_ids[-30:]):
                status, msg_data = mail.fetch(m_id, "(RFC822)")
                if status != 'OK':
                    continue
                    
                raw_email = msg_data[0][1]
                msg = email.message_from_bytes(raw_email)
                
                subject = clean_header(msg["Subject"])
                sender = clean_header(msg["From"])
                date_val = clean_header(msg["Date"])
                
                # Extract body
                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        content_type = part.get_content_type()
                        if content_type == "text/plain":
                            try:
                                body += part.get_payload(decode=True).decode('utf-8', errors='ignore')
                            except Exception:
                                pass
                else:
                    body = msg.get_payload(decode=True).decode('utf-8', errors='ignore')
                    
                # Analyze if it is a bounce
                is_bounce = False
                if "mailer-daemon" in sender.lower() or "failure" in subject.lower() or "undelivered" in subject.lower() or "delivery status" in subject.lower():
                    is_bounce = True
                    
                if is_bounce:
                    bounced_to = extract_bounced_email(body)
                    if not bounced_to and bounced_to != "":
                        # Try to match inside subject
                        subject_emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b', subject)
                        if subject_emails:
                            bounced_to = subject_emails[0].lower().strip()
                            
                    if bounced_to:
                        bounces.append({
                            "sender": sender,
                            "subject": subject,
                            "date": date_val,
                            "bounced_email": bounced_to
                        })
                else:
                    # It's an inbox email that is NOT a bounce! It might be a human reply!
                    # Only count it as reply if it is in response to your cold outreach
                    if "re:" in subject.lower() or "fw:" in subject.lower() or "intern" in subject.lower() or "parswanadh" in body.lower():
                        human_replies.append({
                            "sender": sender,
                            "subject": subject,
                            "date": date_val,
                            "body_preview": body[:150].strip().replace("\n", " ")
                        })
        else:
            print(Fore.YELLOW + "  No bounce reports found in INBOX.")
            
        # 2. Let's also check your Sent folder to verify what was sent successfully
        # List folders to find Sent folder name (typically '[Gmail]/Sent Mail' or 'Sent')
        sent_folder = None
        status, folders = mail.list()
        if status == 'OK':
            for f in folders:
                f_name = f.decode('utf-8')
                if "sent" in f_name.lower():
                    # Extract the folder name inside quotes or last word
                    match = re.search(r'"([^"]+)"\s*$', f_name)
                    if match:
                        sent_folder = match.group(1)
                    else:
                        sent_folder = f_name.split()[-1]
                    break
                    
        sent_emails = []
        if sent_folder:
            print(Fore.CYAN + f"  Accessing Sent folder: '{sent_folder}'...")
            # Wrap folder name in double quotes to handle spaces and brackets in Gmail
            mail.select(f'"{sent_folder}"')
            # Fetch sent emails
            status, sent_data = mail.search(None, 'ALL')
            if status == 'OK' and sent_data[0]:
                sent_ids = sent_data[0].split()
                print(Fore.CYAN + f"  Total sent emails logged in account: {len(sent_ids)}")
                
                # Fetch last 30 sent emails (headers only for extreme speed and safety)
                for s_id in reversed(sent_ids[-30:]):
                    try:
                        status, msg_data = mail.fetch(s_id, "(BODY[HEADER])")
                        if status == 'OK' and msg_data and msg_data[0]:
                            raw_email = msg_data[0][1]
                            msg = email.message_from_bytes(raw_email)
                            
                            subject = clean_header(msg["Subject"])
                            recipient = clean_header(msg["To"])
                            date_val = clean_header(msg["Date"])
                            
                            if recipient:
                                sent_emails.append({
                                    "recipient": recipient,
                                    "subject": subject,
                                    "date": date_val
                                })
                    except Exception:
                        # Gracefully skip any individual corrupted emails
                        pass
                            
        # Log analysis
        print("\n" + "="*50)
        print("                 ANALYSIS REPORT                ")
        print("="*50)
        
        # Unique Bounces
        unique_bounces = {}
        for b in bounces:
            email_addr = b["bounced_email"]
            if email_addr not in unique_bounces:
                unique_bounces[email_addr] = b
                
        print(Fore.GREEN + f"\n[Sent Messages Logs] Scraped {len(sent_emails)} sent messages:")
        for s in sent_emails[:15]:
            print(f"  - Sent to: {Fore.YELLOW}{s['recipient']}{Fore.WHITE} | Subject: {s['subject'][:40]}... on {s['date']}")
            
        print(Fore.RED + f"\n[Delivery Bounces] Found {len(unique_bounces)} unique email bounces (Address Not Found):")
        for addr, details in unique_bounces.items():
            print(f"  - Bounced: {Fore.RED}{addr}{Fore.WHITE} | Date: {details['date']}")
            print(f"    Subject: {details['subject'][:60]}")
            
        print(Fore.GREEN + f"\n[Human Replies] Found {len(human_replies)} potential non-bounce replies:")
        for r in human_replies:
            print(f"  - From: {Fore.GREEN}{r['sender']}{Fore.WHITE} | Subject: {r['subject']} | Date: {r['date']}")
            print(f"    Preview: {r['body_preview'][:100]}...")

        # 3. Synchronize Bounces back to Excel CRM
        if unique_bounces and os.path.exists(EXCEL_FILE):
            print(Fore.CYAN + f"\nUpdating Excel CRM tracking sheet to mark bounces...")
            try:
                wb = openpyxl.load_workbook(EXCEL_FILE)
                updated_count = 0
                
                for sheet_name in ["🏢 All Companies", "📧 Cold Mail Tracker"]:
                    if sheet_name not in wb.sheetnames:
                        continue
                    ws = wb[sheet_name]
                    
                    # Map headers
                    col_map = {ws.cell(row=3 if sheet_name == "🏢 All Companies" else 2, column=col).value: col 
                               for col in range(1, ws.max_column + 1)}
                    
                    name_col = col_map.get("Company Name")
                    email_col = col_map.get("Email (if found)")
                    status_col = col_map.get("Notes / Cold Mail Status") or col_map.get("Status")
                    notes_col = col_map.get("Response / Notes")
                    
                    if not name_col or not email_col:
                        continue
                        
                    start_row = 4 if sheet_name == "🏢 All Companies" else 3
                    
                    for row in range(start_row, ws.max_row + 1):
                        email_val = str(ws.cell(row=row, column=email_col).value).strip().lower()
                        c_name = str(ws.cell(row=row, column=name_col).value).strip()
                        
                        # Match bounced email
                        matched_bounce = None
                        for bounced_addr in unique_bounces:
                            # Match direct or comma-separated sub-elements
                            if bounced_addr in email_val:
                                matched_bounce = bounced_addr
                                break
                                
                        if matched_bounce:
                            # Update to Bounced
                            if status_col:
                                cell = ws.cell(row=row, column=status_col)
                                cell.value = "Bounced"
                                # Light gray fill for bounces
                                cell.fill = openpyxl.styles.PatternFill(start_color="e9ecef", end_color="e9ecef", fill_type="solid")
                                cell.font = openpyxl.styles.Font(name="Segoe UI", bold=True, color="6c757d")
                            if notes_col:
                                ws.cell(row=row, column=notes_col, value=f"Bounce notification: Recipient email [{matched_bounce}] not found.")
                            updated_count += 1
                            
                wb.save(EXCEL_FILE)
                print(Fore.GREEN + f"  [Spreadsheet] Successfully marked {updated_count} companies as Bounced in Excel CRM!")
            except Exception as e:
                print(Fore.RED + f"  [Spreadsheet Error] Failed to update CRM: {e}")
                
        mail.close()
        mail.logout()
        
    except Exception as e:
        print(Fore.RED + f"[IMAP Connection Error] Failed: {e}")

if __name__ == "__main__":
    main()
