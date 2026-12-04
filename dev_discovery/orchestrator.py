"""Run all dev discovery sources, score, dedup, write to DB."""

import argparse
import logging

from core.stage import write_progress
from pipeline.db import DB
from dev_discovery.dedup import dedup
from dev_discovery.scorer import score_all
from dev_discovery.sources import career_pages, conferences, github, github_orgs, scholar

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def run(limit_per_source: int = 50, dry_run: bool = False) -> int:
    """Discover devs from all sources, dedup, score, write to DB. Returns count written."""
    logger.info("Starting dev discovery...")

    all_devs = []
    write_progress("discover-dev", "running", "github...")
    all_devs.extend(github.discover(limit=limit_per_source))
    write_progress("discover-dev", "running", "github_orgs...")
    all_devs.extend(github_orgs.discover(limit=limit_per_source))
    write_progress("discover-dev", "running", "arxiv...")
    all_devs.extend(conferences.discover(limit=limit_per_source))
    write_progress("discover-dev", "running", "career_pages...")
    all_devs.extend(career_pages.discover(limit=limit_per_source))
    write_progress("discover-dev", "running", "semantic_scholar...")
    all_devs.extend(scholar.discover(limit=limit_per_source))

    logger.info(f"Raw devs before dedup: {len(all_devs)}")
    all_devs = dedup(all_devs)
    logger.info(f"After dedup: {len(all_devs)}")

    all_devs = score_all(all_devs)

    if dry_run:
        for d in all_devs[:10]:
            logger.info(f"  [{d['tier']}] {d['full_name']} — {d.get('email', 'no email')}")
        logger.info(f"Dry run: {len(all_devs)} devs scored, not writing to DB.")
        return len(all_devs)

    db = DB()
    try:
        written = 0
        for d in all_devs:
            dev_id = db.upsert_dev(d)
            company = d.get("company", "").strip()
            if company and dev_id:
                try:
                    db.link_dev_to_company(dev_id, company)
                except Exception as e:
                    logger.warning(f"Failed to link {d.get('full_name')} to {company}: {e}")
            written += 1
    finally:
        db.close()

    logger.info(f"Written {written} devs to DB.")
    return written


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int, default=50)
    args = parser.parse_args()
    run(limit_per_source=args.limit, dry_run=args.dry_run)
