# COMPARISON — why Jobiee stands out

> Verified 2026-12-04: Jobiee row + Install/Sources/Keys cells below. All other cells are `unverified — omitted` (not re-tested here, no claim).

## Snapshot

| Tool | Install | Sources | Matching | Tailor | Keys required | UI | Tokens/job |
|---|---|---|---|---|---|---|---|
| **Jobiee** | `curl install.sh \| bash` / `pip install -e .` / docker | DDG + Internshala + career pages + GitHub/arXiv/Scholar + offline samples (Bengaluru-first) | cheap rule overlap + optional LLM polish | approval-first tailor with offline fallback | NONE (router OpenCode Zen -> Claude CLI -> Codex -> Gemini/NIM -> offline) | OpenTUI approve screen + Rich TUI + single-file dashboard | 0 offline / measured ~78 tokens per job capped (see docs/TOKEN_BUDGET.md) |
| JobSpy | `pip install -U python-jobspy`, Python >=3.10 | LinkedIn / Indeed / Glassdoor / ZipRecruiter verified | `unverified — omitted` | `unverified — omitted` | `unverified — omitted` | `unverified — omitted` | `unverified — omitted` |
| JobFunnel | install via git URL; archived Dec 10 2025 read-only | `unverified — omitted` | `unverified — omitted` | `unverified — omitted` | `unverified — omitted` | `unverified — omitted` | `unverified — omitted` |
| resume-matcher (srbhr) | git clone, backend uv/pip + npm frontend; needs Python 3.13+ / Node 22+ / uv | no scraper | `unverified — omitted` | `unverified — omitted` | BYOK or Ollama (e.g. gemma3:4b) | `unverified — omitted` | `unverified — omitted` |
| job-sentinel (canonical: harshitwandhare/job-sentinel, MIT, ~307 commits) | git clone + uv sync + playwright + scripts/install.sh | RemoteOK / TheMuse / Arbeitnow / Himalayas no-key + Greenhouse / Lever / Ashby + JobSpy | `unverified — omitted` | `unverified — omitted` | Telegram bot optional; Ollama default llama3.2:3b | `unverified — omitted` | `unverified — omitted` |
| AutoJob-Finder (Sanbir/AutoJob-Finder = WorkfinderX) | docker-compose or manual backend+frontend | sources via jobspy | `unverified — omitted` | `unverified — omitted` | needs GOOGLE_API_KEY (Gemini 2.0-flash) + SECRET_KEY + SMTP | `unverified — omitted` | `unverified — omitted` |
| claude-job-hunter (canonical: deeso/claude-job-hunter) | clone + symlink setup.md install | Ashby / Greenhouse ATS | `unverified — omitted` | `unverified — omitted` | Claude sub / API credits | `unverified — omitted` | `unverified — omitted` |

## 3 differentiators we own

1. **Zero-keys router** — NONE required. Router order: OpenCode Zen -> Claude CLI -> Codex -> Gemini/NIM -> offline deterministic fallback.
2. **Cheap-filter -> LLM-last** — cheap rule overlap first, optional LLM polish only; capped usage: 0 offline / measured ~78 tokens per job capped (see docs/TOKEN_BUDGET.md).
3. **Approval-first + offline-first** — approval-first tailor with offline fallback; offline samples run with zero network; nothing auto-submits.

## Verified checklist (2026-12-04)

- [x] JobSpy: install (`pip install -U python-jobspy`, Python >=3.10) + sources (LinkedIn/Indeed/Glassdoor/ZipRecruiter).
- [x] JobFunnel: archived Dec 10 2025 read-only, install via git URL.
- [x] resume-matcher (srbhr): install requirements, no-scraper, BYOK-or-Ollama.
- [x] job-sentinel (harshitwandhare/job-sentinel): install, sources, Telegram optional, Ollama default.
- [x] AutoJob-Finder (Sanbir/AutoJob-Finder): install, sources via jobspy, keys.
- [x] claude-job-hunter (deeso/claude-job-hunter): install, sources, keys.
- [x] Jobiee: 0 offline / measured ~78 tokens per job capped (see docs/TOKEN_BUDGET.md).
- [ ] Do not cite any `unverified — omitted` cell.
