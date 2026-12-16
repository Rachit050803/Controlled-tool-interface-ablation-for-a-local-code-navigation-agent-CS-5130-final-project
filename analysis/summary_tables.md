# Summary tables (copied verbatim from runs/test/report)

## summary.md

# Results summary (auto-generated; interpret it yourselves)

Episodes used: 630. Harness errors excluded: 0.

## Success by condition (task-level mean over seeds, 95% bootstrap CI over tasks)

| condition | n_tasks | n_episodes | success | ci_lo | ci_hi | mean_steps | median_prompt_tokens | median_completion_tokens | median_wall_s | tool_errors_per_ep | invalid_calls_per_ep | repeated_calls_per_ep | context_overflow_rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C0 | 30 | 90 | 0.878 | 0.778 | 0.967 | 8.244 | 26015.500 | 778.500 | 32.230 | 0.622 | 0.200 | 0.122 | 0.033 |
| C1 | 30 | 90 | 0.822 | 0.700 | 0.933 | 11.711 | 29661.500 | 912.000 | 30.490 | 0.711 | 0.200 | 0.300 | 0.000 |
| C2 | 30 | 90 | 0.756 | 0.633 | 0.867 | 13.822 | 29606.500 | 986.000 | 28.850 | 0.378 | 0.033 | 0.144 | 0.000 |
| C3 | 30 | 90 | 0.933 | 0.856 | 0.989 | 7.989 | 19523.500 | 705.000 | 32.925 | 0.733 | 0.167 | 0.178 | 0.011 |
| C4 | 30 | 90 | 0.878 | 0.778 | 0.967 | 8.578 | 30499.500 | 791.500 | 34.355 | 0.733 | 0.233 | 0.178 | 0.022 |
| C5 | 30 | 90 | 0.867 | 0.767 | 0.956 | 8.511 | 26060.500 | 767.500 | 31.985 | 0.656 | 0.222 | 0.189 | 0.022 |
| C6 | 30 | 90 | 0.911 | 0.822 | 0.978 | 10.489 | 23321.000 | 741.000 | 26.540 | 0.556 | 0.256 | 0.233 | 0.000 |


## Paired contrasts (difference in success, A minus B)

| contrast | a | b | n_tasks | missing_tasks | diff | ci_lo | ci_hi | p_perm | tasks_a_better | tasks_b_better | ties | p_holm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 vs C0 | C1 | C0 | 30 | 0 | -0.056 | -0.144 | 0.022 | 0.345 | 2 | 5 | 23 | 1.000 |
| C2 vs C0 | C2 | C0 | 30 | 0 | -0.122 | -0.233 | -0.022 | 0.059 | 3 | 8 | 19 | 0.356 |
| C3 vs C0 | C3 | C0 | 30 | 0 | 0.056 | -0.022 | 0.144 | 0.354 | 5 | 3 | 22 | 1.000 |
| C4 vs C0 | C4 | C0 | 30 | 0 | 0.000 | 0.000 | 0.000 | 1.000 | 0 | 0 | 30 | 1.000 |
| C5 vs C0 | C5 | C0 | 30 | 0 | -0.011 | -0.056 | 0.022 | 1.000 | 1 | 2 | 27 | 1.000 |
| C6 vs C0 | C6 | C0 | 30 | 0 | 0.033 | -0.067 | 0.133 | 0.680 | 5 | 4 | 21 | 1.000 |


## Success by task type

