"""Scrape incubator and resource program listings."""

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


def scrape_single(entry: dict) -> dict:
    try:
        resp = requests.get(entry["url"], timeout=15)
        soup = BeautifulSoup(resp.text, "lxml")
        text = soup.get_text(separator=" ", strip=True)[:500]
        return {
            "name": entry["name"],
            "type": entry["type"],
            "eligibility": text[:300],
            "application_url": entry["url"],
            "benefits": "",
            "deadline": "",
            "source": entry["url"],
        }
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
