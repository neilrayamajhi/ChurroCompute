# DRAFT: Do RL environments on Prime's Hub grade correctly?

> **Do not publish yet.** Every number below came from verifiers 0.3.0 in September 2026.
> Recheck each finding on the current verifiers (v1) before posting, and label any that
> turn out to be version mismatches instead of environment bugs. Checklist at the bottom.

## Summary

We fed the graders of popular single-turn environments on Prime Intellect's Environments
Hub answers whose correct score we already knew: the reference answer, a wrong answer, a
blank answer, and the reference reworded ("Answer: X"). A working grader should score
them in that order. Several didn't:

- **regex-craft**: a correct regex and the word `hello` both score 0.5. The grader never tests the regex.
- **fingpt-sentiment**: `Answer: neutral` (correct) scores 0, below the wrong bare answer `positive` (0.1).
- **kyleavery/capa**: the grader couldn't tell right from wrong in our pre-flight check. _(Details to write up after recheck.)_
- **iso8601-recurrence**: every answer scored 0 under verifiers 0.3.0, including the reference. _(Likely a version mismatch; recheck before mentioning.)_

None of these checks needs a GPU or an AI model. Each one takes seconds.

## Why this matters

In RL training, the grader's score is the only feedback a model gets. A grader that pays
for wrong answers teaches wrong answers. A grader that punishes correct but reworded answers
teaches formatting instead of the skill. Both kinds of bug produce believable-looking
training numbers. On fingpt-sentiment, pass rates fell as models got bigger, because bigger
models write "Answer: neutral."

## What we checked

The 39 most-starred single-turn environments on the Hub that our setup could run
(no sandboxes, agents, tools or LLM judges), on 2026-09-28:

| Outcome | Count |
|---|---|
| Grader separates right from wrong | 18 |
| Grader can't tell right from wrong | 1 (kyleavery/capa) |
| Needs Linux to check (math-verify process pool) | 3 |
| Can't check automatically (no literal answer key) | 8 |
| Won't load on verifiers 0.3.0 | 7 |
| Check timed out | 2 |

Plus two environments examined in depth during training runs (regex-craft,
iso8601-recurrence), and a phrasing check on 5 tasks each of several environments
(fingpt-sentiment 100% of rewordings rejected; OpenMed_MedMCQA and gsm8k 0%).

## Findings in detail

### regex-craft (liuliu/regex-craft 0.1.0)

| Submitted regex | Score as shipped | Score with the bug fixed |
|---|---|---|
| `[a-z]+\d{3}` (the reference) | 0.5 | 1.0 |
| `hello` (wrong) | 0.5 | 0.33 |

Cause, from the environment's source: all three reward functions read task details from
`info`, but the dataset stores them as top-level columns, so `info` is empty. Every task is
treated as "generate a regex", and any valid regex gets 0.5 without being tested. Fix: put
`task_type`, `test_strings` and `expected_matches` inside an `info` dict per row.

### fingpt-sentiment (0.1.1)

| Submitted | Correct? | Score |
|---|---|---|
| `neutral` | yes | 1.1 |
| `Answer: neutral` | yes | 0.0 |
| `**neutral**` | yes | 0.0 |
| `positive` | no | 0.1 |

The grader matches the bare word exactly, so a wrong bare answer beats a correct answer with a prefix.

## What we are not claiming

- A grader that passes these checks is not proven correct. We test a handful of answers per task.
- "Can't check" is not "broken". It means there's no literal answer key to test with.
- Environments that failed to load may work fine on a newer verifiers.

## Related tools

verifiers ships `vf-validate` (since June 2026), which checks a reference answer when the
author implements a `validate()` hook, and flags tasks that score 1.0 with no work done.
Harbor ships `oracle` and `nop` agents for the same idea on coding tasks. Churro adds checks
those tools don't run: a plausible wrong answer, partial credit for doing nothing, reworded
correct answers, and repeat-scoring. It also runs every check on every environment and
publishes the results, whether or not the author wrote a `validate()` hook.

## How to reproduce

```
uv run churro check-taskset <taskset-id> --limit 5 --json results/<env>.json
uv run churro scoreboard results/*.json --out SCOREBOARD.md
```

## Before publishing: checklist

- [ ] Install verifiers v1 and rerun all four named environments
- [ ] For each, record whether the finding still holds on v1
- [ ] Get details for kyleavery/capa
- [ ] Drop iso8601-recurrence from the summary if it was a version mismatch
- [ ] Open an issue on each environment's repo before posting, and link it
- [ ] Have both authors read this end to end
