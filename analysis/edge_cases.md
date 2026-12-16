# Edge cases (runs/test)

Counts and examples only. Harness-error episodes excluded.

## Context overflows

| condition | episodes | overflows |
|---|---|---|
| C0 | 90 | 3 |
| C1 | 90 | 0 |
| C2 | 90 | 0 |
| C3 | 90 | 1 |
| C4 | 90 | 2 |
| C5 | 90 | 2 |
| C6 | 90 | 0 |

| task | condition | seed | step | prompt tokens | files viewed (times; start_lines) |
|---|---|---|---|---|---|
| test-locate-04 | C0 | 1 | 16 | 34272 | jwt/algorithms.py ×4 (1,140,290,1) |
| test-locate-04 | C0 | 2 | 10 | 37817 | jwt/algorithms.py ×6 (290,435,280,295,296,293) |
| test-trace-10 | C0 | 1 | 25 | 33418 | docopt.py ×6 (1,245,85,70,65,60) |
| test-fix-05 | C3 | 2 | 15 | 34124 | tests/test_regression.py ×1 (1); jwt/api_jws.py ×4 (1,329,170,250); jwt/algorithms.py ×1 (1); jwt/api_jwt.py ×1 (1); jwt/__init__.py ×1 (1) |
| test-locate-04 | C4 | 1 | 16 | 34272 | jwt/algorithms.py ×4 (1,140,290,1) |
| test-locate-04 | C4 | 2 | 10 | 37817 | jwt/algorithms.py ×6 (290,435,280,295,296,293) |
| test-locate-04 | C5 | 1 | 13 | 33672 | jwt/algorithms.py ×4 (1,285,1,129) |
| test-trace-10 | C5 | 1 | 25 | 33418 | docopt.py ×6 (1,245,85,70,65,60) |

## Timeouts (15-minute episode limit)

| condition | timeouts |
|---|---|
| C0 | 0 |
| C1 | 0 |
| C2 | 0 |
| C3 | 0 |
| C4 | 0 |
| C5 | 0 |
| C6 | 0 |

## Edit calls whose old_text contains line-number prefixes

`N | ` = the C3/C6 view format; `N:`/`N<tab>` = other numeric prefixes. An edit is counted if any line of old_text starts with such a prefix.

| condition | line numbers shown | edit calls | failed edits | old_text with `N \| ` prefix | of those, failed | other numeric prefix |
|---|---|---|---|---|---|---|
| C0 | False | 72 | 25 | 0 | 0 | 0 |
| C1 | False | 72 | 21 | 0 | 0 | 0 |
| C2 | False | 47 | 14 | 0 | 0 | 0 |
| C3 | True | 73 | 25 | 0 | 0 | 0 |
| C4 | False | 86 | 36 | 0 | 0 | 0 |
| C5 | False | 74 | 24 | 0 | 0 | 0 |
| C6 | True | 46 | 12 | 0 | 0 | 0 |

Examples:

_none_

## Repeated identical tool calls (same name and arguments as the previous call)

| condition | episodes | episodes with ≥1 repeat | total repeats | episodes with ≥3 repeats |
|---|---|---|---|---|
| C0 | 90 | 10 | 11 | 0 |
| C1 | 90 | 18 | 27 | 2 |
| C2 | 90 | 11 | 13 | 1 |
| C3 | 90 | 10 | 16 | 1 |
| C4 | 90 | 12 | 16 | 0 |
| C5 | 90 | 15 | 17 | 0 |
| C6 | 90 | 14 | 21 | 2 |

Episodes with the most repeats:

- test-trace-10 · C3 · seed 0: 5 repeats; fail; repeated: `run_tests()` ×5
- test-trace-10 · C6 · seed 2: 4 repeats; fail; repeated: `run_tests()` ×4
- test-trace-10 · C1 · seed 0: 3 repeats; fail; repeated: `run_tests()` ×2, `edit(test_docopt.py)` ×1
- test-trace-10 · C1 · seed 1: 3 repeats; fail; repeated: `run_tests()` ×3
- test-trace-10 · C2 · seed 1: 3 repeats; fail; repeated: `run_tests()` ×3
- test-fix-04 · C6 · seed 2: 3 repeats; fail; repeated: `run_tests()` ×3

## Paginated searches: answer on a later page, page never requested

Conditions with paginated search: C5. For each search call with more than one page, the match list is recomputed on the task's starting repository and checked for the task's target line (locate: anchor line; trace: evidence line; fix: mutated line). A case counts when the target is on page k > 1 and the agent never searched the same pattern and path with page ≥ k. Recomputed match counts that differ from the logged count (e.g. after the agent edited files) are flagged and excluded.

- searches with more than one page (first occurrence per pattern/path per episode): 5
- excluded because the recomputed count differed from the log: 0
- target line on a later page: 2
- of those, the needed page was never requested: 2

| task | condition | seed | step | pattern | matches | target on page | pages requested | episode |
|---|---|---|---|---|---|---|---|---|
| test-trace-08 | C5 | 0 | 23 | `^` | 896 | 13 | [1] | success |
| test-locate-03 | C5 | 0 | 3 | `typ` | 44 | 2 | [1] | fail |
