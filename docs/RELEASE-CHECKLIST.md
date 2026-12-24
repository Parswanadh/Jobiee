# Jobiee — First-Release Checklist (DRAFT, owner executes)

Status: **draft pack only.** No tag, release, issue, or push was created by the
agent that drafted this. Every `[Owner]` box is executed/checked by the repo
owner. Baseline verified against a clean clone of `main` at
`83f5677` (2026-12-05) on 2026-12-14:

- Public, MIT (`LICENSE`, `pyproject.toml:11`), default branch `main`
- 8 stars, 0 forks, 0 open issues, 0 PRs (`gh api repos/Parswanadh/Jobiee`)
- **No tags, no releases** (`git tag -l` empty; releases API empty)
- `pyproject.toml:7` — `version = "0.3.0"`; occurs exactly once repo-wide
  (`grep -rn "0\\.3\\.0" . --exclude-dir=.git`)
- CI green: last `ci.yml` runs on `main` succeeded in 34–48s
  (e.g. run `47477401581`, 48s, 2026-12-05)
- `install.sh` smoke path verified by reading lines 9–44 (see REPORT)

## Sequencing (non-negotiable order)

```
Phase A  Hygiene gates G1–G6 (sister tasks)     ─┐
Phase B  Truth + pack: G7 README counts,         ├─► Phase C  Stranger-install
         G8 install-smoke workflow, version bump ─┘            test (invite below)
                                                                  │
Phase D  Tag v0.3.1 + GitHub Release  ◄─────────────────────────┘
         (only after A + B boxes are checked; C result is pasted
          into the release notes as-is, pass or fail)
```

Hygiene first, release second: a tag freezes the tracked tree (including
`data/samples/*.xlsx` and `pipeline/`) into the release source archive, so
G5/G6 decisions cannot be deferred past tagging.

## Phase A — Pre-release hygiene gates

Check each box only when its "done-when" is observable in the repo. Leave the
checked box plus the commit/PR that satisfies it.

### G1 — Synthetic example profile
Sister task: `hygiene-1-3`. Tracked today: `user_profile.example.json`.
- [ ] [Owner] Example profile contains synthetic values only (no real name,
      email, phone, college, resume text, or links).
  Done-when: owner eyeballs every field; example still loads via
  `profile_store.Profile.from_dict` shape (legacy shape tolerated, L63–108).

### G2 — Dry-run by default
Sister task: `hygiene-1-3`.
- [ ] [Owner] Default example/config path runs dry (`dry_run: true` where the
      legacy pipeline reads it) so a first run writes/sends nothing.
  Done-when: pipeline default verified by owner on a scratch home; product
  commands (`onboard`/`jobs`/`tailor`/`outreach`) send nothing by design.

### G3 — `.dockerignore`
Sister task: `hygiene-1-3`. Absent today (verified: no `.dockerignore` at
HEAD; `Dockerfile` + `docker-compose.yml` are tracked).
- [ ] [Owner] Add `.dockerignore` excluding at least `.env`, `.venv/`, `.git/`,
      `__pycache__/`, local DB/spreadsheet outputs.
  Done-when: file tracked; owner confirms the build context excludes `.env`.
  (Agent did not run a Docker build.)

### G4 — Dependencies + env completeness
Sister task: `deps-env`. Facts at HEAD: `requirements.txt` (16 lines) and the
`pyproject.toml` dependency list (L14–31) overlap but are maintained
separately; `fastapi>=0.100` is unbounded in requirements while `ci.yml:13`
pins `fastapi==0.140.13 httpx==0.28.1 starlette==1.9.0`; `.env` itself is
untracked (only `.env.example` is tracked) and `install.sh:35-38` copies it
with mode 600. Packaging note: `pyproject.toml:59-60` declares py-modules
`jobiee, profile_store, job_matcher, resume_tailor, model_router` — root
modules `outreach.py` / `jobiee_tui.py` are **not** declared, so they are
importable from a repo checkout but not guaranteed from a neutral cwd
(`jobiee.py` imports both lazily, L274 and L390).
- [ ] [Owner] Decide: pin requirements to the `ci.yml` set, or accept
      install-smoke drift risk (see workflow draft header).
- [ ] [Owner] Decide: declare `outreach`/`jobiee_tui` in py-modules (and
      re-test from a neutral cwd), or document "run from repo root" as the
      supported mode in README.
- [ ] [Owner] Confirm `.env.example` lists every env var the code reads, with
      placeholders only (no real secrets).
  Done-when: both decisions recorded in the fixing commit/docs; G8 smoke
  green on the result.

