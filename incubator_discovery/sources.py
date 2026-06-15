"""Scrape incubator and resource program listings."""

import re
import json as json_mod
import requests
import logging
from bs4 import BeautifulSoup
from db import DB
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)

INCUBATOR_URLS = [
    {"name": "YC Startup School", "url": "https://www.startupschool.org/", "type": "accelerator"},
    {"name": "Startup India", "url": "https://www.startupindia.gov.in/", "type": "government"},
    {"name": "DPIIT Recognition", "url": "https://www.startupindia.gov.in/content/sih/en/startup-scheme.html", "type": "government"},
    {"name": "AWS Activate", "url": "https://aws.amazon.com/activate/", "type": "compute_credits"},
    {"name": "Google for Startups", "url": "https://startup.google.com/", "type": "accelerator"},
    {"name": "NVIDIA Inception", "url": "https://www.nvidia.com/en-us/startups/", "type": "compute_credits"},
]


def _scrape_with_playwright(url: str) -> str:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(url, timeout=20000)
            page.wait_for_load_state("networkidle")
            html = page.content()
            browser.close()
            return html
    except Exception as e:
        logger.warning(f"Playwright fallback failed for {url}: {e}")
        return ""


def _extract_json(text: str) -> dict | None:
    text = re.sub(r"```(?:json)?\s*", "", text)
    text = re.sub(r"```", "", text).strip()
    for pat in [r"\{.*\}"]:
        m = re.search(pat, text, re.DOTALL)
        if m:
            try:
                return json_mod.loads(m.group())
            except Exception:
                pass
    return None


def _enrich_incubator(entry: dict, text: str) -> dict:
    prompt = f"""Extract structured data from this incubator page text.
Return JSON: {{"benefits": "...", "eligibility": "...", "deadline": "..."}}
Use empty string if not found.

Text: {text[:2000]}"""
    try:
        from shared.validation.verifier import call_nim
        raw = call_nim(prompt, model="meta/llama-3.3-70b-instruct")
        enriched = _extract_json(raw) or {}
        entry["benefits"] = enriched.get("benefits", entry.get("benefits", ""))
        entry["eligibility"] = enriched.get("eligibility", entry.get("eligibility", ""))
        entry["deadline"] = enriched.get("deadline", entry.get("deadline", ""))
    except Exception as e:
        logger.warning(f"NIM enrichment failed for {entry['name']}: {e}")
    return entry


def scrape_single(entry: dict) -> dict:
    try:
        resp = requests.get(entry["url"], timeout=15)
        text = ""
        if resp.status_code == 200 and resp.text.strip():
            soup = BeautifulSoup(resp.text, "lxml")
            text = soup.get_text(separator=" ", strip=True)[:500]

        if not text:
            html = _scrape_with_playwright(entry["url"])
            if html:
                soup = BeautifulSoup(html, "lxml")
                text = soup.get_text(separator=" ", strip=True)[:500]

        result = {
            "name": entry["name"],
            "type": entry["type"],
            "eligibility": text[:300],
            "application_url": entry["url"],
            "benefits": "",
            "deadline": "",
            "source": entry["url"],
        }

        if text:
            result = _enrich_incubator(result, text)

        return result
    except Exception as e:
        logger.error(f"Failed to scrape {entry['name']}: {e}")
        return {
            "name": entry["name"],
            "type": entry["type"],
            "eligibility": "",
            "application_url": entry["url"],
            "benefits": "",
            "deadline": "",
            "source": entry["url"],
        }


def discover() -> list[dict]:
    results = []
    with ThreadPoolExecutor(max_workers=len(INCUBATOR_URLS)) as pool:
        futures = {pool.submit(scrape_single, e): e["name"] for e in INCUBATOR_URLS}
        for future in as_completed(futures):
            results.append(future.result())
    return results


def run(dry_run: bool = False):
    logger.info("Starting incubator discovery...")
    incs = discover()
    logger.info(f"Found {len(incs)} incubators/programs")

    if dry_run:
        for i in incs:
            logger.info(f"  {i['name']} ({i['type']})")
        return

    db = DB()
    for inc in incs:
        db.upsert_incubator(inc)
    db.close()
    logger.info(f"Written {len(incs)} incubators to DB.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    run(dry_run=args.dry_run)
