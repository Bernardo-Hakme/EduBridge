#!/usr/bin/env bash
# Start the EduBridge backend in production mode (used by the systemd unit and
# usable on its own, for example under supervisor or in a terminal).
#
#   deploy/start.sh            migrate, collectstatic, then exec Gunicorn
#   deploy/start.sh --check    only migrate and collectstatic (systemd ExecStartPre)
#
# Environment: everything in ../.env is read by the app itself; VENV_DIR
# (default backend/.venv) selects the virtual environment.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$REPO_DIR/backend"
VENV_DIR="${VENV_DIR:-$BACKEND_DIR/.venv}"
PYTHON="$VENV_DIR/bin/python"
export DJANGO_SETTINGS_MODULE="${DJANGO_SETTINGS_MODULE:-edubridge.settings.prod}"

if [[ ! -x "$PYTHON" ]]; then
  echo "No virtual environment at $VENV_DIR; run deploy/setup.sh first." >&2
  exit 1
fi

cd "$BACKEND_DIR"
# Creates missing tables, adopts a database from the previous backend without
# touching its rows, and refuses a database from another schema version.
"$PYTHON" manage.py migrate --noinput
# Publishes frontend/dist (if built) into STATIC_ROOT for the reverse proxy.
"$PYTHON" manage.py collectstatic --noinput --clear --verbosity 0

if [[ "${1:-}" == "--check" ]]; then
  exit 0
fi
exec "$VENV_DIR/bin/gunicorn" --config "$REPO_DIR/deploy/gunicorn.conf.py"
