# data/: the task suite

45 tasks (15 dev, 30 test), each split evenly into locate, trace, and fix:
dev 5/5/5, test 10/10/10. Built by `scripts/build_task_suite.py` from the specs in
`scripts/task_specs.py`. Do not edit `tasks.jsonl` by hand. Change the specs and rebuild.

```bash
python scripts/build_task_suite.py           # rebuild tasks.jsonl, repos/fix/*, hidden/*
python scripts/build_task_suite.py --check   # re-verify everything, write nothing
```

## Repositories (copied unmodified from released packages)

| Folder | Source | License | Python lines |
|---|---|---|---|
| repos/itsdangerous | itsdangerous 2.2.0 (PyPI wheel) | BSD-3-Clause | 1,199 |
| repos/pyjwt | PyJWT 2.7.0 as packaged by Ubuntu (includes Ubuntu security patches) | MIT | 2,433 |
| repos/paginate | paginate 0.5.7 (PyPI wheel) | MIT | 877 |
| repos/docopt | docopt 0.6.2 (PyPI wheel) | MIT | 579 |

Each folder keeps its license file. `repos/fix/<task-id>/` is a copy with one injected bug plus
a visible test in `tests/`. `hidden/<task-id>/tests_hidden/` holds the grading tests, outside
any repo the agent can read.

## How answers are guaranteed correct

- Locate: answers come from literal text anchors, so line numbers are computed, not typed.
  Some accept a 2–3 line range, such as an `if` line and the `raise` under it.
- Trace: each answer is checked by running code against the clean repo.
- Fix: the visible and hidden tests must pass on the clean repo and fail on the buggy copy.

## Tags (for `ifablate evaluate --tags ...`)

- `beyond_30_lines`, `beyond_100_lines`: the target line is past line 30 / 100 of its file.
- `many_search_hits`: the task's natural search term matches more than 20 lines in the repo,
  so paginated search (C5) shows more than one page. Test: 10 of 30 tasks.

## Known limitations (state these in the report)

- These are popular libraries, so Qwen may have seen them in training. Locate answers depend on
  this exact version's line numbers, but some trace answers (e.g. HS256, the default salt) may be
  answerable from memory.
- 28 of 30 test tasks target lines past line 100, so a `beyond_100_lines` split has almost no
  comparison group. Windowing matters in nearly every task; the tag cannot isolate where.
- Difficulty is not calibrated yet. Run the dev split and check that C0 lands near 30–60%.
- Bugs are injected one-line mutations, simpler than real-world bugs.
