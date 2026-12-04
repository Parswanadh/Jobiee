# Contributing

1. `cp .env.example .env` — never commit `.env`
2. `pip install -r requirements.txt && pip install -e .`
3. `ruff check . && pytest -q`
4. Keep PRs small; add a test for new scoring/tailoring logic
5. No secrets in code or logs
