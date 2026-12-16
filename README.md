A controlled tool-interface ablation for a local code-navigation agent

CS 5130 Data at Scale, Fall 2026. Theme 6, Track A, difficulty: Interface.

The model (Qwen 3.5 9B, 4-bit, MLX), system prompt, tool names, tool descriptions, decoding
settings and step budget are fixed. Only the rendering of tool output changes between conditions.

| ID | Condition | Change vs C0 |
|----|-----------|--------------|
| C0 | Baseline | whole-file view, no line numbers, raw tracebacks, all search results at once |
| C1 | Window-100 | file viewer shows 100 lines + position notice |
| C2 | Window-30 | same with 30 lines |
| C3 | Line numbers | line numbers on file output |
| C4 | Structured errors | one-line cause + hint instead of raw traceback / raw failing test output |
| C5 | Paginated search | 20 matches per page with "Results 1-20 of N" |
| C6 | Combined | best level of each factor, chosen on **dev only** (`select-c6`) |

`tests/test_config.py` checks that C1-C5 each differ from C0 in exactly one field, and
`tests/test_agent.py` checks that the system prompt, task message and tool specs are byte-identical
across conditions.

## Layout

```
ifablate/
  config.py       conditions (InterfaceConfig) and fixed run settings (RunConfig)
  interface.py    Renderer: the only code that differs by condition
  tools.py        list_dir, view, search, edit, run_tests (+ submit, handled by the agent)
  parsing.py      tool-call parser (Qwen JSON and XML formats)
  backends.py     MLXBackend (prompt-cache reuse) and ScriptedBackend (tests)
  agent.py        the loop: one tool call per turn, step budget, stop reasons
  tasks.py        task schema, validation, per-episode sandbox copies
  grading.py      locate / trace / fix checkers (fix = hidden tests)
  runner.py       condition x task x seed grid; shuffled order, resumable, JSONL logs
  evaluation.py   paired bootstrap + sign-flip test, Holm, failure taxonomy, report files
  cli.py          validate | smoke | bench | run | select-c6 | evaluate
tests/            unit + end-to-end tests (scripted model, no MLX needed)
examples/toy/     3 tiny tasks showing the task format
data/             the 45-task suite (repos, fix copies, hidden tests, tasks.jsonl)
scripts/          task specs and the builder that computes and verifies every answer
```

## Install and test

```bash
scripts/reproduce.sh <model>   # creates .venv with pinned versions, runs the tests, then the full experiment
# or set up by hand:
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements-lock.txt && pip install --no-deps -e .
python -m pytest -q
```

## Task suite

`data/` holds a ready 45-task suite on four real open-source repos (itsdangerous, PyJWT,
paginate, docopt), built and verified by `scripts/build_task_suite.py`. See `data/README.md`.

## Task format (`tasks.jsonl`, one JSON object per line; paths relative to the file)

```json
{"id": "test-locate-07", "split": "test", "type": "locate", "repo": "repos/projA",
 "prompt": "Where is the retry delay computed?", "accept": ["projA/net.py:212-214"],
 "tags": ["beyond_100_lines"]}
{"id": "test-trace-03", "split": "test", "type": "trace", "repo": "repos/projA",
 "prompt": "What timeout does fetch() use by default?", "accept": ["30", "30.0"]}
{"id": "test-fix-02", "split": "test", "type": "fix", "repo": "repos/projA_fix02",
 "prompt": "parse_date fails on ISO strings with a Z suffix. Fix it.",
 "visible_test_cmd": ["{python}", "-m", "pytest", "-q", "tests"],
 "hidden_test_cmd": ["{python}", "-m", "pytest", "-q", "tests_hidden"],
 "hidden_tests": "hidden/test-fix-02"}
```

Fix tasks are graded on the final repo state with hidden tests copied in after the episode.
`validate` refuses hidden tests stored inside the repo the agent can read. Use tags for the
"where the factor can matter" groups, then split results by tag with `evaluate --tags`.

## Workflow

```bash
M=<path or HF id of the 4-bit Qwen 3.5 9B MLX model>
ifablate validate --tasks data/tasks.jsonl
ifablate smoke --tasks data/tasks.jsonl --task-id dev-locate-01 --model $M      # read the transcript
ifablate bench --model $M --episodes 630                                         # time estimate
ifablate run --tasks data/tasks.jsonl --split dev --conditions C0,C1,C2,C3,C4,C5 --seeds 0 --model $M --out runs/dev
ifablate select-c6 --runs runs/dev --out runs/c6.json
# freeze tasks.jsonl and runs/c6.json (commit), then:
ifablate run --tasks data/tasks.jsonl --split test --conditions C0,C1,C2,C3,C4,C5,C6 --c6 runs/c6.json --seeds 0,1,2 --model $M --out runs/test
ifablate evaluate --runs runs/test --tags many_search_hits
```

