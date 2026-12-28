#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
VENV=/tmp/monty-venv
if [ ! -x "$VENV/bin/python" ]; then
  uv venv "$VENV" --python /usr/bin/python3
fi
uv pip install --python "$VENV/bin/python" -r requirements.txt
uv pip install --python "$VENV/bin/python" --target /tmp/monty-thirdparty requests==2.34.2 numpy==2.5.5 pydantic==2.14.4
export PYTHONDONTWRITEBYTECODE=1
"$VENV/bin/python" scripts/environment.py
"$VENV/bin/python" scripts/test_isolation_libraries.py > results/isolation-run.log
"$VENV/bin/python" scripts/benchmark.py
"$VENV/bin/python" scripts/memory.py
"$VENV/bin/python" scripts/report.py
"$VENV/bin/python" scripts/render.py
