<!-- DRAFT: numbers filled from the Oct 28 recheck. Still to do: replace [link] once the
Churro repo is public, and file the per-environment issues first. -->

# vf-validate: flag graders that score a wrong answer as well as the right one

**Repo:** PrimeIntellect-ai/verifiers · **Type:** feature proposal (happy to send the PR)

## Summary

`vf-validate` already catches two big problems: a reference answer that doesn't pass (gold)
and a task that scores 1.0 with no work done (noop). We audited 60 environments on the
Environments Hub (verifiers 0.3.1) and found 3 graders that can't separate right from
wrong. None implements `validate()`, and the noop check as written passes all three. We'd
like to propose two small additions.

## What slips through today

1. **A wrong answer scores as much as the right one.** On `liuliu/regex-craft` 0.1.0, the
   reference regex `[a-z]+\d{3}` and the word `hello` both score 0.5, because the task details
   the grader needs aren't in the row's `info`, so it never tests the regex. The noop check
   can't catch this unless the empty reply happens to reach 1.0. On
   `maziyar/OpenMed_ICD10` 0.1.5, the correct code and a wrong one both total 0.2, because
   `_evaluate_accuracy` (80% of the reward) gets the raw message list instead of the parsed
   `\boxed{}` codes, so accuracy is always 0.
2. **Partial credit for doing nothing.** Noop only fails at `reward >= 1.0`. A grader paying
   0.5 for any reply passes it. On `shashwat23/ifbench` 0.1.1, a blank reply earns 0.325
   against 0.34 for a reference, and the grader turns out to score length, not the
   instruction: on "include exactly 2 numbers", a longer reply with none scores 0.70, above
   a compliant one at 0.61.
3. (Note, not a proposal) **Format-strict graders.** On `sgzsh269/fingpt-sentiment` 0.1.1,
   `Answer: neutral` (correct) scores 0 while `positive` (wrong) scores 0.1. This may be
   intended exact-format grading, but it rewards wording over correctness in training.

Across the 60 environments, the wrong-answer probe alone flagged 2 (regex-craft and
OpenMed_ICD10). The third, ifbench, showed up as partial credit for a blank reply, the
warning proposed in (2). 7 more graders reject 60-100% of correct answers worded
differently (e.g. `Answer: X`).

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
