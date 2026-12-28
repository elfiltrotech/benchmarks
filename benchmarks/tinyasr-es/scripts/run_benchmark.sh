#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/python scripts/benchmark.py 2>&1 | tee results/benchmark.log
.venv/bin/python scripts/add_aggregate.py
.venv/bin/python scripts/make_chart.py
.venv/bin/python scripts/make_readme.py
