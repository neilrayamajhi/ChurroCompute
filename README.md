# Churro

**Can this RL environment's grader tell a right answer from a wrong one?**

In reinforcement learning, a model only learns from the score its environment's grader
gives it. A grader that pays for wrong answers teaches wrong answers. A grader that
rejects correct but reworded answers teaches formatting instead of the skill. Churro
checks graders before anyone trains on them, and publishes what it finds.

It feeds each grader answers whose correct score is already known:

| Check | A working grader should |
|---|---|
| The correct answer (or the reference fix, for coding tasks) | score it high |
| A blank answer, or doing nothing | score it 0 |
| A plausible wrong answer (a real answer to a different task) | score it below the correct one |
| The correct answer reworded ("Answer: 42") | score it like "42" |
| The same answer several times | give the same score every time |

No GPU or AI model is needed; each environment takes seconds to minutes.

Churro builds on [verifiers](https://github.com/PrimeIntellect-ai/verifiers) (whose
`vf-validate` runs a gold check and a do-nothing check when an author writes one) and on
[Harbor](https://github.com/harbor-framework/harbor) (whose `oracle` and `nop` agents run the
reference fix and nothing). Churro adds the wrong-answer, partial-credit, rewording and
repeat checks, runs them on every public environment it can, and publishes the results.

## Usage

```bash
# Every classic environment on Prime's Hub (Windows: double-click RUN_RECHECK.bat)
uv run --no-project --python 3.12 --with-editable . python tools/recheck.py

# A verifiers v1 taskset
uv run churro check-taskset gsm8k --json results/gsm8k.json

# Harbor coding/terminal tasks: run Harbor's oracle and nop agents, then
uv run churro check-harbor jobs/oracle jobs/nop --name terminal-bench-2 --json results/tb2.json

# Combine saved results into the public table
uv run churro scoreboard results/*.json --out results/SCOREBOARD.md
```

## Status

Early research. Findings so far are in `FINDINGS.md`; the public write-up in progress is
`AUDIT_DRAFT.md`. The plan is in `BUILD_PLAN.md`.

## Credits

Yahdel Samson and Neil Rayamajhi. Neil came up with the original idea and did the early setup.
Built on verifiers and Harbor; BenchJack's flaw taxonomy informs planned deeper checks.
