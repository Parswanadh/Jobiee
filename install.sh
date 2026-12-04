#!/usr/bin/env bash
# Jobiee single-command installer: curl -fsSL <repo>/install.sh | bash
set -e
REPO_URL="${REPO_URL:-https://github.com/Parswanadh/bangalore_ai_scraper.git}"
DIR="${DIR:-bangalore_ai_scraper}"
python3 --version >/dev/null || { echo "need python3 >=3.11"; exit 1; }
python3 -c 'import sys; sys.exit(0 if sys.version_info>=(3,11) else 1)' || { echo "need python3 >=3.11"; exit 1; }
if [ ! -d "$DIR/.git" ]; then git clone "$REPO_URL" "$DIR"; else (cd "$DIR" && git pull --ff-only || true); fi
cd "$DIR"
python3 -m venv .venv 2>/dev/null || true
# shellcheck disable=SC1091
source .venv/bin/activate || true
pip install -U pip -q
pip install -r requirements.txt -q
pip install -e . -q
# OpenTUI screen is optional (needs Python 3.12+); never fail the install
pip install -e ".[tui]" -q 2>/dev/null || echo "(skip: OpenTUI screen needs Python 3.12+ — 'jobiee jobs' works regardless)"
playwright install chromium 2>/dev/null || true
[ -f .env ] || cp .env.example .env
echo ""
echo "Done. Next:"
echo "  source .venv/bin/activate"
echo "  jobiee onboard"
echo "  jobiee jobs --top 20     # or: jobiee tui  (OpenTUI approve screen)"
echo "  jobiee dashboard --port 8000"
