#!/usr/bin/env bash
# Create the Python virtual environment and install the backend (no Docker).
#
#   deploy/setup.sh                  runtime packages, .env, database
#   deploy/setup.sh --dev            plus pytest, httpx and ruff
#   deploy/setup.sh --llm            plus the optional anthropic SDK
#   deploy/setup.sh --frontend       plus `npm ci && npm run build` in frontend/
#   deploy/setup.sh --recreate       delete and rebuild the virtual environment
#   deploy/setup.sh --seed           plus the fictional demo cohort
#
# Environment: PYTHON (default python3), VENV_DIR (default backend/.venv).
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$REPO_DIR/backend"
VENV_DIR="${VENV_DIR:-$BACKEND_DIR/.venv}"
PYTHON_BIN="${PYTHON:-python3}"
DEV=0 LLM=0 FRONTEND=0 RECREATE=0 SEED=0
for arg in "$@"; do
  case "$arg" in
    --dev) DEV=1 ;;
    --llm) LLM=1 ;;
    --frontend) FRONTEND=1 ;;
    --recreate) RECREATE=1 ;;
    --seed) SEED=1 ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done

"$PYTHON_BIN" - <<'PY'
import sys
if sys.version_info < (3, 12):
    sys.exit(f"Python 3.12+ is required (Django 6.1); found {sys.version.split()[0]}")
PY

if [[ $RECREATE -eq 1 && -d "$VENV_DIR" ]]; then
  echo "Removing $VENV_DIR"
  rm -rf "$VENV_DIR"
fi
if [[ ! -x "$VENV_DIR/bin/python" ]]; then
  echo "Creating virtual environment in $VENV_DIR"
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi
PIP=("$VENV_DIR/bin/python" -m pip)
"${PIP[@]}" install --quiet --upgrade pip
REQUIREMENTS=(-r "$BACKEND_DIR/requirements.txt")
[[ $DEV -eq 1 ]] && REQUIREMENTS+=(-r "$BACKEND_DIR/requirements-dev.txt")
[[ $LLM -eq 1 ]] && REQUIREMENTS+=(-r "$BACKEND_DIR/requirements-llm.txt")
"${PIP[@]}" install --quiet "${REQUIREMENTS[@]}"

ENV_FILE="$REPO_DIR/.env"
if [[ ! -f "$ENV_FILE" ]]; then
  echo "Creating $ENV_FILE from .env.example"
  cp "$REPO_DIR/.env.example" "$ENV_FILE"
fi
if ! grep -qE '^DJANGO_SECRET_KEY=.+' "$ENV_FILE"; then
  SECRET="$("$VENV_DIR/bin/python" -c 'import secrets; print(secrets.token_urlsafe(50))')"
  if grep -qE '^DJANGO_SECRET_KEY=' "$ENV_FILE"; then
    sed -i.bak "s|^DJANGO_SECRET_KEY=.*|DJANGO_SECRET_KEY=$SECRET|" "$ENV_FILE" && rm -f "$ENV_FILE.bak"
  else
    printf '\nDJANGO_SECRET_KEY=%s\n' "$SECRET" >> "$ENV_FILE"
  fi
  echo "Generated DJANGO_SECRET_KEY in $ENV_FILE"
fi

if [[ $FRONTEND -eq 1 ]]; then
  (cd "$REPO_DIR/frontend" && npm ci && npm run build)
fi

cd "$BACKEND_DIR"
mkdir -p data staticfiles
export DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-edubridge.settings.prod}"
"$VENV_DIR/bin/python" manage.py check
"$VENV_DIR/bin/python" manage.py migrate --noinput
"$VENV_DIR/bin/python" manage.py collectstatic --noinput --clear --verbosity 0
if [[ $SEED -eq 1 ]]; then
  "$VENV_DIR/bin/python" manage.py seed
fi
echo "Backend ready. Development: (cd backend && .venv/bin/python manage.py runserver 8000)"
echo "Production: deploy/start.sh, or install deploy/systemd/edubridge.service"
