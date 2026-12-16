#!/bin/zsh
set -e
cd "${0:A:h}"
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"
runtime=".venv/bin/python"
if [[ ! -x "$runtime" ]]; then
  python3 -m venv .venv
fi
if ! "$runtime" -c 'import mcp, jsonschema, httpx, pydantic' 2>/dev/null; then
  "$runtime" -m pip install -r requirements.txt
fi
exec "$runtime" avvia.py
