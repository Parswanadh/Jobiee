# COMPARISON — why Jobiee stands out

> Verified 2026-12-04 (max 1 websearch per tool). Every competitor cell below is
> either verified today or marked `not checked` (no re-test here, no claim).
> Dropped columns (Sources / Matching / Tailor / UI / Tokens-per-job) were
> `not checked` for nearly all competitors — see To-verify.

## Snapshot (lean: only verifiable columns)

| Tool | Install | Keys required |
|---|---|---|
| **Jobiee** | `curl install.sh \| bash` / `pip install -e .` / docker | NONE — router OpenCode Zen -> Claude CLI -> Codex -> Gemini/NIM -> offline |
| JobSpy | `pip install -U python-jobspy` (Python >= 3.10) | `not checked` |
| JobFunnel | `pip install git+https://github.com/PaulMcInnis/JobFunnel.git` (archived Dec 10 2025, read-only) | `not checked` |
| resume-matcher (srbhr) | git clone + `cd apps/backend && uv sync` (Node + uv) | provider API key via Settings |
| job-sentinel (harshitwandhare/job-sentinel) | git clone + `bash scripts/install.sh` | local LLM default, no keys; Telegram bot optional |
| AutoJob-Finder (Sanbir/AutoJob-Finder) | `not checked` | `not checked` |
| claude-job-hunter (deeso/claude-job-hunter) | git clone + slash-command setup | `not checked` |

## Jobiee row (fully verified — detail preserved after column drop)

- Sources: DDG + Internshala + career pages + GitHub/arXiv/Scholar + offline samples (Bengaluru-first).
- Matching: cheap rule overlap first, optional LLM polish only (`two_stage_score`, `llm_top_k=10`).
- Tailor: approval-first with offline fallback; nothing auto-submits.
- UI: approve screen + TUI + single-file dashboard.
- Cost: 0 offline / measured ~78k tokens per 100 jobs capped (see docs/TOKEN_BUDGET.md).

## 3 differentiators we own

1. **Zero-keys router** — no keys ever; chain degrades to offline, `$0`.
   `OpenCode Zen -> Claude CLI -> Codex -> Gemini/NIM -> offline` fallback.
2. **Cheap-filter -> LLM-last** — rule overlap first; LLM polish only on survivors.
   0 offline / ~78k per 100 jobs capped (see docs/TOKEN_BUDGET.md).
3. **Approval-first + offline-first** — tailor needs approval; offline still works.
   Offline samples run with zero network; nothing auto-submits.

## To-verify (remains unknown — `not checked`)

- [ ] JobSpy: keys required; Matching, Tailor, UI, Tokens/job, Sources re-check.
- [ ] JobFunnel: sources, keys; Matching, Tailor, UI, Tokens/job.
- [ ] resume-matcher: sources (scraper?); Matching, Tailor, UI, Tokens/job.
- [ ] job-sentinel: source list; Matching, Tailor, UI, Tokens/job.
- [ ] AutoJob-Finder: install, sources, keys; Matching, Tailor, UI, Tokens/job.
- [ ] claude-job-hunter: sources, keys; Matching, Tailor, UI, Tokens/job.
- [ ] Do not cite any `not checked` cell.
