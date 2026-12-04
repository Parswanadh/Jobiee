<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&height=110&section=header&text=Jobiee&fontSize=34&fontColor=ffffff" alt="Jobiee" />

<img src="https://readme-typing-svg.herokuapp.com?font=Fira+Code&pause=1200&color=58A6FF&center=true&vCenter=true&width=600&lines=Tell+it+who+you+are+once.;Get+ranked+Bangalore+jobs.;Approve.+Get+a+tailored+resume.;No+API+keys.+No+spam-apply." alt="typing intro" />

[![ci](https://github.com/Parswanadh/Jobiee/actions/workflows/ci/badge.svg)](https://github.com/Parswanadh/Jobiee/actions)
![python](https://img.shields.io/badge/python-3.11+-blue?style=flat-square)
![license](https://img.shields.io/badge/license-MIT-green?style=flat-square)
![keys](https://img.shields.io/badge/keys-none%20required-brightgreen?style=flat-square)
![offline](https://img.shields.io/badge/offline-first-orange?style=flat-square)

<img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/python/python-original.svg" width="30" alt="Python" />
<img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/fastapi/fastapi-original.svg" width="30" alt="FastAPI" />
<img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/sqlite/sqlite-original.svg" width="30" alt="SQLite" />
<img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/pandas/pandas-original.svg" width="30" alt="pandas" />
<img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/playwright/playwright-original.svg" width="30" alt="Playwright" />
<img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/docker/docker-original.svg" width="30" alt="Docker" />

</div>

- [⚡ 60-second demo](#-60-second-demo) · [Why this](#why-this-instead-of-the-other-50-job-tools) · [Use it](#use-it) · [How it works](#how-it-works) · [Repo map](#repo-map) · [Verify](#verify) · [Roadmap](#roadmap)

> ⭐ Star this if zero-keys job hunting sounds right — and open an issue with a JD that mistailored. That's the fastest way to improve matching.

---

## ⚡ 60-second demo

```bash
curl -fsSL https://github.com/Parswanadh/Jobiee/raw/main/install.sh | bash
source .venv/bin/activate
jobiee onboard          # roles, skills, optional resume PDF → ~/.jobiee/profile.json
jobiee jobs --top 20    # ranked table with scores + matched keywords
jobiee tui               # OpenTUI approve screen (or plain `jobs` table without it)
jobiee dashboard        # web UI: profile → approve jobs → tailor → download
```

▶️ **Watch first (20s, no install)** — onboard → ranked jobs → approved tailor, captured from real zero-keys runs:

<video src="https://raw.githubusercontent.com/Parswanadh/Jobiee/main/docs/demo.mp4" controls="controls" width="100%"></video>

([docs/demo.mp4](docs/demo.mp4) if the player doesn't load)

Real output, zero keys, fresh clone (verified in CI + clean-room runs):

```
$ jobiee jobs --top 5
  Score │ Title           │ Company        │ Matched
  ──────┼─────────────────┼────────────────┼──────────────────────
    100 │ AI/ML Intern    │ Sarvam AI      │ ai/ml intern, python
     25 │ Computer Vision │ Uncanny Vision │ python
      0 │ RTL Design …    │ Ati Motors     │ —

$ echo "Python PyTorch LLM" | jobiee tailor --out tailored.md
Match score: 85 (fallback)   # no keys → deterministic tailor, still a real resume
```

---

## Why this instead of the other 50 job tools?

| | Jobiee | JobSpy / JobFunnel | resume-matcher | AutoJob-Finder | claude-job-hunter |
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
jobiee onboard              # interactive; resume PDF auto-extracts skills
jobiee jobs --top 20        # ranked: Score | Title | Company | Matched
jobiee jobs --live --top 30 # + live scrapers (DDG/Internshala/careers), capped
jobiee tui                  # OpenTUI approve screen (needs `pip install -e ".[tui]"` on Python 3.12+; falls back to `jobiee jobs`)
echo "Python PyTorch LLM Bengaluru" | jobiee tailor --out tailored.md
jobiee dashboard --port 8000  # http://127.0.0.1:8000 — Profile / Jobs / Tailor tabs
```

`jobiee tui` keys: up/down move, space approve, enter save, q quit.

Web UI in one file (`app/index.html` + `app/main.py`): upload resume PDF → **Refresh matches** → tick approved → **Tailor resume** → download `.md`.

No keys? You get the full loop in fallback mode (`mode: fallback`). Add keys later for LLM polish:

```bash
cp .env.example .env   # GEMINI_API_KEYS / NVIDIA_API_KEY / GITHUB_TOKEN / SMTP_PASSWORD
```

<details>
<summary>Legacy senior-dev pipeline (still works)</summary>

The original outreach engine lives on under `jobiee pipeline` and the dashboard's Devs tab — GitHub/arXiv/Scholar/career-page discovery, NIM-scored tiers, cold-mail drafts:

```bash
jobiee pipeline -- --stages discover-dev --limit 20 --dry-run
```

</details>

---

## How it works

```
onboard (profile_store.py → ~/.jobiee/profile.json)
  └─► rank (job_matcher.py: dedupe → strip_html → score_job)
        └─► approve (TUI table / dashboard checkboxes)
              └─► tailor (resume_tailor.py via model_router.py, caps enforced)
```

`model_router.py` probes in order — `OPENCODE_API_KEY` (Zen, `opencode-go/*`, `x-opencode-session`) → `claude` CLI session (shell-out, tokens never read) → Codex/opencode-openai sign-in (not `OPENAI_API_KEY`) → Gemini/NIM from env → offline. Every call logs `mode/task/max_tokens/session`, never secrets.

---

## Repo map

```
jobiee.py / job_matcher.py / profile_store.py / resume_tailor.py / model_router.py
    ^ product: onboard → rank → approve → tailor (all offline-capable)
pipeline/  legacy outreach engine (scraper, enrichers, cold-mail, excel, llm, config, db)
core/  pluggable pipeline (Stage ABC, 8 stages incl. legacy scrape/enrich/export)
app/  FastAPI + single-file dashboard (profile/jobs/tailor/devs)
data/samples/  sample workbooks (tracked) — local runs write here, never commit new outputs
docs/  COMPARISON.md  TOKEN_BUDGET.md  LOOP_PLAN.md (+ scraping notes)
scripts/  measure_tokens.py (10-JD token harness)
tools/  key tester etc.        no_rel/  archived legacy experiments
tests/  16 pytest (matcher, tailor, profile, router/strip/dedupe/caps, approve-tailor e2e)
```

Root keeps only the product (5 files) + standard files. The legacy outreach engine lives in `pipeline/`; dead experiments (`agentic_outreach_pipeline`, `pipeline_complete`, `run_*`, `website_enricher`, `rules.md`) in `no_rel/`. Run outputs (`*.xlsx`, `*.db`, `.env`, `.jobiee/`) are gitignored — samples in `data/samples/` stay tracked as-is.

---

## Verify

<details>
<summary>What CI runs (click to expand)</summary>

```bash
python -m ruff check jobiee.py job_matcher.py resume_tailor.py profile_store.py model_router.py tests/ scripts/ core/ shared/ app/ pipeline/
python -m pytest -q            # 16 passed
jobiee jobs --top 5
echo "Python PyTorch" | jobiee tailor --out /tmp/t.md
python -c "import app.main; print(sorted(r.path for r in app.main.app.routes if r.path.startswith('/api')))"
```

</details>

---

## Roadmap

- [ ] Live JD ingest hardened (per-source timeout/cap, discovery off by default)
- [ ] Approve→tailor one-click tracing in dashboard
- [ ] Measured 10-JD token table in `docs/TOKEN_BUDGET.md`
- [ ] Resume PDF export template

---

Built by [Balcha Venkata Parswanadh](https://github.com/Parswanadh) — B.Tech ECE, Amrita Bengaluru '28. Issues with mistailored JDs welcome; that's the training data.

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=Parswanadh/Jobiee&type=date&legend=top-left)](https://www.star-history.com/#Parswanadh/Jobiee&Date)

MIT — see `LICENSE`. Small PRs welcome (`CONTRIBUTING.md`).
