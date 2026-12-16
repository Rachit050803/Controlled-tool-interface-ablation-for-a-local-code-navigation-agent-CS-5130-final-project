# Hypothesis comparison tables and result labels

Source: `runs/test`, 630 episodes, 0 harness errors excluded. Unit = task (mean success over seeds 0-2). diff = mean over tasks of (A − B); 95% CI = paired bootstrap over tasks (10,000 resamples, seed 0); p_perm = two-sided sign-flip test. `a_higher`/`b_higher` = tasks where A/B has the larger per-task mean. `ties_both_1.0` = tasks where both conditions succeeded on every seed. Contrasts here are additional to the `evaluate` family (C1-C6 vs C0); `p_holm_within_table` adjusts only within the table it appears in.

H1-H5 were reframed after the progress report from directional predictions to non-directional questions; scope, conditions, data and tests are unchanged. The original wording is in the progress report.

Result rule: "Change detected" only if the Holm-adjusted two-sided p < 0.05 and the 95% CI excludes zero; otherwise "No change detected". The ~15-point minimum effect from the progress report is not applied as a label criterion. Labels use the Holm correction within each hypothesis's table (`p_holm_within_table`). Turns and tokens were never tested for significance and are reported as observed values only.

## H1: Window size (whole file, 100 lines, 30 lines; C0, C1, C2) changes success rate and the number of turns used.

Original directional wording (progress report): "a 100-line window works better than showing whole files, and a 30-line window works worse than 100."

| contrast | n_tasks | mean_a | mean_b | diff | ci_lo | ci_hi | p_perm | a_higher | b_higher | ties | ties_both_1.0 | p_holm_within_table | result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 vs C0 | 30 | 0.822 | 0.878 | -0.056 | -0.144 | 0.022 | 0.345 | 2 | 5 | 23 | 21 | 0.691 | No change detected |
| C2 vs C1 | 30 | 0.756 | 0.822 | -0.067 | -0.189 | 0.044 | 0.351 | 4 | 6 | 20 | 17 | 0.691 | No change detected |
| C2 vs C0 | 30 | 0.756 | 0.878 | -0.122 | -0.233 | -0.022 | 0.059 | 3 | 8 | 19 | 17 | 0.178 | No change detected |


Mean turns per episode (observed, not tested): C0 8.2, C1 11.7, C2 13.8


Median prompt tokens per episode: C0 26016, C1 29662, C2 29606



## H2: Line numbers (C3 vs C0) change success rate on fix tasks.

Original directional wording (progress report): "line numbers help on fix tasks."

Fix tasks only (10 tasks):


| contrast | n_tasks | mean_a | mean_b | diff | ci_lo | ci_hi | p_perm | a_higher | b_higher | ties | ties_both_1.0 | p_holm_within_table | result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C3 vs C0 | 10 | 0.933 | 1.000 | -0.067 | -0.167 | 0.000 | 0.496 | 0 | 2 | 8 | 8 | 0.496 | No change detected |


For reference, same contrast on the other task types (not part of H2):


| contrast | n_tasks | mean_a | mean_b | diff | ci_lo | ci_hi | p_perm | a_higher | b_higher | ties | ties_both_1.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C3 vs C0 (locate) | 10 | 1.000 | 0.733 | 0.267 | 0.100 | 0.433 | 0.064 | 5 | 0 | 5 | 5 |
| C3 vs C0 (trace) | 10 | 0.867 | 0.900 | -0.033 | -0.100 | 0.000 | 1.000 | 0 | 1 | 9 | 8 |


Median prompt tokens per fix episode: C0 59182, C3 80958



## H3: Structured errors (C4 vs C0) change the rate of invalid or repeated tool calls per episode.

Original directional wording (progress report): "structured errors lead to fewer invalid or repeated tool calls."

Per-episode counts averaged per task, then paired over tasks. `malformed_calls` = unparseable turns (the 'invalid tool calls' metric in `evaluate`); `repeated_calls` = tool call identical to the previous one; `tool_errors` = tool calls that returned an error (shown for reference; not named in H3). Negative diff = fewer in C4.


| contrast | metric | n_tasks | mean_a | mean_b | diff | ci_lo | ci_hi | p_perm | a_higher | b_higher | ties | p_holm_within_table | result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C4 vs C0 | malformed_calls | 30 | 0.233 | 0.200 | 0.033 | -0.156 | 0.233 | 0.752 | 3 | 2 | 25 | 0.752 | No change detected |
| C4 vs C0 | repeated_calls | 30 | 0.178 | 0.122 | 0.056 | -0.022 | 0.156 | 0.372 | 4 | 2 | 24 | 0.745 | No change detected |


