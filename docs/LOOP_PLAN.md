# LOOP PLAN — bangalore_ai_scraper as standout no-extra-keys job product

Goal: fresh clone + `install.sh` → onboard → ranked jobs → approved tailor → dashboard works with ZERO keys; with Claude/Codex login the router uses the sub; docs/COMPARISON.md + docs/TOKEN_BUDGET.md prove standout + cheap; CI green.

## Slice contract (agents: hold to this)

1. **onboard** (`profile_store.py`): interactive + resume PDF → `~/.jobiee/profile.json`. Must work with no keys, no network. Never writes secrets.
2. **jobs** (`job_matcher.py` + `jobiee.py cmd_jobs`): `dedupe_jobs()` → `strip_html()` → cheap `score_job` filter → optional LLM-last `two_stage_score(llm_top_k<=10)`. `--live` is best-effort, capped, off by default.
3. **tailor** (`resume_tailor.py` + `model_router.py`): `compose_prompt(stripped JD)` → router `generate(task="tailor", max_tokens=1200)` → fallback `_fallback_tailor` on any failure. Never invents employers/URLs.
4. **router** (`model_router.py`): order `opencode_zen → claude_cli → codex_sub → gemini/nim (env only) → offline`. Log `mode/task/max_tokens/sid` only. Reuse `get_session_id()` for `x-opencode-session`. Never read OAuth tokens; shell out to `claude`/`codex` or use opencode `/connect` auth.
5. **dashboard + TUI**: `jobiee tui` is the interactive slice (OpenTUI approve screen); Rich tables/spinners with plain fallback; single-file UI tabs Profile/Jobs/Tailor; missing `data/outreach.db` must return zeros/`[]` (fresh clone); profile-save merges upload + manual fields.

## Token rules (measure every change)

- Caps: `score 300`, `tailor 1200`, `discovery OFF` in apply loop.
- `strip_html → dedupe → cheap filter → LLM-last`; batch + frozen prefix; session reuse.
- Report in `docs/TOKEN_BUDGET.md`: `grep max_tokens` output + pytest evidence + tokens/job + $/100 jobs.

## Verify + ship (every loop)

```
python -m ruff check jobiee.py job_matcher.py resume_tailor.py profile_store.py model_router.py tests/ scripts/ core/ shared/ app/ pipeline/
python -m pytest -q
JOBIEE_HOME=/tmp/jf-fresh jobiee jobs --top 5   # zero keys
echo JD | JOBIEE_HOME=/tmp/jf-fresh jobiee tailor --out /tmp/t.md
python -c "import app.main"  # + /api/stats with missing DB → zeros
git push origin main; gh run list --limit 3   # fix red immediately
```

Never commit `.env` / `*.db` / `*.xlsx` outputs. Small commits.

## Loop 2 backlog (subagents)

- Live JD ingest: per-source timeout/cap, strip+dedupe before filter, `cheap_min` + `llm_top_k` bounds.
- Dashboard approve→tailor wiring: checkbox set → `POST /api/tailor` → render + download, preserve manual fields.
- Real token measurement: 10-JD harness, measured IN/OUT in docs/TOKEN_BUDGET.md, pytest cap asserts.
