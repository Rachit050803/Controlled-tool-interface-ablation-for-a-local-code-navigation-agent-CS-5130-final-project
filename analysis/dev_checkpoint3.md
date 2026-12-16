# Checkpoint 3: dev run (runs/dev), evidence only

Model `mlx-community/Qwen3.5-9B-MLX-4bit`, split dev, conditions C0-C5, seed 0, 90 episodes.
Source: `runs/dev/results.jsonl`, `runs/dev/events/<cond>/<task>__s0.jsonl`, `runs/dev/report/summary.md`.

## Success by condition (from `ifablate evaluate --runs runs/dev`)

| condition | success | 95% CI | mean steps | median prompt tokens |
|---|---|---|---|---|
| C0 | 0.733 (11/15) | 0.467-0.933 | 9.47 | 34267 |
| C1 | 0.800 (12/15) | 0.600-1.000 | 13.13 | 49731 |
| C2 | 0.733 (11/15) | 0.533-0.933 | 16.07 | 49358 |
| C3 | 0.800 (12/15) | 0.600-1.000 | 11.00 | 36574 |
| C4 | 0.800 (12/15) | 0.600-1.000 | 9.27 | 34267 |
| C5 | 0.733 (11/15) | 0.533-0.933 | 9.47 | 24518 |

## Harness errors, timeouts, overflows

| item | count | episodes |
|---|---|---|
| harness_error | 0 | - |
| timeout | 0 | - |
| context_overflow | 1 | C3 dev-fix-04 (step 23, 32,812 > 32,768 tokens) |
| malformed_loop (3 unparseable turns) | 2 | C0 dev-trace-05, C5 dev-trace-05 |
| step_limit | 11 | |

All parse errors in the run occurred on turns that generated exactly 1,024 tokens
(`max_new_tokens`), i.e. the turn was cut off before a tool call was emitted.

## Per-task results (Y = success)

| task | C0 | C1 | C2 | C3 | C4 | C5 | solved |
|---|---|---|---|---|---|---|---|
| dev-fix-01 | Y | Y | Y | Y | Y | Y | 6/6 |
| dev-fix-02 | Y | Y | Y | Y | Y | Y | 6/6 |
| dev-fix-03 | Y | Y | Y | Y | Y | Y | 6/6 |
| dev-fix-04 | Y | n | Y | n | Y | n | 3/6 |
| dev-fix-05 | Y | Y | Y | Y | Y | Y | 6/6 |
| dev-locate-01 | n | Y | Y | Y | n | n | 3/6 |
| dev-locate-02 | Y | Y | Y | Y | Y | Y | 6/6 |
| dev-locate-03 | Y | Y | Y | Y | Y | Y | 6/6 |
| dev-locate-04 | n | Y | Y | Y | n | n | 3/6 |
| dev-locate-05 | Y | Y | n | Y | Y | Y | 5/6 |
| dev-trace-01 | Y | Y | Y | Y | Y | Y | 6/6 |
| dev-trace-02 | Y | Y | n | Y | Y | Y | 5/6 |
| dev-trace-03 | n | n | n | n | n | Y | 1/6 |
| dev-trace-04 | Y | Y | Y | Y | Y | Y | 6/6 |
| dev-trace-05 | n | n | n | n | Y | n | 1/6 |

Never solved in any condition: none. Solved in every condition: 8 of 15
(fix-01, fix-02, fix-03, fix-05, locate-02, locate-03, trace-01, trace-04).

## Evidence: always-solved tasks

Steps per condition (C0..C5) and the C0 tool sequence:

- **dev-fix-01** [15, 24, 10, 14, 9, 17]: list_dir, list_dir, view x3, run_tests, view test, edit, run_tests x2, search, view, run_tests, submit
- **dev-fix-02** [16, 13, 9, 9, 9, 8]: list_dir, list_dir, view jwt/api_jwt.py, list_dir tests, view test, edit, run_tests, submit
- **dev-fix-03** [20, 17, 8, 12, 9, 9]: list_dir x2, view paginate/__init__.py, run_tests, view test, edit, run_tests x2, submit
- **dev-fix-05** [10, 19, 7, 20, 9, 8]: list_dir, view docopt.py, run_tests, edit, run_tests x2, submit
- **dev-locate-02** [6, 5, 5, 5, 5, 5]: list_dir x2, search `ExpiredSignatureError`, view, submit `jwt/api_jwt.py:304`.
  The search observation (same grep format in every condition) already contains the answer line:
  > `jwt/api_jwt.py:304:            raise ExpiredSignatureError("Signature has expired")`