`run` can be stopped and restarted; finished episodes are skipped and harness errors are retried.
It refuses to resume a directory if the model, run settings or the task file changed.

## Design decisions

- Same tools in every condition: `list_dir`, `view(path, start_line)`, `search(pattern, path, page)`,
  `edit(path, old_text, new_text)` (string replace, so no condition needs line numbers to edit),
  `run_tests()`, `submit(answer)`. Tool descriptions never change.
- Output is never truncated. If it overflows the 32,768-token context limit, the run stops and is
  logged as `context_overflow`.
- Fixed settings: temperature 0.7, top-p 0.8, thinking off, 25-step limit, 15-minute per-run timeout,
  seeds 0-2. The same seed is used for a task in every condition (paired design).
- C4 hints are fixed per error type and never mention task content. Harness messages (unparseable
  tool call, extra tool calls ignored) are identical in every condition.
- Search output is grep-style `path:line:text` in every condition; C3 only adds numbers to file views.
- Three unparseable turns in a row end the episode (`invalid_tool_call_format`).
- Episode order is shuffled so laptop throttling or background load is spread over all conditions.

## Metrics produced by `evaluate` (report/)

- Primary: task success (task-level mean over seeds) with 95% bootstrap CIs; paired bootstrap and
  sign-flip p-values (Holm-adjusted) for each condition vs C0.
- Secondary: turns, wall-clock time, prompt and completion tokens, invalid and repeated tool calls
  per episode, context-overflow rate.
- Failure taxonomy: invalid_tool_call_format, loop_repeated_action, context_overflow, step_limit,
  wrong_answer, broke_tests, tests_fail, timeout. Automatic; check a sample by hand.
- Performance vs. complexity (`complexity.csv`): lines of code per feature against its token-cost
  and success change vs C0.

## Reproduce

`scripts/reproduce.sh <model>` runs dev, selects C6, runs test, writes the report, and rebuilds the analysis tables and figures.

## Hypotheses and result labels

After the progress report, H1-H5 were reframed from directional
predictions to non-directional questions about how each interface change alters the agent's output.
Their scope (conditions, tasks, measure) is unchanged. The original wording is in the progress report
and is also kept in `analysis/hypotheses.py` (`ORIGINAL_WORDING`).

- H1: Window size (whole file, 100 lines, 30 lines; C0, C1, C2) changes success rate and the number of turns used.
- H2: Line numbers (C3 vs C0) change success rate on fix tasks.
- H3: Structured errors (C4 vs C0) change the rate of invalid or repeated tool calls per episode.
- H4: Paginated search (C5 vs C0) changes success rate on locate and trace tasks.
- H5: The combined condition (C6) differs in success rate from C0 and from every single-change condition.

Result labels: a contrast is "Change detected" only if its Holm-adjusted two-sided p < 0.05 and its
95% CI excludes zero; otherwise it is "No change detected". Holm is applied within each hypothesis's
table, and the ~15-point minimum effect from the progress report is not used as a label criterion. No
contrast meets the rule, so a 15-point minimum, a larger Holm family, or requiring all six H5 contrasts
would not change any label. The tests are unchanged: a paired bootstrap CI,
a two-sided sign-flip test and Holm correction. Turns and tokens were never tested and are reported as
observed values only. `analysis/hypotheses.py` defines the wording and the rule;
`analysis/hypothesis_tables.py` applies it, and `tests/test_hypotheses.py` checks both.

## Results and analysis

The run outputs used for the report are included:

```
runs/dev/results.jsonl     dev run (15 tasks x C0-C5 x seed 0), used only to choose C6
runs/c6.json               the C6 definition chosen by select-c6 from runs/dev
runs/test/                 test run (30 tasks x C0-C6 x seeds 0-2 = 630 episodes)
  results.jsonl            one record per episode
  run_meta.json            model, settings and file hashes
  events/<cond>/<task>__s<seed>.jsonl   every model turn and observation
  report/                  output of `ifablate evaluate`
```

The scripts in `analysis/` read those files and need no model:

```bash
python analysis/hypothesis_tables.py        # -> analysis/hypothesis_tables.md (tables + result labels)
python analysis/make_failure_material.py --runs runs/test --tasks data/tasks.jsonl --out analysis
                                            # -> failure_sample.md, paired_flips.md, edge_cases.md, summary_tables.md
python analysis/make_report_tables.py       # -> analysis/report_tables.md (run after hypothesis_tables.py)
python analysis/make_figures.py             # -> analysis/figures/*.png (needs matplotlib)
```