| condition | group | n_tasks | success |
|---|---|---|---|
| C0 | fix | 10 | 1.000 |
| C0 | locate | 10 | 0.733 |
| C0 | trace | 10 | 0.900 |
| C1 | fix | 10 | 0.900 |
| C1 | locate | 10 | 0.700 |
| C1 | trace | 10 | 0.867 |
| C2 | fix | 10 | 0.800 |
| C2 | locate | 10 | 0.733 |
| C2 | trace | 10 | 0.733 |
| C3 | fix | 10 | 0.933 |
| C3 | locate | 10 | 1.000 |
| C3 | trace | 10 | 0.867 |
| C4 | fix | 10 | 1.000 |
| C4 | locate | 10 | 0.733 |
| C4 | trace | 10 | 0.900 |
| C5 | fix | 10 | 0.967 |
| C5 | locate | 10 | 0.733 |
| C5 | trace | 10 | 0.900 |
| C6 | fix | 10 | 0.867 |
| C6 | locate | 10 | 1.000 |
| C6 | trace | 10 | 0.867 |


## Automatic failure categories

| condition | category | count |
|---|---|---|
| C0 | context_overflow | 3 |
| C0 | step_limit | 2 |
| C0 | wrong_answer | 6 |
| C1 | loop_repeated_action | 2 |
| C1 | step_limit | 2 |
| C1 | tests_fail | 3 |
| C1 | wrong_answer | 9 |
| C2 | broke_tests | 2 |
| C2 | loop_repeated_action | 1 |
| C2 | step_limit | 6 |
| C2 | tests_fail | 4 |
| C2 | wrong_answer | 9 |
| C3 | broke_tests | 1 |
| C3 | context_overflow | 1 |
| C3 | invalid_tool_call_format | 1 |
| C3 | loop_repeated_action | 1 |
| C3 | step_limit | 1 |
| C3 | wrong_answer | 1 |
| C4 | context_overflow | 2 |
| C4 | step_limit | 2 |
| C4 | wrong_answer | 7 |
| C5 | broke_tests | 1 |
| C5 | context_overflow | 2 |
| C5 | step_limit | 2 |
| C5 | wrong_answer | 7 |
| C6 | broke_tests | 3 |
| C6 | invalid_tool_call_format | 1 |
| C6 | step_limit | 2 |
| C6 | tests_fail | 1 |
| C6 | wrong_answer | 1 |


## Performance vs. complexity (single-factor conditions vs C0)

| condition | feature | feature_loc | median_prompt_tokens | token_change_vs_C0 | success_change_vs_C0 |
|---|---|---|---|---|---|
| C1 | window | 8 | 29661.500 | 3646.000 | -0.056 |
| C2 | window | 8 | 29606.500 | 3591.000 | -0.122 |
| C3 | line_numbers | 4 | 19523.500 | -6492.000 | 0.056 |
| C4 | structured_errors | 61 | 30499.500 | 4484.000 | 0.000 |
| C5 | search_page_size | 11 | 26060.500 | 45.000 | -0.011 |


## Success split by tag `many_search_hits`

| condition | group | n_tasks | success |
|---|---|---|---|
| C0 | with tag | 10 | 0.900 |
| C0 | without tag | 20 | 0.867 |
| C1 | with tag | 10 | 0.800 |
| C1 | without tag | 20 | 0.833 |
| C2 | with tag | 10 | 0.733 |
| C2 | without tag | 20 | 0.767 |
| C3 | with tag | 10 | 0.967 |
| C3 | without tag | 20 | 0.917 |
| C4 | with tag | 10 | 0.900 |
| C4 | without tag | 20 | 0.867 |
| C5 | with tag | 10 | 0.900 |
| C5 | without tag | 20 | 0.850 |
| C6 | with tag | 10 | 0.967 |
| C6 | without tag | 20 | 0.883 |


## complexity.csv

```csv
condition,feature,feature_loc,median_prompt_tokens,token_change_vs_C0,success_change_vs_C0
C1,window,8,29661.5,3646.0,-0.05555555555555556
C2,window,8,29606.5,3591.0,-0.12222222222222223
C3,line_numbers,4,19523.5,-6492.0,0.055555555555555566
C4,structured_errors,61,30499.5,4484.0,0.0
C5,search_page_size,11,26060.5,45.0,-0.011111111111111112
```
