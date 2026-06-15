"""Normalise names, dedup devs by email or normalised name."""

import re


def normalise_name(name: str) -> str:
    name = name.lower().strip()
    name = re.sub(r"\s+", " ", name)
    name = re.sub(r"[^a-z0-9\s]", "", name)
    return name


def dedup(devs: list[dict]) -> list[dict]:
    seen_emails = set()
    seen_names = set()
    result = []
    for d in devs:
        email = d.get("email", "").strip().lower()
        name_key = normalise_name(d.get("full_name", ""))
        if email and email in seen_emails:
            continue
        if name_key and name_key in seen_names:
            continue
        if email:
            seen_emails.add(email)
        if name_key:
            seen_names.add(name_key)
        result.append(d)
    return result
