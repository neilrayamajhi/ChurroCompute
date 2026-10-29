# DRAFT: Do RL environments on Prime's Hub grade correctly?

> **Do not publish yet.** Numbers are final (verifiers 0.3.1, Oct 28, 2026). Still to do:
> file an issue on each broken environment and link it, and have both authors read this
> end to end. Checklist at the bottom.

## Summary

We gave the graders of 60 environments on Prime Intellect's Environments Hub answers whose
correct score we already knew: the reference answer, a blank answer, the reference answer
of a different task (a plausible wrong answer), and the reference reworded (`Answer: X`).
A working grader scores the reference highest. Of the 36 we could check, **3 can't tell
a right answer from a wrong one**:

- **`liuliu/regex-craft`**: a correct regex and the word `hello` both score 0.5. The grader never tests the regex.
- **`maziyar/OpenMed_ICD10`**: correct and wrong diagnosis codes both score 0.2. The accuracy check, 80% of the reward, always returns 0.
- **`shashwat23/ifbench`**: a reply that breaks the instruction scores as high as, or higher than, one that follows it. The grader measures length and layout, not the instruction.

A model trained on any of these learns something other than the task, and the training
curves still look normal. Each fix is small. None of these checks needs a GPU or a model.

## Why this matters

In RL training, the grader's score is the only feedback a model gets. A grader that pays
for wrong answers teaches wrong answers. A grader that punishes correct but reworded
answers teaches formatting instead of the skill. Both kinds of bug produce believable
training numbers: on fingpt-sentiment, pass rates fell as models got bigger, because bigger
models write "Answer: neutral".

## What we checked

60 classic verifiers environments from the Hub (the most-starred listing plus our September
scan), 5 tasks each, on verifiers 0.3.1, the newest release in the line they're built for.
Each environment was installed in a fresh virtual environment. Six whose math grader can't
run on Windows were checked on Linux.

| Result | Environments |
|---|---|
| **Can't tell right from wrong** | **3** |
| Grades correctly, but rejects correct answers worded differently | 7 |
| Grades correctly | 26 |
| Written for an older verifiers (version mismatch, not a grading bug) | 3 |
| Couldn't be checked | 21 |

Why 21 couldn't be checked:

| Reason | Count |
|---|---|
| The answer key isn't a literal answer (instruction-following, open-ended, puzzle tasks) | 9 |
| Failed to load under verifiers 0.3.1 | 8 |
| No reference answer to test with | 2 |
| Package failed to install | 1 |
| Check took longer than 15 minutes | 1 |

The 7 format-strict graders reject between 60% and 100% of correctly reworded answers:
`ibra-niang/low-resource-translation`, `metavind/mini-sudoku`,
`sgzsh269/fingpt-sentiment` and `wambosec/mnist-adversarial` (100%), `kunumi/GoodSirMath8k`
(80%), and `kunumi/mbti` and `primeintellect/lisanbench` (60%). Some authors may intend
strict formatting. We list them because strict formatting changes what a model learns.

## Findings in detail

All three environments declare an open-ended verifiers requirement (`verifiers`,
`verifiers>=0.1.2`, `verifiers>=0.1.2.post1`), so 0.3.1 is a version they claim to support.
None of the three main bugs comes from the verifiers version. Each still holds when the
reply is passed as plain dict messages, as older verifiers releases do. With dict
messages, OpenMed_ICD10 can match a second or later code in the box, but never the first,
so single-code tasks still score 0 accuracy.

### regex-craft (`liuliu/regex-craft` 0.1.0)

| Submitted regex | Score as shipped | Score with the fix |
|---|---|---|
| `[a-z]+\d{3}` (the reference) | 0.5 | 1.0 |
| `hello` (wrong) | 0.5 | 0.33 |

Cause: all three reward functions read the task's details from `info`, but the dataset
stores them as top-level columns, so `info` is empty. Every task is treated as "write any
regex", and any valid regex gets 0.5 without being tested. Fix: put `task_type`,
`test_strings` and `expected_matches` in an `info` dict on each row. (Fixed scores
measured in September on verifiers 0.3.0. The as-shipped scores are the same on 0.3.1.)

### OpenMed_ICD10 (`maziyar/OpenMed_ICD10` 0.1.5)

The task: read a clinical note and give the ICD-10-CM codes in `\boxed{...}`. The reward is
80% code accuracy, 15% reasoning and 5% format.

