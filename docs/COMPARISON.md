# COMPARISON — why bangalore_ai_scraper stands out

> Web-verified 2026-12-04. `(unverified)` = not re-tested here; only cells below without the tag are verified.

## Snapshot

| Tool | Install | Sources | Matching | Tailor | Keys required | UI | Tokens/job |
|---|---|---|---|---|---|---|---|
| **bangalore_ai_scraper (Jobiee)** | `curl install.sh \| bash` / `pip install -e .` / docker | DDG + Internshala + career pages + GitHub/arXiv/Scholar + offline samples (Bengaluru-first) | cheap rule overlap + optional LLM polish | approval-first tailor with offline fallback | NONE (router OpenCode Zen -> Claude CLI -> Codex -> Gemini/NIM -> offline) | OpenTUI approve screen + Rich TUI + single-file dashboard | 0 offline / measured ~78 tokens per job capped (see docs/TOKEN_BUDGET.md) |
| JobSpy | `pip install -U python-jobspy`, Python >=3.10 | LinkedIn / Indeed / Glassdoor / ZipRecruiter verified | `(unverified)` | `(unverified)` | `(unverified)` | `(unverified)` | `(unverified)` |
| JobFunnel | install via git URL; archived Dec 10 2025 read-only | `(unverified)` | `(unverified)` | `(unverified)` | `(unverified)` | `(unverified)` | `(unverified)` |
| resume-matcher (srbhr) | git clone, backend uv/pip + npm frontend; needs Python 3.13+ / Node 22+ / uv | no scraper | `(unverified)` | `(unverified)` | BYOK or Ollama (e.g. gemma3:4b) | `(unverified)` | `(unverified)` |
| job-sentinel (canonical: harshitwandhare/job-sentinel, MIT, ~307 commits) | git clone + uv sync + playwright + scripts/install.sh | RemoteOK / TheMuse / Arbeitnow / Himalayas no-key + Greenhouse / Lever / Ashby + JobSpy | `(unverified)` | `(unverified)` | Telegram bot optional; Ollama default llama3.2:3b | `(unverified)` | `(unverified)` |
| AutoJob-Finder (Sanbir/AutoJob-Finder = WorkfinderX) | docker-compose or manual backend+frontend | sources via jobspy | `(unverified)` | `(unverified)` | needs GOOGLE_API_KEY (Gemini 2.0-flash) + SECRET_KEY + SMTP | `(unverified)` | `(unverified)` |
| claude-job-hunter (canonical: deeso/claude-job-hunter) | clone + symlink setup.md install | Ashby / Greenhouse ATS | `(unverified)` | `(unverified)` | Claude sub / API credits | `(unverified)` | `(unverified)` |

## 3 differentiators we own

1. **Zero-keys router** — NONE required. Router order: OpenCode Zen -> Claude CLI -> Codex -> Gemini/NIM -> offline deterministic fallback.
2. **Cheap-filter -> LLM-last** — cheap rule overlap first, optional LLM polish only; capped usage: 0 offline / measured ~78 tokens per job capped (see docs/TOKEN_BUDGET.md).
3. **Approval-first + offline-first** — approval-first tailor with offline fallback; offline samples run with zero network; nothing auto-submits.

## To-verify checklist (updated 2026-12-04)

- [x] JobSpy install + sources verified: `pip install -U python-jobspy`, Python >=3.10, LinkedIn/Indeed/Glassdoor/ZipRecruiter.
- [x] JobFunnel status verified: archived Dec 10 2025 read-only, install via git URL. Sources/matching/tailor/keys/UI/tokens still `(unverified)`.
- [x] resume-matcher variant pinned: srbhr; install (git clone, backend uv/pip + npm frontend, Python 3.13+/Node 22+/uv), no-scraper, BYOK-or-Ollama (gemma3:4b) verified. Matching/tailor/UI/tokens still `(unverified)`.
- [x] job-sentinel canonical pinned: harshitwandhare/job-sentinel (MIT, ~307 commits); install (git clone + uv sync + playwright + scripts/install.sh), sources (RemoteOK/TheMuse/Arbeitnow/Himalayas no-key + Greenhouse/Lever/Ashby + JobSpy), Telegram optional, Ollama default llama3.2:3b verified. Matching/tailor/UI/tokens still `(unverified)`.
- [x] AutoJob-Finder canonical pinned: Sanbir/AutoJob-Finder (=WorkfinderX); install (docker-compose or manual backend+frontend), sources via jobspy, keys (GOOGLE_API_KEY for Gemini 2.0-flash + SECRET_KEY + SMTP) verified. Matching/tailor/UI/tokens still `(unverified)`.
- [x] claude-job-hunter canonical pinned: deeso/claude-job-hunter; install (clone + symlink setup.md), sources (Ashby/Greenhouse ATS), keys (Claude sub/API credits) verified. Matching/tailor/UI/tokens still `(unverified)`.
- [x] Our tokens pinned: 0 offline / measured ~78 tokens per job capped (see docs/TOKEN_BUDGET.md).
- [ ] Re-verify any `(unverified)` cell before publishing / before using it in a claim.
