# Every valid regex scores 0.5: task details are read from an empty `info`

**Environment:** `liuliu/regex-craft` 0.1.0 · **verifiers:** 0.3.1 and 0.3.0 (package requires `verifiers`)

## What happens

| Submitted regex | Reward as shipped | Reward with the fix |
|---|---|---|
| `[a-z]+\d{3}` (the reference) | 0.5 | 1.0 |
| `hello` (wrong) | 0.5 | 0.33 |

## Why

All three reward functions read `task_type`, `test_strings` and `expected_matches` from
`info`, but the dataset stores them as top-level columns, so `info` is empty. Every task
is treated as "write any regex", and any regex that compiles gets 0.5 without being tested.

## Fix

Put `task_type`, `test_strings` and `expected_matches` in an `info` dict on each dataset
row (or read them from the row's top-level columns in the reward functions).

Found with Churro, an open-source checker for RL graders ([link]). Happy to open a PR.
