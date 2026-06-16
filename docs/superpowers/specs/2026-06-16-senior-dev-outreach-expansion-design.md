# Design: Senior Dev Outreach + Incubator Discovery Expansion

## Overview

Extend the existing Bangalore AI company scraper pipeline to support two new outreach tracks: senior-dev networking (GitHub/conference/career-page-sourced contacts) and incubator/resource-program discovery. Existing company→intern pipeline remains untouched.

## Architecture: Dual-Track

```
┌────────────────────────┐   ┌──────────────────────────┐
│ TRACK A (EXISTING)     │   │ TRACK B (NEW)            │
│ Companies / Intern     │   │ Senior Devs / Incubator  │
│                        │   │                          │
│ scraper.py ──► Excel   │   │ dev_discovery/           │
│ ai_enricher.py         │   │ ──► SQLite (outreach.db) │
│ nim_enricher.py        │   │ incubator_discovery/     │
│ cold_mail_automation   │   │ ──► SQLite (outreach.db) │
│                        │   │                          │
│ OUTPUT: .xlsx          │   │ shared/validation/       │
│                        │   │ ──► Pydantic schemas    │
│ No refactor needed     │   │ ──► Verifier retry loop  │
└────────────────────────┘   └──────────────────────────┘

Shared: env_loader.py | config.py | .env | NIM LLM router
```

## Database Schema (`data/outreach.db`)

### `devs`
| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | auto |
| full_name | TEXT NOT NULL | |
| email | TEXT UNIQUE | primary contact |
| company | TEXT | current employer |
| role | TEXT | job title |
| expertise_tags | TEXT | comma-sep: RTL, LangGraph, LLM |
| tier | INTEGER | 1=high-fame(~5% reply), 2=medium(~20%), 3=low-fame high-skill(~40%) |
| source | TEXT | github / conference / career_page |
| profile_url | TEXT | GitHub / LinkedIn / Scholar |
| scraped_at | TEXT | ISO datetime |
| outreach_status | TEXT | pending / sent / replied / bounced |
| notes | TEXT | freeform |

### `incubators`
| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | auto |
| name | TEXT UNIQUE | |
| type | TEXT | incubator/accelerator/grant/compute |
| eligibility | TEXT | requirements summary |
| application_url | TEXT | link |
| benefits | TEXT | description of benefits |
| deadline | TEXT | if applicable |
| source | TEXT | website scraped from |
| scraped_at | TEXT | ISO datetime |

### `dev_company_map`
| Column | Type |
|--------|------|
| dev_id | INTEGER FK→devs(id) |
| company_name | TEXT |

Links Track B devs back to Track A companies for cross-referencing.

## Dev Discovery Pipeline

### Module layout
```
dev_discovery/
├── __init__.py
├── orchestrator.py     — entry point: run all sources
├── sources/
│   ├── github.py       — public API, query by topic (langgraph, rtl, verilog, llm)
│   ├── conferences.py  — arXiv / Semantic Scholar by keyword
│   └── career_pages.py — Playwright crawl company team pages
├── scorer.py           — 3-tier classifier (NIM call)
├── dedup.py            — normalise names, dedup by email
└── verifier.py         — Pydantic + retry loop

incubator_discovery/
├── __init__.py
├── sources.py          — YC, Startup India, DPIIT, AWS Activate, Google for Startups
└── verifier.py         — same Pydantic pattern

shared/
└── validation/
    ├── models.py       — Pydantic schemas for all mail types
    └── verifier.py     — generic generate_verified() with tenacity retry
```

### Scorer logic
- **Tier 1** (>5K GitHub stars, >100 citations, known founder/C-suite) → ~5% reply
- **Tier 2** (500-5K stars, 10-100 citations, senior at known AI company) → ~15-25% reply
- **Tier 3** (<500 stars but strong commit graph, competent no social presence) → ~30-50% reply

Outreach batch ratio: 5x Tier 3 : 3x Tier 2 : 1x Tier 1.

### Dev sources
1. **GitHub API**: search users by topic (langgraph, verilog, pytorch, rtl-design), filter by follower count, location India, public repos.
2. **Semantic Scholar / arXiv**: search papers by keyword (edge AI, RTL accelerator, LLM agents), extract authors, cross-reference GitHub.
3. **Company career pages**: Playwright → team page → extract names + emails.

## Zero-Hallucination Mail Generation

### Pydantic models
```python
class SeniorDevMail(BaseModel):
    recipient_name: str
    subject: str                # ≤10 words
    body: str                   # 80-140 words
    projects_matched: list[str] # max 2
    personalization_detail: str # why this dev specifically

class IncubatorMail(BaseModel):
    recipient_name: str
    subject: str
    body: str
    program_name: str

class InternMail(BaseModel):
    recipient_name: str
    subject: str
    body: str
    projects_matched: list[str]
```

### Verifier loop
```
LLM prompt → NIM Mistral 675B → raw JSON → Pydantic model_validate_json()
                                         → valid: deliver
                                         → invalid: tenacity retry (max 3)
                                           error details fed back to LLM
```

### `shared/validation/verifier.py` (generic)
```python
@tenacity.retry(stop=stop_after_attempt(3), retry=retry_if_exception(ValidationError))
def generate_verified(prompt: str, model: type[BaseModel]) -> BaseModel:
    raw = call_nim(prompt)
    return model.model_validate_json(raw)
```

Existing `cold_mail_automation.py` imports `generate_verified` and replaces ad-hoc JSON parsing + critic pass.

## Key Health Check (Auto-Detect Alive Gemini Keys)

`env_loader.py` now probes all 7 Gemini keys on first `get_gemini_keys()` call:

- Parallel `ThreadPoolExecutor` tests each key against `gemini-2.5-flash`
- Alive keys cached for session lifetime
- Dead keys logged as warning, silently removed from rotation
- Zero alive keys → NIM-only fallback (already built into every consumer)

## Linux Compatibility

| Issue | Fix |
|-------|-----|
| Windows paths in `global_company_scraper.py:17`, `remote_job_scraper.py:18` | Use `pathlib.Path` or remove artifact writes |
| `playwright` browser requirement | Add `playwright install chromium` to setup instructions |

No other Windows-specific code found.

## NIM-Only LLM Config

Gemini kept in rotation when keys are alive. NIM Mistral 675B for structured generation. NIM Llama 3.3 70B for discovery/enrichment. Fallback chain: alive Gemini keys → NIM → error.

## Testing Strategy

- `dev_discovery/tests/test_dedup.py` — duplicate name/email detection
- `dev_discovery/tests/test_scorer.py` — mock NIM response, verify tier classification
- `shared/validation/tests/test_verifier.py` — mock NIM, verify retry on invalid JSON
- `env_loader/tests/test_key_health.py` — mock genai, verify dead key filtering

Integration test: `python -m dev_discovery.orchestrator --limit 5` scrapes a small batch, writes to SQLite.

## Non-Goals (stretch, not now)

- Career portal auto-submit (Lever, Greenhouse, Workday)
- LinkedIn DM automation
- Multiple email provider rotation
- Web UI dashboard

## Out of Scope

- Refactoring existing Track A code beyond importing `generate_verified()` in `cold_mail_automation.py`
- Replacing Excel CRM for Track A
- Adding data visualization
