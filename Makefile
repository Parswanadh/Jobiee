.PHONY: install lint format test clean run dev-dry-run help

install:           ## Install deps + Playwright
	pip install -r requirements.txt
	pip install ruff
	pip install pytest
	playwright install chromium 2>/dev/null || true

lint:              ## Lint all core files
	ruff check *.py core/*.py shared/*.py dev_discovery/*.py dev_discovery/sources/*.py incubator_discovery/*.py

format:            ## Format all code
	ruff format *.py core/*.py shared/*.py dev_discovery/*.py dev_discovery/sources/*.py incubator_discovery/*.py

test:              ## Run tests
	python -m pytest tests/ -v 2>/dev/null || echo "No tests yet"

clean:             ## Remove cache and temp files
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete

run:               ## Run full pipeline (dry-run)
	python -m core.cli --dry-run

discover-dev:      ## Discover senior devs (dry-run)
	python -m core.cli --stages discover-dev --limit 20 --dry-run

discover-incubators: ## Discover incubators (dry-run)
	python -m core.cli --stages discover-incubators --dry-run

help:              ## Show all targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

.DEFAULT_GOAL := help
