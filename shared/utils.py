"""Shared utility functions consolidated from across the codebase."""

import json
import re
import threading
from typing import Any

_print_lock = threading.Lock()


def tprint(*args, **kwargs):
    with _print_lock:
        print(*args, **kwargs)


def parse_json(text: str) -> list | dict:
    """Strip markdown fences, extract first JSON array or object, parse. Returns [] on failure."""
    text = re.sub(r"```(?:json)?\s*", "", text)
    text = re.sub(r"```", "", text).strip()
    for pat in [r"\[.*\]", r"\{.*\}"]:
        m = re.search(pat, text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group())
            except Exception:
                pass
    try:
        return json.loads(text)
    except Exception:
        return []


def clean_email(email: str) -> str:
    """Validate and sanitize email. Returns empty string if invalid or honeypot."""
    if not email:
        return ""
    email_lower = email.lower().strip().rstrip('.,;:-_()[]{}<> ')
    # Strip junk appended during text scraping: "info@company.comor"
    for suffix in ['.com', '.in', '.co', '.ai', '.org', '.net', '.io', '.tech']:
        for junk in ['or', 'and', 'to', 'for', 'at', 'is', 'the', 'with']:
            target = suffix + junk
            if email_lower.endswith(target):
                email_lower = email_lower.split(target)[0] + suffix
                break
    if not re.match(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,7}$', email_lower):
        return ""
    username_part = email_lower.split('@')[0]
    domain_part = email_lower.split('@')[-1]
    # Filter asset files mistaken for email
    if any(ext in domain_part for ext in ['.js', '.css', '.png', '.jpg', '.jpeg', '.gif', '.svg']):
        return ""
    # Honeypot placeholders
    honeypots = ['jane.doe', 'john.doe', 'jane', 'john', 'yourname', 'your.name',
                 'you', 'email', 'mail', 'test', 'temp', 'first.last', 'firstlast',
                 'placeholder', 'dummy', 'adminhead', 'academichead', 'trademarks']
    if username_part in honeypots:
        return ""
    # Placeholder domains
    if any(k in domain_part for k in ['wix', 'sentry', 'example', 'yourcompany',
                                       'yourdomain', 'website', 'squarespace',
                                       'shopify', 'wpengine', 'bootstrap']):
        return ""
    return email_lower


def norm(v: Any) -> str:
    """Coerce any value to a clean string. List->comma-joined, dict->str, None->''."""
    if isinstance(v, list):
        return ", ".join(str(x) for x in v)
    if isinstance(v, dict):
        return str(v)
    if v is None:
        return ""
    return str(v)


def normalize_name(name: str) -> str:
    """Lowercase, collapse whitespace, strip non-alphanumeric chars."""
    name = name.lower().strip()
    name = re.sub(r"\s+", " ", name)
    name = re.sub(r"[^a-z0-9\s]", "", name)
    return name


# UK spelling alias — single implementation, keep both signatures working.
normalise_name = normalize_name
