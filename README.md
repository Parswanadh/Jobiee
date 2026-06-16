# Bangalore AI Scraper

## Overview
Automated pipeline for discovering senior AI/ML/hardware engineers, incubators,
and companies — generates personalized cold outreach emails.

## Architecture

```
core.cli --stages STAGE1,STAGE2  →  Pipeline  →  Stage.run()
                                            ├── scrape       (web scraper)
                                            ├── enrich       (LLM enrichment)
                                            ├── export       (Excel/SQLite)
                                            ├── discover-dev (5 discovery sources)
                                            ├── discover-incubators
                                            └── cold-mail    (generate + send)
```

## Prerequisites
- Python 3.11+
- NVIDIA NIM API key (free tier available)
- GitHub personal access token (for 5000 req/hr rate limit)
- Playwright: `playwright install chromium`
- Install: `pip install -r requirements.txt`

## Quick Start

1. Copy .env.example → .env and fill secrets
2. Run full pipeline: `python -m core.cli`
3. Run dev discovery: `python -m core.cli --stages discover-dev --limit 20 --dry-run`
4. Run incubators: `python -m core.cli --stages discover-incubators --dry-run`
5. Test Gemini keys: `python tools/check_gemini_keys.py`

## CLI Usage

### Stages
| Stage | Description | Flags |
|-------|-------------|-------|
| discover-dev | Senior devs from GitHub + arXiv + Semantic Scholar + career pages | --limit N, --dry-run |
| discover-incubators | Accelerators/incubators/resource programs | --dry-run |
| scrape | Web scrape company data | — |
| enrich | LLM enrichment (Gemini + NIM) | — |
| export | Excel export | --output PATH |
| cold-mail | Generate + send cold emails | --limit N, --dry-run |

### Examples
```bash
# Discover senior devs (dry run)
python -m core.cli --stages discover-dev --limit 10 --dry-run

# Discover incubators (write to DB)
python -m core.cli --stages discover-incubators

# Full company pipeline
python -m core.cli --stages scrape,enrich,export

# Everything
python -m core.cli
```

## Development

### Lint/Format
```bash
ruff check .
ruff format . --check
```

### Project Structure
```
bangalore_ai_scraper/
├── core/           Pipeline framework (Stage ABC, CLI)
├── shared/         Utilities (settings, models, utils, exceptions)
├── dev_discovery/  5 dev discovery sources
│   └── sources/    github, github_orgs, conferences, scholar, career_pages
├── incubator_discovery/  Incubator scraper
├── tools/          Gemini key tester
├── data/           SQLite databases
├── no_rel/         Archived legacy files
├── docs/           Specs and plans
├── config.py       Configuration
├── env_loader.py   .env secrets loader
├── llm.py          Unified LLM client (Gemini + NIM adapters)
├── db.py           SQLite DB
└── excel_layout.py Excel layout constants
```

## Deployment
- **Current**: Linux laptop + Android phone (4GB RAM)
- **Recommended**: GitHub Actions (free, weekly cron)
- **Alternative**: Docker (see Dockerfile)

## Legal Notes
- Scraping public data is protected under hiQ v LinkedIn (9th Circuit)
- Cold emails must include unsubscribe mechanism per CAN-SPAM
- GitHub data: respect API rate limits and ToS
