# JobFinder — relevant jobs, tailored resume, approval-first outreach

![ci](https://github.com/Parswanadh/bangalore_ai_scraper/actions/workflows/ci.yml/badge.svg)
![python](https://img.shields.io/badge/python-3.11+-blue)
![license](https://img.shields.io/badge/license-MIT-green)
![platform](https://img.shields.io/badge/Bengaluru-first-orange)

**Tell about yourself once → get relevant jobs around you → approve → auto-tailored resume + outreach.**

Built for students / freshers in Bengaluru (India-remote included) who are tired of tab-hopping across Internshala, Wellfound, LinkedIn, and company career pages. You onboard in 60 seconds, JobFinder ranks jobs by your skills/roles, and tailors your resume per JD. Nothing sends without your approval.

> Works **offline out of the box** (sample jobs + rule-based tailoring). Add API keys for live scraping + LLM polish.

---

## ⚡ Single-command install

```bash
curl -fsSL https://github.com/Parswanadh/bangalore_ai_scraper/raw/main/install.sh | bash
# then:
source .venv/bin/activate
jobfinder onboard
jobfinder jobs --top 20
jobfinder dashboard --port 8000
```

Alternatives:

```bash
# pipx (isolated CLI)
pipx install git+https://github.com/Parswanadh/bangalore_ai_scraper.git
jobfinder onboard

# docker
docker compose up --build
# UI at http://127.0.0.1:8000

# manual
pip install -r requirements.txt && pip install -e .
```

---

## 🖥️ TUI (terminal) — progress you can watch

`jobfinder` uses **Rich** when a TTY is present, plain text otherwise (CI-safe):

```bash
jobfinder onboard              # interactive: name, roles, skills, resume PDF
jobfinder jobs --top 20        # ranked table with scores + matched keywords
jobfinder jobs --live --top 30 # + live scrapers (DDG/Internshala/careers)
jobfinder tailor --jd job.txt --out tailored.md
cat job.txt | jobfinder tailor --out tailored.md
jobfinder dashboard --port 8000
jobfinder pipeline -- --stages discover-dev --limit 20 --dry-run  # legacy
```

What you see: spinners while tailoring, tables for jobs (`Score | Title | Company | Matched`), panels for profile. No keys → fallback mode still scores + tailors (marked `mode: fallback`).

---

## 🌐 Web UI — upload, approve, tailor

`jobfinder dashboard` → `http://127.0.0.1:8000` — 4 tabs, no build step:

| Tab | What you do |
|-----|-------------|
| **1 · Profile** | Fill name/roles/skills **or upload resume PDF** (auto-extracts skills via `pypdf` + keyword scan). Saved to `~/.jobfinder/profile.json`. |
| **2 · Jobs** | One click **Refresh matches** → ranked list with scores. Tick checkboxes to approve → **Copy approved** pastes into Tailor. |
| **3 · Tailor resume** | Paste any JD → **Tailor resume** → markdown + `match_score` + `missing_skills`. **Download .md**. LLM when keys exist, offline rules when not. |
| **Devs / Pipeline** | Legacy senior-dev discovery + SSE live logs (`/api/pipeline/events`). Kept for power users. |

API (for scripts): `GET /api/profile`, `POST /api/profile`, `POST /api/upload-resume`, `GET /api/jobs/matched?top=20`, `POST /api/tailor {jd}`, `GET /api/tailor/download?jd=...`.

---

## 🧠 How it works (no magic)

```
onboard (profile_store.py) ─┐
                             ├─► rank (job_matcher.py: score 0-100, title bonus)
jobs sample/live (scraper.py, dev_discovery/*, career_pages) ─┘
                                      │
                                      ▼ approve (TUI table / UI checkboxes)
                                      │
                     tailor (resume_tailor.py) ── LLM (llm.py Gemini/NIM/DeepSeek)
                                                └─ fallback rules (offline)
```

- **Matching** is deterministic keyword overlap (`job_matcher.score_job`) — testable, no LLM needed.
- **Tailoring** tries `LLMClient.generate()` with `compose_resume_prompt()`; on any failure returns a structured fallback (summary + skills + projects reframed to JD + missing skills). Never invents employers/URLs.
- **Live sources** (optional `--live`): curated 69 Bangalore companies + DDG/Internshala/Tracxn/Wellfound/YourStory (`scraper.py:run_all_scrapers`) + GitHub/arXiv/Scholar/career-pages (`dev_discovery/`). Without keys/network, sample jobs keep the demo working.

---

## 📁 Project structure (cleaned)

```
jobfinder.py          CLI + Rich TUI (onboard/jobs/tailor/dashboard/pipeline)
profile_store.py      ~/.jobfinder/profile.json, PDF parse, skill scan
job_matcher.py        score_job / rank_jobs (pure, tested)
resume_tailor.py      tailor_resume (LLM + offline fallback)
app/main.py + index.html  FastAPI + single-file UI (profile/jobs/tailor/devs)
core/                 legacy pluggable pipeline (Stage ABC, 8 stages)
dev_discovery/        GitHub/orgs/arXiv/Scholar/career-pages + scorer/dedup
scraper.py            company scrapers (parallel ThreadPool)
ai_enricher.py / nim_enricher.py  LLM discovery (optional, needs keys)
db.py / data/         SQLite (devs/incubators, gitignored)
tests/                pytest: matcher, tailor, profile round-trip
install.sh            one-command installer
no_rel/               archived legacy experiments (not imported)
```

---

## 🔑 Config (optional)

```bash
cp .env.example .env  # then fill
# GEMINI_API_KEYS=key1,key2
# NVIDIA_API_KEY=nvapi-...
# GITHUB_TOKEN=ghp_...        # raises GitHub search 10/hr → 30/min
# SMTP_PASSWORD=...           # only for real cold-mail sends
# DEEPSEEK_API_KEY=...        # optional tailor upgrade
```

No keys? Everything still runs — jobs rank + resume tailors in `fallback` mode. Add keys to unlock live discovery + LLM polish.

> **Security:** `.env`, `user_profile.json`, `data/*.db`, `.jobfinder/` are gitignored. History once contained keys in `config.py` — rotate any reused key and see `CONTRIBUTING.md`.

---

## ✅ Verify

```bash
ruff check jobfinder.py job_matcher.py resume_tailor.py profile_store.py tests/ core/ shared/ app/
pytest -q
jobfinder jobs --top 5
```

---

## 🗺️ Roadmap

- [ ] Real JD ingestion from career pages (Playwright) into `jobs --live`
- [ ] One-click apply tracking (per-job status in UI + Excel export)
- [ ] Resume PDF export with clean template
- [ ] Gmail/Resend send with double-confirm + unsubscribe footer
- [ ] More regions beyond Bengaluru

Star ⭐ + open an issue with a JD that mistailored — best way to improve matching.

---

## 🤝 Contributing

See `CONTRIBUTING.md`. Small PRs + tests for scoring/tailoring. `MIT` — see `LICENSE`.