| Answer, on 5 tasks | Accuracy as shipped | Total as shipped | Total with the fix |
|---|---|---|---|
| The correct code (e.g. `\boxed{D13.4}`) | 0.0 | 0.2 | **1.0** |
| A wrong code (`\boxed{Z99.89}`) | 0.0 | 0.2 | 0.2 |

Cause: `_evaluate_accuracy` treats its `completion` argument as the extracted codes, but
verifiers passes the whole chat reply. The function turns the message list into text, for
example `[AssistantMessage(role='assistant', content='\\boxed{D13.4}', ...)]`, splits it on
commas and compares the pieces to the answer, so the first code is never matched. The
parser that would extract the boxed codes is created but never used for accuracy. Fix, one
line:

```python
def _evaluate_accuracy(completion, answer, parser, **kwargs):
    completion = parser.parse_answer(completion)
    ...
```

### ifbench (`shashwat23/ifbench` 0.1.1)

The task: answer a prompt while following a verifiable instruction, for example "Include
exactly 2 numbers in the response."

| Reply | Follows the instruction? | Score (0.3.1) | Score (dict messages) |
|---|---|---|---|
| Two paragraphs with exactly 2 numbers | yes | 0.61 | 0.73 |
| The same text with 7 numbers | no | 0.61 | 0.73 |
| A longer reply with no numbers | no | **0.70** | **0.82** |

Cause: the reward should check the instruction's parameters (`constraint_params`), but the
wrapper looks for them on `answer` (a string holding the constraint's name) or on
`completion` (a message list), and finds them on neither. So every check falls back to word
count. The other 40% of the reward is length, paragraph breaks, a capital first letter and
a final full stop. Fix: store each row's instruction parameters in `info` and check them
with IFBench's own instruction checkers, as the original benchmark does.

A second, smaller bug only shows on 0.3.1: the text extractor handles dict messages only,
so it scores the printed message object (`role='assistant' content='' ...`) instead of the
reply. An empty reply then earns 0.445 on the task above (0 with dict messages).

Our automated check only warned on ifbench (an empty reply earned 0.325 against 0.34 on the
first task), because its answer key is a constraint name rather than a response. We
confirmed the main bug by reading the grader and scoring the replies above by hand.

## Also worth knowing

- **9 of 60 environments failed to install or load** under verifiers 0.3.1: missing
  dataset splits, broken packaging, a git clone that fails when its folder already exists,
  a private dataset, a git-URL dependency. That's separate from grading bugs, but it's
  another way an environment silently doesn't train what it says.
- **3 are built for an older verifiers.** `amitprakash2005/sad` and
  `medarc/mmlu-pro-health` need verifiers below 0.3. `joeljose/iso8601-recurrence`'s grader
  only reads dict-shaped messages, so under 0.3.1 it scores every answer 0, including the
  reference. That's a version mismatch, not a bug in its logic.

## What we are not claiming

- A grader that passes these checks is not proven correct. We test a handful of answers on
  5 tasks per environment.
- "Couldn't be checked" is not "broken". It means we had no literal answer to test with, or
  the environment didn't run.
- We checked one verifiers release, 0.3.1. An environment that fails to load on it may
  work on another.

## Related tools

verifiers ships `vf-validate` (since June 2026), which checks a reference answer when the
author implements a `validate()` hook, and flags tasks that score 1.0 with no work done.
Harbor ships `oracle` and `nop` agents for the same idea on coding tasks. Churro adds checks
those tools don't run: a plausible wrong answer, partial credit for doing nothing, reworded
correct answers, and repeat scoring. It runs every check on every environment and publishes
the results, whether or not the author wrote a `validate()` hook. None of the three broken
environments above implements `validate()`.

## How to reproduce

```
uv run --no-project --python 3.12 --with-editable . python tools/recheck.py
uv run churro breakdown results/*.json
```

Per-environment results and logs: `results/<owner>__<env>.json`, `results/logs/`, and
`results/linux/` for the six checked on Linux.

## Before publishing: checklist

- [x] Rerun every named environment on the current classic verifiers (0.3.1)
- [x] Record whether each finding still holds (all three do; iso8601 moved to version mismatches)
- [x] kyleavery/capa: grades correctly on 0.3.1 (a blank reply earns 0.0625); dropped from the findings
- [ ] Open an issue on each broken environment, with the fix, and link it here
- [ ] Have both authors read this end to end