### G5 — Samples decision
Sister task: `samples-redaction`. Tracked today under `data/samples/`:
`bangalore_ai_companies.xlsx`, `bangalore_ai_companies_enriched.xlsx`,
`global_1000_ai_companies.xlsx`, `remote_ai_jobs.xlsx`.
- [ ] [Owner] Pick one, before tagging:
      (a) keep tracked samples as-is, (b) replace with synthetic-generator
      output, or (c) untrack them (gitignore + generator in repo).
  Done-when: pick recorded; if (b)/(c), regenerated/untracked state is in the
  tree and `git ls-files data/samples/` matches the pick. (Sister audit is
  structure-only; no spreadsheet values are reproduced in these drafts.)

### G6 — Legacy sender decision
Sister task: `sender-quarantine`. Tracked today:
`pipeline/cold_mail_automation.py` (SMTP/Resend/SendGrid dispatcher, L362+)
inside the legacy `pipeline/` engine. The product path does not send:
`jobiee.py:354` outreach "Generate outreach email (never sends)".
- [ ] [Owner] Pick one, before tagging:
      (a) keep quarantined as legacy — documented README callout that the
      pipeline sender is not part of the default/stranger flow, or
      (b) remove/disable it before the first release.
  Done-when: pick recorded and README/docs wording matches it exactly;
  `jobiee --help` output unchanged either way.

## Phase B — Truth + pack (this draft set)

### G7 — README test-count fix (exact lines, verified count = 35)
Stale today: README L97 says `16 pytest`, L111 says `# 26 passed`.
Verified in clone 2026-12-14: **35 `def test_` in 11 files**
(`tests/test_*.py`), no `parametrize`, no `async def test_`, so definition
count equals collected count barring collection errors.

Replace README line 97 exactly (no leading space; it sits inside the
repo-map code block):
```
tools/  key tester   no_rel/  archived experiments   tests/  35 pytest in 11 files (matcher/tailor/router/onboard/outreach/tui/scholar/pipeline)
```

Replace README line 111 exactly:
```
python -m pytest -q            # 35 passed
```

Recompute method (run from repo root, re-run at release time):
```bash
grep -c 'def test_' tests/test_*.py                      # per-file; sums to 35
grep -rn 'def test_' tests/ --include='*.py' | wc -l      # 35
ls tests/test_*.py | wc -l                                # 11
python -m pytest --collect-only -q | tail -1             # expect: 35 tests collected
```
- [ ] [Owner] Apply both line replacements in the hygiene commit series.
- [ ] [Owner] Re-run the recompute block on the release commit; update the
      numbers if tests were added/removed by Phase A fixes.

### G8 — Install-smoke workflow
Draft: `files/install-smoke.yml` in this pack (owner copies to
`.github/workflows/install-smoke.yml`).
- [ ] [Owner] Copy workflow into the repo in the hygiene commit series.
- [ ] [Owner] Confirm green on Python 3.11 **and** 3.12 on the release
      commit, and `ci.yml` green on the same commit.
  Done-when: both workflow runs show success for the tagged commit.

## Version decision: 0.3.0 → 0.3.1 (recommended)

**Recommendation: bump to `0.3.1`, tag `v0.3.1`.**

- `0.3.0` was never tagged or released, so no user can be confused by a
  redefined `v0.3.0` — but Phase A/B commits land *after* the `0.3.0`-stamped
  tree at `83f5677`, so the first public tree is not literally `0.3.0`.
- A patch bump marks exactly that: first release of the 0.3 line including
  pre-release hygiene fixes. Not `0.4.0`: no breaking change is advertised.
- The bump is one line: `pyproject.toml:7` is the only `0.3.0` in the tree.

Rejected alternative: tag `v0.3.0` at current HEAD with zero further
commits. Cleaner on paper, but it forces skipping G1–G8 — i.e. releasing
before hygiene. Sequencing rule above forbids that.

- [ ] [Owner] Decision A (recommended): set `version = "0.3.1"`.
- [ ] [Owner] Decision B (only if tagging HEAD unchanged): keep `0.3.0`,
      tag `v0.3.0`, and delete G1–G8 from the release path explicitly.

## Phase D — Tag + release (owner-only commands, draft)

```bash
git checkout main && git pull
# apply Decision A bump (pyproject.toml:7) + G7/G8 edits, committed in Phase B
python -m pytest -q            # expect: 35 passed (recompute per G7)
git tag -a v0.3.1 -m "Jobiee v0.3.1 — first tagged release"
git push origin main v0.3.1
gh release create v0.3.1 --title "Jobiee v0.3.1 — first tagged release" \
  --notes-file RELEASE_NOTES_DRAFT.md
```

