#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
py=${PYTHON_BIN:-python3.12}
if ! command -v "$py" >/dev/null; then py=python3; fi
if [[ ! -x .venv/bin/python ]]; then "$py" -m venv .venv; fi
if ! cmp -s requirements.txt .venv/installed; then
 .venv/bin/python -m pip install -r requirements.txt
 cp requirements.txt .venv/installed
fi
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python analyze.py
