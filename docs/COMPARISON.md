# COMPARISON — why bangalore_ai_scraper stands out (draft, Loop 1)

> `(unverified)` = inferred from public docs, not re-tested here. Zero-keys + offline claims below are verified in CI (`pytest -q`, `jobiee jobs --top 5`).

## Snapshot

| Tool | Install | Sources | Matching | Tailor | Keys required | UI | Tokens/job |
|---|---|---|---|---|---|---|---|
| **bangalore_ai_scraper (Jobiee)** | `curl install.sh \| bash`, `pip install -e .`, `docker compose up` | DDG + Internshala + career pages + GitHub/arXiv/Scholar + offline samples (Bengaluru-first) | Cheap rule overlap → optional LLM polish; `dedupe_jobs` + `strip_html` before LLM | Approval-first: `tailor` after approve, offline fallback, no invented employers | **None** (router: OpenCode Zen → Claude CLI → Codex → Gemini/NIM → offline) | OpenTUI approve screen + Rich TUI + single-file dashboard (`/api/profile`, `/jobs/matched`, `/tailor`) | **0 offline**; ~4.2k capped when LLM on (see TOKEN_BUDGET.md) |
| JobSpy | `pip install -U python-jobspy` | LinkedIn/Indeed/Glassdoor/Zip/Google/SEEK/Naukri/Bayt concurrent | None (DataFrame filter yourself) | None | None (proxy optional) | Library + CLI | 0 (no LLM) `(unverified)` |
| JobFunnel | `pip install git+...JobFunnel` (archived) | Indeed/Monster/Glassdoor/CareerJet (dated) | Dedup + block-list + `masterlist.csv` | None | None | CLI + CSV | 0 |
| resume-matcher | Docker / pip + web app | No scraper (paste JD) | ATS score + keyword highlight (code) | Yes: per-JD tailor + cover + templates + PDF | BYOK OpenAI/Anthropic/Gemini/DeepSeek/Groq or Ollama | Web builder + Kanban | High multi-step ~2–5k `(unverified)` |
| job-sentinel | `uv run` / `pip install job-sentinel` | RemoteOK/Muse/Arbeitnow/Himalayas (no key); Adzuna/USAJobs opt-key; Greenhouse/Lever/Ashby | Embedding + ATS + optional LLM rationale | Yes: local-LLM LaTeX→PDF + ATS check | Optional (Ollama/OpenRouter/Groq/Gemini) | FastAPI+Next.js + CLI + Telegram | Low-med local embed `(unverified)` |
| AutoJob-Finder | Clone + pip + FastAPI+React | LinkedIn/Indeed/Glassdoor/Google; some forks 23k ATS | Gemini/LLM 0–100 + missing-skills, threshold ~75% | Yes: bullets + cover, email/Slack | Gemini/OpenAI + SMTP/Slack (+SerpAPI) | React + digest | ~1–2k `(unverified)` |
| claude-job-hunter | Claude plugin install | 8–17 boards (variant-dependent) | 8-dim AI score / profile-fit | Yes: ATS resume + cover + outreach | Claude sub or BYOK | Claude Code CLI + export | High `(unverified)` |

## 3 differentiators we own

1. **Zero-keys router** — `model_router.py: resolve_mode()` probes OpenCode Zen (`OPENCODE_API_KEY`, `opencode-go/*`, `x-opencode-session`) → `claude` CLI session (`claude auth login`, never reads tokens, shells out) → Codex/opencode-openai sign-in (not `OPENAI_API_KEY`) → Gemini/NIM only if env → offline deterministic. Logs `mode` per call, caps `score 300 / tailor 1200`, reuses session ID. Competitors crash without BYOK/sub.
2. **Cheap-filter → LLM-last** — `strip_html()` (−70% target), `dedupe_jobs()` by URL + normalized title+company, 2-stage scoring (tiny cheap all, strong only borderline), discovery off by default. See `TOKEN_BUDGET.md`.
3. **Approval-first + offline-first** — sample jobs + rule match/tailor run with zero network; nothing sends without approve; verifier blocks invented skills/employers. Auto-apply tools default to auto-submit.

## To verify before publishing

- [ ] Pin job-sentinel fork + claude-job-hunter variant (names collide).
- [ ] Measure real tokens/job on 10 live JDs (router logs mode + caps).
