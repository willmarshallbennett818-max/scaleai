#!/usr/bin/env bash
set -euo pipefail
export PYTHONUNBUFFERED=1
export PATH="$HOME/.local/bin:$PATH"

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is required but not installed" >&2
  exit 1
fi

VENV_DIR="/workspace/.venv"
# Try to create venv; if ensurepip missing, fall back to system python3 with get-pip
if [ ! -d "$VENV_DIR" ]; then
  if python3 -m venv "$VENV_DIR" 2>/dev/null; then
    :
  else
    echo "venv creation failed (ensurepip missing). Proceeding without venv." >&2
    USE_VENV=false
  fi
fi

if [ -d "$VENV_DIR" ] && [ -f "$VENV_DIR/bin/activate" ]; then
  # Activate venv only if activation script exists
  # shellcheck disable=SC1090
  source "$VENV_DIR/bin/activate"
  python3 -m pip install --upgrade pip >/dev/null || true
  python3 -m pip install -r /workspace/requirements.txt
else
  # No venv: ensure pip exists
  if ! python3 -m pip --version >/dev/null 2>&1; then
    echo "pip not found; bootstrapping via get-pip.py" >&2
    curl -sSLo /tmp/get-pip.py https://bootstrap.pypa.io/get-pip.py
    python3 /tmp/get-pip.py --user
    export PATH="$HOME/.local/bin:$PATH"
  fi
  python3 -m pip install --user --upgrade pip >/dev/null || true
  python3 -m pip install --user -r /workspace/requirements.txt
fi

exec python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