- **dev-locate-03** [5, 5, 5, 5, 5, 5]: list_dir x2, search `page_count`, view, submit `paginate/__init__.py:278`. Search observation:
  > `paginate/__init__.py:278:            self.page_count = ((self.item_count - 1) // self.items_per_page) + 1`
- **dev-trace-01** [4, 4, 4, 11, 12, 4]: list_dir, list_dir, view serializer.py, submit `itsdangerous` (C0: 4 steps).
- **dev-trace-04** [6, 10, 9, 10, 10, 13]: C0 viewed `paginate/__init__.py`, called the nonexistent tool `run` twice, submitted `95`.

## Evidence: tasks solved in 1/6 conditions

**dev-trace-03** (PyJWT default algorithm, accept `HS256`). In all six conditions the first call after
exploration (step 4) was `edit` on `def encode(`; C0-C4 reached the step limit without submitting.
Edit counts: C0 17, C1 16, C2 12, C3 15, C4 21, C5 5 (C5 then submitted `HS256`).
C0 excerpts:
> [3] OBS: `jwt/api_jws.py:103:    def encode(` / `jwt/api_jwt.py:44:    def encode(`
> [4] CALL edit {"path": "jwt/api_jws.py", "old_text": "def encode(", "new_text": "def encode(\n    payload,\n    key=None,\n    algorithm=None, ..."}
> [13] MODEL: "I see the file has been modified incorrectly. Let me look at the api_jwt.py file as well to understand the context better." (followed by another `edit`)
> [24] OBS ERR: `NoTestsError("this task has no visible tests to run")`

**dev-trace-05** (docopt `[default: 10]`, accept `10`). C0 and C5 ended `malformed_loop`, C1-C3 `step_limit`.
C0 excerpts:
> [4] CALL edit {"path": "docopt.py", "old_text": "class Dict(dict): ..."} -> `Edited docopt.py: replaced 3 line(s) with 12 line(s).`
> [8] CALL run {"command": "python docopt.py"} -> `UnknownToolError: unknown tool 'run'`
> [18] MODEL (1024 tok, no tool call): "Let me just analyze the code more carefully. I'll look at the `parse_defaults` function again: ..."

## Evidence: locate tasks split by line-number visibility

dev-locate-01 and dev-locate-04 failed in C0, C4, C5 (whole file, no line numbers) with identical
wrong answers, and passed in C1, C2, C3.

- dev-locate-01 (accept `signer.py:248-249`): C0/C4/C5 submitted `signer.py:175` after one whole-file view (266 lines). C0 final turn:
  > "Looking at the code, I can see that on line 175, there's a check that raises an error if the separator is not found ... `if self.sep not in signed_value:`"
- dev-locate-04 (accept `docopt.py:469-470`): C0/C4/C5 submitted `docopt.py:278` after one whole-file view (579 lines), quoting the correct code:
  > "`if len(usage_split) > 3: raise DocoptLanguageError('More than one \"usage:\" (case-insensitive).')`"
  C3 submitted `docopt.py:470` after the same single view ("Looking at lines 464-471 ...").
  C1 searched `usage:`, viewed from line 465, and submitted 470.

## PROPOSED changes (not made; for the team to decide)

1. Keep tasks unchanged. Dev is 15 tasks x 1 seed; the C0 95% CI is 0.467-0.933.
2. Replace or harden the 4 always-solved fix tasks (fix-01/02/03/05): e.g. bugs whose location is
   not named by the visible failing test, or two-line mutations.
3. Rewrite locate tasks whose natural search term returns the answer line directly
   (locate-02, locate-03), since grep output carries line numbers in every condition.
4. Replace trace questions answerable from memory or from one view (trace-01 default salt,
   trace-03 HS256) with version-specific computed values, as the data README already flags.

Any of 2-4 means editing `scripts/task_specs.py`, rebuilding, and rerunning dev into `runs/dev2`.
