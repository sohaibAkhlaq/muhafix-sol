#!/usr/bin/env bash
# Muhafiz.sol - one command to set up and start the app (Linux, macOS, WSL).
#   bash run.sh            first run creates the environment (a few minutes), later runs start in seconds
#   PORT=8600 bash run.sh  use another port
set -euo pipefail

cd "$(dirname "$0")"
PORT="${PORT:-8501}"
VENV="${MUHAFIZ_VENV:-$HOME/.venvs/muhafiz-sol}"   # outside the project folder: faster on WSL and never committed

# 1. Python 3.12 or newer
PY=""
for c in python3.14 python3.13 python3.12 python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)'; then
    PY="$c"; break
  fi
done
if [ -z "$PY" ]; then
  echo "Python 3.12 or newer is required. Install it (for example: sudo apt install python3.12 python3.12-venv) and run this again."
  exit 1
fi

# 2. Environment (created once)
if [ ! -x "$VENV/bin/python" ]; then
  echo "Creating the Python environment in $VENV (first run only)."
  mkdir -p "$(dirname "$VENV")"
  if command -v uv >/dev/null 2>&1; then uv venv -q --python "$PY" "$VENV"; else "$PY" -m venv "$VENV"; fi
fi

# 3. Packages (installed once; reinstalled only when requirements.txt changes)
STAMP="$VENV/.requirements.sha"
NEW_SHA="$(sha256sum requirements.txt | cut -d' ' -f1)"
if [ ! -f "$STAMP" ] || [ "$(cat "$STAMP")" != "$NEW_SHA" ]; then
  echo "Installing the required packages (first run only)."
  LINKS=()
  [ -d local_work/wheels_linux ] && LINKS=(--find-links local_work/wheels_linux)   # offline copies if present
  if command -v uv >/dev/null 2>&1; then
    VIRTUAL_ENV="$VENV" uv pip install -q "${LINKS[@]}" -r requirements.txt
  else
    "$VENV/bin/python" -m pip install -q --upgrade pip
    "$VENV/bin/python" -m pip install -q "${LINKS[@]}" -r requirements.txt
  fi
  echo "$NEW_SHA" > "$STAMP"
fi

# 4. Model files are committed in models/, so nothing has to be trained or downloaded.
if [ ! -f models/model_mlp.joblib ]; then
  echo "The model files in models/ are missing. Restore them from the repository (git checkout -- models) and run this again."
  exit 1
fi

echo
echo "Muhafiz.sol is starting at http://localhost:$PORT  (press Ctrl+C to stop)"
exec "$VENV/bin/python" -m streamlit run app/app.py --server.port "$PORT" --server.headless true
