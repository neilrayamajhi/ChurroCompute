<!-- DRAFT: post after the Oct 31 recheck. Replace every [bracket] with real numbers. -->

# vf-validate: flag graders that score a wrong answer as well as the right one

**Repo:** PrimeIntellect-ai/verifiers · **Type:** feature proposal (happy to send the PR)

## Summary

`vf-validate` already catches two big problems: a reference answer that doesn't pass (gold)
and a task that scores 1.0 with no work done (noop). We audited [N] environments on the
Environments Hub and found graders that pass both checks but still can't separate right
from wrong. We'd like to propose two small additions.

## What slips through today

1. **A wrong answer scores as much as the right one.** On `liuliu/regex-craft` 0.1.0, the
   reference regex `[a-z]+\d{3}` and the word `hello` both score 0.5, because the task details
   the grader needs aren't in the row's `info`, so it never tests the regex. The noop check
   can't catch this unless the empty reply happens to reach 1.0.
2. **Partial credit for doing nothing.** Noop only fails at `reward >= 1.0`. A grader paying
   0.5 for any reply passes it.
3. (Note, not a proposal) **Format-strict graders.** On `sgzsh269/fingpt-sentiment` 0.1.1,
   `Answer: neutral` (correct) scores 0 while `positive` (wrong) scores 0.1. This may be
   intended exact-format grading, but it rewards wording over correctness in training.

[Recheck results: X of N environments flagged, Y by the wrong-answer probe alone.]

## Proposal

1. **`--only-wrong` (and part of the default run):** score each task with a plausible wrong
   answer, the reference answer of a *different* task in the same taskset, and flag the task
   when `wrong >= gold`. For text-answer tasksets this needs no author code: build a one-turn
   trace whose reply is the other task's answer and call `Task.rescore`, the same path
   `vf-replay` uses.
2. **Relative noop threshold:** flag noop when `noop >= gold` (not only `>= 1.0`), and report
   any `noop > 0` as a warning instead of a pass.

Both reuse existing machinery (`rescore`, the validate result rows) and add no dependencies.

## Prior art and context

- Scale's SWE-Bench Pro V2 requires a two-sided gate per task: the reference passes and an empty patch fails.
- Our open-source checker, Churro ([link]), runs these probes across Hub environments; we'd
  rather they live in `vf-validate`, where every author already runs them.

Would you accept a PR along these lines? Glad to adjust the design to fit the validate CLI.
