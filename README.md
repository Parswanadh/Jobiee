<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&height=110&section=header&text=Jobiee&fontSize=34&fontColor=ffffff" alt="Jobiee" />

# Jobiee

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

> ⭐ Star this if zero-keys job hunting sounds right — and open an issue with a JD that mistailored.

---

## ⚡ 60-second demo

```bash
curl -fsSL https://github.com/Parswanadh/Jobiee/raw/main/install.sh | bash
cd Jobiee && source .venv/bin/activate
jobiee onboard          # roles, skills, optional resume PDF → ~/.jobiee/profile.json
jobiee jobs --top 20    # ranked table with scores + matched keywords
jobiee tui               # OpenTUI approve screen (or plain `jobs` table without it)
jobiee dashboard        # web UI: profile → approve jobs → tailor → download
```

▶️ **Watch first (10s, no install)** — onboard → ranked jobs → approved tailor, captured from real zero-keys runs:

![Jobiee demo — onboard, ranked jobs, tailored resume, all offline](docs/demo.gif)

([full-quality mp4](docs/demo.mp4) if the GIF is too small)

## Why this instead of the other 50 job tools?

**Zero keys** (they need BYOK/subs) · **$0 offline** (they run ~$1–5 per 100 jobs) · **approval-first tailor** (they auto-apply).
Full table + token math: [`docs/COMPARISON.md`](docs/COMPARISON.md) · [`docs/TOKEN_BUDGET.md`](docs/TOKEN_BUDGET.md)

**Three things we own:**

1. **Zero-keys router** — auto-detects OpenCode Zen → Claude CLI → Codex → Gemini/NIM → offline fallback. Logs `mode` per call, never secrets, reuses one session ID.
2. **Cheap-filter → LLM-last** — HTML stripped (−70%), jobs deduped by URL + normalized title+company, deterministic score first, LLM only on survivors (caps: score 300, tailor 1200).
3. **Approval-first + offline-first** — sample jobs + rule match/tailor run with no network. Auto-apply tools submit for you; this one asks.

---

## Use it

```bash
jobiee onboard              # interactive; resume PDF auto-extracts skills
jobiee jobs --top 20        # ranked: Score | Title | Company | Matched
jobiee jobs --live --top 30 # + live scrapers (DDG/Internshala/careers), capped
jobiee tui                  # OpenTUI approve screen (falls back to `jobiee jobs`)
echo "Python PyTorch LLM Bengaluru" | jobiee tailor --out /tmp/tailored.md
jobiee dashboard --port 8000  # http://127.0.0.1:8000 — Profile / Jobs / Tailor tabs
```

`jobiee tui` keys: up/down move, space approve, enter save, q quit.
The OpenTUI screen needs `pip install -e ".[tui]"` (Python 3.12+); without it `jobiee tui` falls back to plain `jobiee jobs`.
(Commands assume the one-command install above; on a bare checkout use `python jobiee.py …` instead.)
Web UI in one file (`app/index.html` + `app/main.py`): upload resume → **Refresh matches** → approve → **Tailor** → download `.md`.
No keys and no AI CLIs → full loop in offline fallback (`mode: fallback`); a Claude/Codex login or keys via `cp .env.example .env` upgrades it to LLM polish.

---

## How it works

```
onboard (profile_store.py → ~/.jobiee/profile.json)
  └─► rank (job_matcher.py: dedupe → strip_html → score_job)
        └─► approve (TUI table / dashboard checkboxes)
              └─► tailor (resume_tailor.py via model_router.py, caps enforced)
```

`model_router.py` probes OpenCode Zen → Claude CLI → Codex → Gemini/NIM → offline, logging `mode/task/tokens` — never secrets.

<details>
<summary><strong>Repo map</strong></summary>

```
jobiee.py / job_matcher.py / profile_store.py / resume_tailor.py / model_router.py
pipeline/  legacy outreach engine (scraper, enrichers, cold-mail, excel, llm, config, db)
core/  pluggable pipeline (Stage ABC, 8 stages)   app/  FastAPI + single-file dashboard
data/samples/  tracked samples — local runs write here, never commit new outputs
docs/  COMPARISON.md  TOKEN_BUDGET.md  LOOP_PLAN.md   scripts/  measure_tokens.py
tools/  key tester   no_rel/  archived experiments   tests/  16 pytest (matcher/tailor/router/e2e)
```

Root keeps only the product (5 files); run outputs (`*.xlsx`, `*.db`, `.env`, `.jobiee/`) are gitignored.

</details>

## Verify

<details>
<summary>What CI runs (click to expand)</summary>

```bash
python -m ruff check jobiee.py job_matcher.py resume_tailor.py profile_store.py model_router.py jobiee_tui.py tests/ scripts/ core/ shared/ app/
python -m pytest -q            # 26 passed
jobiee jobs --top 5
echo "Python PyTorch" | jobiee tailor --out /tmp/t.md
python -c "import app.main; print(sorted(r.path for r in app.main.app.routes if r.path.startswith('/api')))"
```

</details>

---

## Roadmap

Live JD ingest hardening · approve→tailor one-click tracing · measured 10-JD token table · resume PDF export.

---

Built by [Balcha Venkata Parswanadh](https://github.com/Parswanadh) — B.Tech ECE, Amrita Bengaluru '28. Issues with mistailored JDs welcome; that's the training data.

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=Parswanadh/Jobiee&type=date&legend=top-left)](https://www.star-history.com/#Parswanadh/Jobiee&Date)

MIT — see `LICENSE`. Small PRs welcome (`CONTRIBUTING.md`).
