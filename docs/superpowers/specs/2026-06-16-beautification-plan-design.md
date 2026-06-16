# Beautification Plan

## Priority order
1. Code polish (ruff + type hints)
2. Documentation (README, docstrings)
3. Developer UX (Makefile, pyproject.toml, Dockerfile)
4. Dashboard/UI (Streamlit web interface)

## Phase 1: Code Polish

- pyproject.toml with ruff config
- ruff auto-fix all core files
- Type hints on public API (~50 signatures in shared/, core/, db/, dev_discovery/)
- Move unused `shared/validation/models.py` to `no_rel/`
- Verify: `ruff check .` clean, `python -m core.cli --help` works

## Phase 2: Documentation

- README.md: project overview, setup, CLI usage, architecture diagram, FAQ
- Docstrings on every public function in shared/, core/, db/, dev_discovery/
- CLI --help text improved with examples per stage

## Phase 3: Developer UX

- Makefile: install, lint, format, test, clean, run targets
- Dockerfile: python-slim + playwright chromium, multi-stage
- docker-compose.yml: app + optional cron trigger
- .github/workflows/weekly-pipeline.yml

## Phase 4: Dashboard (UI)

- Streamlit app: pipeline status, DB explorer, dev/incubator lists, dry-run trigger
- Lightweight enough for 4GB ARM phone + laptop deployment
- Served via Docker compose alongside pipeline
