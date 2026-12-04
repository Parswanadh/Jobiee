# bangalore_ai_scraper — zero-keys job finder that tailors your resume

[![ci](https://github.com/Parswanadh/bangalore_ai_scraper/actions/workflows/ci/badge.svg)](https://github.com/Parswanadh/bangalore_ai_scraper/actions)
![python](https://img.shields.io/badge/python-3.11+-blue)
![license](https://img.shields.io/badge/license-MIT-green)
![keys](https://img.shields.io/badge/keys-none%20required-brightgreen)
![offline](https://img.shields.io/badge/offline-first-orange)
![FastAPI](https://img.shields.io/badge/FastAPI-dashboard-red)
![Rich](https://img.shields.io/badge/Rich-TUI-purple)
![SQLite](https://img.shields.io/badge/SQLite-local-lightgrey)

**Tell it who you are once. Get ranked Bangalore jobs. Approve one. Get a tailored resume. No API keys. No spam-apply. Nothing sends without you.**

- [⚡ 60-second demo](#-60-second-demo) · [Why this](#why-this-instead-of-the-other-50-job-tools) · [Use it](#use-it) · [How it works](#how-it-works) · [Repo map](#repo-map) · [Verify](#verify) · [Roadmap](#roadmap)

> ⭐ Star this if zero-keys job hunting sounds right — and open an issue with a JD that mistailored. That's the fastest way to improve matching.

---

## ⚡ 60-second demo

```bash
curl -fsSL https://github.com/Parswanadh/bangalore_ai_scraper/raw/main/install.sh | bash
source .venv/bin/activate
jobfinder onboard          # roles, skills, optional resume PDF → ~/.jobfinder/profile.json
jobfinder jobs --top 20    # ranked table with scores + matched keywords
jobfinder dashboard        # web UI: profile → approve jobs → tailor → download
```

Real output, zero keys, fresh clone (verified in CI + clean-room runs):

```
Top 5 jobs for you
┏━━━━━━━┳━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┳━━━━━━━━━┓
┃ Score ┃ Title          ┃ Company        ┃ Location        ┃ Matched ┃
┡━━━━━━━╇━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━╇━━━━━━━━━┩
│   100 │ AI/ML Intern   │ Sarvam AI      │ Bengaluru       │ ai/ml intern, llm, python, pytorch │
│    25 │ Computer Vision│ Uncanny Vision │ Bengaluru       │ python  │
│     0 │ RTL Design …   │ Ati Motors     │ Bengaluru       │         │
└───────┴────────────────┴────────────────┴─────────────────┴─────────┘
Match score: 85 (fallback)   # no keys → deterministic tailor, still a real resume
```

> 🎬 A 30-second screen recording of `onboard → jobs → tailor → dashboard` belongs here — recorded on a fresh clone with no `.env`. (Placeholder until captured; the ASCII session above is the real thing.)

---

## Why this instead of the other 50 job tools?

| | bangalore_ai_scraper | JobSpy / JobFunnel | resume-matcher | AutoJob-Finder | claude-job-hunter |
|---|---|---|---|---|---|
| Install | 1 command | pip / clone | Docker / BYOK | clone + React | plugin + sub |
| Keys required | **none** | none | BYOK / Ollama | Gemini/SMTP | Claude sub |
| Matching | rule overlap, scored | none / CSV filter | ATS score | LLM 0–100 | 8-dim AI score |
| Tailor | **approval-first, offline fallback** | — | per-JD + cover | auto bullets | resume + outreach |
| Cost per 100 jobs | **$0 offline, ~$0.46 capped** | $0 | ~$2–5 | ~$1–2 | high |
| UI | Rich TUI + 1-file dashboard | CLI / CSV | web builder | React + email | CLI + export |

Full table + token math: [`docs/COMPARISON.md`](docs/COMPARISON.md) · [`docs/TOKEN_BUDGET.md`](docs/TOKEN_BUDGET.md)

**Three things we own:**

1. **Zero-keys router** — auto-detects OpenCode Zen → Claude CLI → Codex → Gemini/NIM → offline fallback. Logs `mode` per call, never logs secrets, reuses one session ID. Competitors crash without a key or subscription.
2. **Cheap-filter → LLM-last** — HTML stripped (−70%), jobs deduped by URL + normalized title+company, deterministic score first, LLM only on survivors (caps: score 300, tailor 1200). Duplicates never touch the model.
3. **Approval-first + offline-first** — sample jobs + rule match/tailor run with no network. Auto-apply tools submit for you; this one asks.

---

## Use it

```bash
jobfinder onboard              # interactive; resume PDF auto-extracts skills
jobfinder jobs --top 20        # ranked: Score | Title | Company | Matched
jobfinder jobs --live --top 30 # + live scrapers (DDG/Internshala/careers), capped
echo "Python PyTorch LLM Bengaluru" | jobfinder tailor --out tailored.md
jobfinder dashboard --port 8000  # http://127.0.0.1:8000 — Profile / Jobs / Tailor tabs
```

Web UI in one file (`app/index.html` + `app/main.py`): upload resume PDF → **Refresh matches** → tick approved → **Tailor resume** → download `.md`.

No keys? You get the full loop in fallback mode (`mode: fallback`). Add keys later for LLM polish:

```bash
cp .env.example .env   # GEMINI_API_KEYS / NVIDIA_API_KEY / GITHUB_TOKEN / SMTP_PASSWORD
```

<details>
<summary>Legacy senior-dev pipeline (still works)</summary>

The original outreach engine lives on under `jobfinder pipeline` and the dashboard's Devs tab — GitHub/arXiv/Scholar/career-page discovery, NIM-scored tiers, cold-mail drafts:

```bash
jobfinder pipeline -- --stages discover-dev --limit 20 --dry-run
```

</details>

---

## How it works

```
onboard (profile_store.py → ~/.jobfinder/profile.json)
  └─► rank (job_matcher.py: dedupe → strip_html → score_job)
        └─► approve (TUI table / dashboard checkboxes)
              └─► tailor (resume_tailor.py via model_router.py, caps enforced)
```

`model_router.py` probes in order — `OPENCODE_API_KEY` (Zen, `opencode-go/*`, `x-opencode-session`) → `claude` CLI session (shell-out, tokens never read) → Codex/opencode-openai sign-in (not `OPENAI_API_KEY`) → Gemini/NIM from env → offline. Every call logs `mode/task/max_tokens/session`, never secrets.

---

## Repo map

```
jobfinder.py / job_matcher.py / profile_store.py / resume_tailor.py / model_router.py
    ^ product: onboard → rank → approve → tailor (all offline-capable)
core/  pluggable pipeline (Stage ABC, 8 stages incl. legacy scrape/enrich/export)
scraper.py  ai_enricher.py  nim_enricher.py  cold_mail_automation.py  research_hardware.py
config.py  db.py  env_loader.py  llm.py  excel_exporter.py  excel_layout.py  main.py
app/  FastAPI + single-file dashboard (profile/jobs/tailor/devs)
docs/  COMPARISON.md  TOKEN_BUDGET.md  LOOP_PLAN.md (+ scraping notes)
tools/  key tester etc.        no_rel/  archived legacy experiments
tests/  14 pytest (matcher, tailor, profile, router/strip/dedupe/caps)
```

Root keeps only live code + standard files. Dead experiments (`agentic_outreach_pipeline`, `pipeline_complete`, `run_*`, `website_enricher`, `rules.md`) live in `no_rel/`. Run outputs (`*.xlsx`, `*.db`, `.env`, `.jobfinder/`) are gitignored — samples already tracked stay as-is.

---

## Verify

<details>
<summary>What CI runs (click to expand)</summary>

```bash
python -m ruff check jobfinder.py job_matcher.py resume_tailor.py profile_store.py model_router.py tests/ core/ shared/ app/
python -m pytest -q            # 14 passed
jobfinder jobs --top 5
echo "Python PyTorch" | jobfinder tailor --out /tmp/t.md
python -c "import app.main; print(sorted(r.path for r in app.main.app.routes if r.path.startswith('/api')))"
```

</details>

---

## Roadmap

- [ ] Live JD ingest hardened (per-source timeout/cap, discovery off by default)
- [ ] Approve→tailor one-click tracing in dashboard
- [ ] Measured 10-JD token table in `docs/TOKEN_BUDGET.md`
- [ ] Resume PDF export template
- [ ] 30-second demo GIF (placeholder above) + star-history graph

---

Built by [Balcha Venkata Parswanadh](https://github.com/Parswanadh) — B.Tech ECE, Amrita Bengaluru '28. Issues with mistailored JDs welcome; that's the training data.

MIT — see `LICENSE`. Small PRs welcome (`CONTRIBUTING.md`).