Reference:


| contrast | metric | n_tasks | mean_a | mean_b | diff | ci_lo | ci_hi | p_perm | a_higher | b_higher | ties |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C4 vs C0 | tool_errors | 30 | 0.733 | 0.622 | 0.111 | -0.111 | 0.344 | 0.425 | 5 | 2 | 23 |
| C4 vs C0 | success | 30 | 0.878 | 0.878 | 0.000 | 0.000 | 0.000 | 1.000 | 0 | 0 | 30 |



## H4: Paginated search (C5 vs C0) changes success rate on locate and trace tasks.

Original directional wording (progress report): "paginated search helps on locate and trace tasks."

| contrast | n_tasks | mean_a | mean_b | diff | ci_lo | ci_hi | p_perm | a_higher | b_higher | ties | ties_both_1.0 | p_holm_within_table | result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C5 vs C0 (locate+trace, 20 tasks) | 20 | 0.817 | 0.817 | 0.000 | -0.050 | 0.050 | 1.000 | 1 | 1 | 18 | 13 | 1.000 | No change detected |
| C5 vs C0 (many_search_hits, 10 tasks) | 10 | 0.900 | 0.900 | 0.000 | -0.100 | 0.100 | 1.000 | 1 | 1 | 8 | 7 | 1.000 | No change detected |


Median prompt tokens (locate+trace): C0 13120, C5 18970



## H5: The combined condition (C6) differs in success rate from C0 and from every single-change condition.

Original directional wording (progress report): "the combined setup improves on the baseline more than any single change."

C6 against C0 and against every single-factor condition (no 'best single' is picked here, since choosing it from test results would be post hoc):


| contrast | n_tasks | mean_a | mean_b | diff | ci_lo | ci_hi | p_perm | a_higher | b_higher | ties | ties_both_1.0 | p_holm_within_table | result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C6 vs C0 | 30 | 0.911 | 0.878 | 0.033 | -0.067 | 0.133 | 0.680 | 5 | 4 | 21 | 20 | 1.000 | No change detected |
| C6 vs C1 | 30 | 0.911 | 0.822 | 0.089 | -0.022 | 0.211 | 0.217 | 7 | 3 | 20 | 19 | 1.000 | No change detected |
| C6 vs C2 | 30 | 0.911 | 0.756 | 0.156 | 0.044 | 0.267 | 0.024 | 11 | 2 | 17 | 16 | 0.142 | No change detected |
| C6 vs C3 | 30 | 0.911 | 0.933 | -0.022 | -0.067 | 0.022 | 0.623 | 1 | 3 | 26 | 24 | 1.000 | No change detected |
| C6 vs C4 | 30 | 0.911 | 0.878 | 0.033 | -0.067 | 0.133 | 0.680 | 5 | 4 | 21 | 20 | 1.000 | No change detected |
| C6 vs C5 | 30 | 0.911 | 0.867 | 0.044 | -0.044 | 0.133 | 0.505 | 5 | 4 | 21 | 20 | 1.000 | No change detected |


## Result labels

One label per hypothesis: "Change detected" if any tested contrast in its table meets the rule. No tested contrast meets the rule, so none of the alternatives (a 15-point minimum effect, a larger Holm family such as C1-C6 vs C0 in report Table 1, or requiring all six H5 contrasts to change) would change any label; each can only remove detections.

| hypothesis | tested contrasts | contrasts with a change | result | note |
|---|---|---|---|---|
| H1 | 3 | 0 | No change detected | turns changed (observed: mean C0 8.2, C1 11.7, C2 13.8); success not significant after Holm |
| H2 | 1 | 0 | No change detected | an increase was impossible (C0 solved every fix task) |
| H3 | 2 | 0 | No change detected | call rates rose slightly (CIs include zero); outcomes unchanged in all 90 paired runs |
| H4 | 2 | 0 | No change detected | – |
| H5 | 6 | 0 | No change detected | wide interval vs C0 (-0.067 to +0.133) |

## Seed variance (same task, same condition, seeds 0-2)

| condition | tasks | 3/3 success | 0/3 success | mixed (1/3 or 2/3) | mean within-task SD of success |
|---|---|---|---|---|---|
| C0 | 30 | 24 | 1 | 5 | 0.079 |
| C1 | 30 | 22 | 3 | 5 | 0.079 |
| C2 | 30 | 18 | 1 | 11 | 0.173 |
| C3 | 30 | 26 | 1 | 3 | 0.047 |
| C4 | 30 | 24 | 1 | 5 | 0.079 |
| C5 | 30 | 23 | 1 | 6 | 0.094 |
| C6 | 30 | 25 | 1 | 4 | 0.063 |
