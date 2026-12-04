"""CLI entry point. Select pipeline stages via --stages flag.

Usage:
    python -m core.cli --stages scrape,enrich,export
    python -m core.cli --stages discover-dev --limit 20 --dry-run
    python -m core.cli --stages discover-incubators --dry-run
    python -m core.cli --stages cold-mail --limit 5
"""

import argparse
import logging
import os
import tempfile

from core.stage import Pipeline
from shared.exceptions import ScraperError

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

# Set progress file for dashboard live view
if "PIPELINE_PROGRESS_FILE" not in os.environ:
    os.environ["PIPELINE_PROGRESS_FILE"] = os.path.join(tempfile.gettempdir(), "pipeline_progress.jsonl")
from core.stages import (  # noqa: E402 -- env must be set before stage import reads it
    ColdMailStage,
    DevDiscoveryStage,
    EnrichStage,
    ExportStage,
    HardwareResearchStage,
    IncubatorStage,
    ScholarStage,
    ScrapeStage,
)

ALL_STAGES = {
    "scrape": ScrapeStage,
    "enrich": EnrichStage,
    "export": ExportStage,
    "discover-dev": DevDiscoveryStage,
    "discover-incubators": IncubatorStage,
    "cold-mail": ColdMailStage,
    "discover-scholar": ScholarStage,
    "discover-hardware": HardwareResearchStage,
}


def main():
    """Parse CLI args, build pipeline, run it."""
    parser = argparse.ArgumentParser(
        prog="bangalore-ai",
        epilog="""Examples:
  python -m core.cli --stages discover-dev --limit 10 --dry-run
  python -m core.cli --stages discover-incubators
  python -m core.cli --stages scrape,enrich,export
  python -m core.cli --stages cold-mail --limit 5 --dry-run
""",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--stages", default="",
                        help="Comma-separated stage names. Empty = all stages.")
    parser.add_argument("--limit", type=int, default=50,
                        help="Limit per source for discovery stages")
    parser.add_argument("--dry-run", action="store_true",
                        help="Simulate without writing to DB/Excel")
    parser.add_argument("--output", default="data/samples/bangalore_ai_companies_enriched.xlsx",
                        help="Output path for export stage")
    args = parser.parse_args()

    stage_names = [s.strip() for s in args.stages.split(",") if s.strip()]
    config = {
        "stages": stage_names, "limit": args.limit,
        "dry_run": args.dry_run, "output": args.output,
    }

    selected = []
    for name in (stage_names or list(ALL_STAGES.keys())):
        cls = ALL_STAGES.get(name)
        if not cls:
            print(f"Unknown stage: {name}. Available: {', '.join(ALL_STAGES.keys())}")
            raise ScraperError(f"Unknown stage: {name}. Available: {', '.join(ALL_STAGES.keys())}")
        selected.append(cls())

    pipeline = Pipeline(selected, config)
    pipeline.run()


if __name__ == "__main__":
    main()
