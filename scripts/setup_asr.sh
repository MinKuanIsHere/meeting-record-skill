#!/usr/bin/env bash
set -euo pipefail
VENV="${MEETING_ASR_VENV:-${XDG_DATA_HOME:-$HOME/.local/share}/meeting-record/.venv}"
if command -v uv >/dev/null 2>&1; then
  uv venv --python 3.11 "$VENV" --clear
  uv pip install --python "$VENV/bin/python" "faster-whisper>=1.2,<2"
else
  echo "uv is required: https://docs.astral.sh/uv/" >&2
  exit 2
fi
"$VENV/bin/python" -c 'import faster_whisper; print("faster-whisper", faster_whisper.__version__)'
