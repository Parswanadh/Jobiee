#!/usr/bin/env bash
# Jobiee single-command installer: curl -fsSL <repo>/install.sh | bash
set -euo pipefail
trap 'echo "install.sh failed at line $LINENO" >&2' ERR
REPO_URL="${REPO_URL:-https://github.com/Parswanadh/bangalore_ai_scraper.git}"
DIR="${DIR:-bangalore_ai_scraper}"
VENV=".venv"

echo "python: $(python3 --version 2>&1)"
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' || { echo "need python3 >= 3.11" >&2; exit 1; }
command -v git >/dev/null || { echo "need git" >&2; exit 1; }
python3 -c "import venv, ensurepip" || { echo "need python3 venv + ensurepip" >&2; exit 1; }

if [ ! -d "$DIR/.git" ]; then
  git clone "$REPO_URL" "$DIR"
else
  echo "(reuse $DIR, skipping clone)"
fi
cd "$DIR" || exit 1

if [ ! -x "$VENV/bin/python" ]; then
  rm -rf -- "$VENV"
  python3 -m venv "$VENV"
else
  echo "(reuse $VENV)"
fi
[ -x "$VENV/bin/python" ] || { echo "venv broken at $VENV" >&2; exit 1; }

"$VENV/bin/python" -m pip install -U pip -q
"$VENV/bin/python" -m pip install -r requirements.txt -q
"$VENV/bin/python" -m pip install -e . -q
"$VENV/bin/python" -m pip install -e ".[tui]" -q 2>/dev/null || echo "(skip: OpenTUI screen needs Python 3.12+ — 'jobiee jobs' works regardless)"
"$VENV/bin/python" -m playwright install chromium 2>/dev/null || echo "(skip: playwright chromium install failed — pages may still work)"

if [ ! -f .env ]; then
  cp .env.example .env
  chmod 600 .env
  echo "(created .env with mode 600)"
else
  echo "(keep existing .env)"
fi

"$VENV/bin/jobiee" --help >/dev/null || { echo "smoke test failed: jobiee --help" >&2; exit 1; }
"$VENV/bin/bangalore-ai" --help >/dev/null || echo "(warn: bangalore-ai --help failed)"

echo ""
echo "Done. Next:"
echo "  source .venv/bin/activate"
echo "  jobiee onboard"
echo "  jobiee jobs --top 20     # or: jobiee tui  (OpenTUI approve screen)"
echo "  jobiee dashboard --port 8000"
