"""Normalise names, dedup devs by email or normalised name + company."""

import re

_NAME_BLOCKLIST = [
    "page not found", "top trending", "three routes back",
    "sign in", "sign up", "loading", "error", "404",
    "search results", "how to", "what is", "the best",
    "roundup", "quick start", "getting started", "page not found ",
]


def _valid_name(name: str) -> bool:
    if not name or len(name) < 3:
        return False
    lower = name.lower()
    if any(b in lower for b in _NAME_BLOCKLIST):
        return False
    parts = re.split(r'[\s-]+', name.strip())
    return len(parts) >= 2 and all(len(p) < 40 for p in parts)


def normalise_name(name: str) -> str:
    """Lowercase, collapse whitespace, strip non-alphanumeric chars."""
    name = name.lower().strip()
    name = re.sub(r"\s+", " ", name)
    name = re.sub(r"[^a-z0-9\s]", "", name)
    return name


def dedup(devs: list[dict]) -> list[dict]:
    """Remove duplicate devs by email or normalised name+company."""
    seen_emails = set()
    seen_name_company = set()
    result = []
    for d in devs:
        if not _valid_name(d.get("full_name", "")):
            continue
        email = d.get("email", "").strip().lower()
        name_key = normalise_name(d.get("full_name", ""))
        company_key = normalise_name(d.get("company", ""))
        name_company = f"{name_key}|{company_key}"

        if email and email in seen_emails:
            continue
        if name_key and company_key and name_company in seen_name_company:
            continue

        if email:
            seen_emails.add(email)
        if name_key and company_key:
            seen_name_company.add(name_company)
        result.append(d)
    return result
