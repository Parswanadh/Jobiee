"""Normalise names, dedup devs by email or normalised name + company."""

import re


def normalise_name(name: str) -> str:
    name = name.lower().strip()
    name = re.sub(r"\s+", " ", name)
    name = re.sub(r"[^a-z0-9\s]", "", name)
    return name


def dedup(devs: list[dict]) -> list[dict]:
    seen_emails = set()
    seen_name_company = set()
    result = []
    for d in devs:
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
