#!/usr/bin/env bash
# Reproduce all reported results with one command: scripts/reproduce.sh <mlx-model-path-or-hf-id> [seeds]
#
# 1. Creates an isolated virtual environment (.venv) with the exact package versions in
#    requirements-lock.txt. If a virtual environment is already active, the pinned versions
#    are installed into that one instead.
# 2. Runs the test suite and stops if any test fails.
# 3. Runs dev, selects C6 from dev only, runs test, evaluates, and rebuilds the analysis.
# An interrupted run can be restarted with the same command: finished episodes are skipped.
set -euo pipefail
MODEL="${1:?usage: scripts/reproduce.sh <model> [seeds, default 0,1,2]}"
SEEDS="${2:-0,1,2}"
cd "$(dirname "$0")/.."    # repository root, wherever the script is called from
TASKS=data/tasks.jsonl

# 1. Isolated environment with pinned dependencies (Python 3.13 preferred; set PYTHON to choose)
if [ -z "${VIRTUAL_ENV:-}" ]; then
    if [ ! -d .venv ]; then
        PYTHON="${PYTHON:-$(command -v python3.13 || command -v python3)}"
        "$PYTHON" -m venv .venv
    fi
    # shellcheck disable=SC1091
    source .venv/bin/activate
fi
PYVER="$(python -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
if ! python -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
    echo "error: Python $PYVER is too old for requirements-lock.txt; install Python 3.13," >&2
    echo "       delete .venv and rerun (or set PYTHON=/path/to/python3.13)" >&2
    exit 1
fi
[ "$PYVER" = "3.13" ] || echo "warning: reported runs used Python 3.13, this is Python $PYVER" >&2
python -m pip install -q --upgrade pip
python -m pip install -q -r requirements-lock.txt
python -m pip install -q --no-deps -e .

# 2. Tests first: no experiment runs on a broken harness
python -m pytest -q

# 3. Experiment and analysis
python scripts/build_task_suite.py --check
python -m ifablate validate --tasks "$TASKS"
caffeinate -i true 2>/dev/null && KEEP_AWAKE="caffeinate -i" || KEEP_AWAKE=""
$KEEP_AWAKE python -m ifablate run --tasks "$TASKS" --split dev --conditions C0,C1,C2,C3,C4,C5 --seeds 0 \
    --model "$MODEL" --out runs/dev
python -m ifablate select-c6 --runs runs/dev --out runs/c6.json
$KEEP_AWAKE python -m ifablate run --tasks "$TASKS" --split test --conditions C0,C1,C2,C3,C4,C5,C6 \
    --c6 runs/c6.json --seeds "$SEEDS" --model "$MODEL" --out runs/test
python -m ifablate evaluate --runs runs/test --tags many_search_hits
# Analysis tables and figures used in the report (no model needed)
python analysis/hypothesis_tables.py
python analysis/make_failure_material.py --runs runs/test --tasks "$TASKS" --out analysis
python analysis/make_report_tables.py
python analysis/make_figures.py
