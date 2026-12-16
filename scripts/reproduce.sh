#!/usr/bin/env bash
# Reproduce all reported results with one command: scripts/reproduce.sh <mlx-model-path-or-hf-id> [seeds]
set -euo pipefail
MODEL="${1:?usage: scripts/reproduce.sh <model> [seeds, default 0,1,2]}"
SEEDS="${2:-0,1,2}"
TASKS=data/tasks.jsonl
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