### Release-notes draft text (derived from `git log -20` at `83f5677`)

> Derived only from commit subjects at `83f5677` (2026-12-05) plus HEAD
> file facts. No features invented. At tag time append the Phase A/B
> commits: `git log --oneline 83f5677..HEAD`.

```markdown
## Jobiee v0.3.1 — first tagged release

Tell it who you are once; get ranked Bangalore jobs; approve; get a
tailored resume. Zero API keys required for the offline flow.

Install (Python 3.11+):
    curl -fsSL https://github.com/Parswanadh/Jobiee/raw/main/install.sh | bash
    cd Jobiee && source .venv/bin/activate
    jobiee onboard
    jobiee jobs --top 20

### Included in this release
- Product CLI: `onboard`, `jobs` (offline samples by default; `--live`
  adds scrapers), `tailor`, `outreach` (renders, never sends),
  `dashboard`, `tui` (Python 3.12+ extra; falls back to `jobs`), and the
  legacy `pipeline` passthrough.
- Zero-effort outreach drafts auto-filled from profile (`1b999d0`).
- Offline-safe devs view, honest installer paths (`30e4f37`).

### Fixes landing in the 0.3 line
- Scholar 429 backoff bounded (deadline + circuit breaker) (`21677d9`).
- Short skill tokens (c/go/sql) need word boundaries (`ba8148f`).
- Dump fills default location; typed values win (`e8de86c`).
- Legacy pipeline `--` separator stripped before delegating (`911bf4b`).
- Discover-hardware stage imports the real entrypoint (`3b9bc03`).
- `start_dashboard.sh` hardened (port validation, health check) (`e9337d5`).

### Tests
- 35 pytest tests in 11 files.
- New coverage in this line: interactive onboard flow, hermetic offline
  tailor, headless TUI render (`e5fd9d6`, `06d6839`, `5318a60`, `159e4d2`).

### Project site
- Landing page and launch fixes (`3a7d2c8`–`83f5677`), social preview
  asset (`43b919d`). Site only; no CLI behaviour change claimed here.

### Known limitations
- Python 3.11+ required; the OpenTUI screen needs the `.[tui]` extra on
  Python 3.12+ — plain `jobiee jobs` works regardless.
- Playwright chromium install in `install.sh` is best-effort.
- Live job scrapers run only with `jobiee jobs --live`; the default
  `jobs` command is offline.
- `install.sh` clones the default branch; for this exact tree use the
  release source archive attached to this release.

### Still to append before publishing
- Phase A/B hygiene commits (`git log --oneline 83f5677..HEAD`).
- Stranger-install result from Phase C, pasted verbatim (pass or fail).
```

- [ ] [Owner] Convert the block above to the release body; delete this
      instruction line and the "including…" framing if tagging differs.
- [ ] [Owner] Confirm `gh release view v0.3.1` shows the tag, notes, and
      auto-generated source archives.

## Phase C — Stranger-invite issue text (draft for owner to post)

Owner: invite **one** person who has never seen this repo (ideally a
different OS/Python than yours). A failure is a valid, useful verdict —
say so in the invite. Suggested issue title:

`Stranger-install test: <your OS> + Python <x.y> — worked / failed at step <n>`

Suggested issue body:

```markdown
Hi — 10-minute install test, no API keys needed. Please run the steps
exactly as written on the repo home page and report back, even (especially)
if it fails. A failed install with the outputs below is a perfect report.

**Your environment**
- OS + version:
- Python:        <!-- paste command 1 output -->
- Where it broke (if anywhere): clone / venv / pip install / .env / --help / jobs

**Command outputs (paste each block verbatim)**
1. `python3 --version && git --version`
2. The exact install command you ran (`curl … | bash` or
   `git clone … && bash install.sh`) + its exit code + last ~30 lines
3. After `source .venv/bin/activate`: `jobiee --help`
4. `jobiee jobs --top 5`   (offline samples; success = 5 ranked rows, exit 0)

**Checklist**
- [ ] Installer finished with exit 0
- [ ] `jobiee --help` printed usage
- [ ] `jobiee jobs --top 5` printed 5 rows
- [ ] Something undocumented was needed (say what):

Please do **not** paste `.env`, API keys, or your real profile/resume.
Redact paths/home usernames if you prefer — versions and errors matter most.
```

- [ ] [Owner] Send the invite; paste the reply (or its gist) into the
      release notes prep — failure counts as the verdict, not as a blocker
      to hide.
