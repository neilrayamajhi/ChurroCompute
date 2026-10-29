# Accuracy reward is always 0: `_evaluate_accuracy` never parses the `\boxed{}` codes

**Environment:** `maziyar/OpenMed_ICD10` 0.1.5 · **verifiers:** 0.3.1 (package requires `>=0.1.2`)

## What happens

The correct code and a wrong one get the same total reward, so training can't learn the
codes. On 5 eval tasks:

| Reply | `_evaluate_accuracy` | Total reward |
|---|---|---|
| `<think>…</think>\boxed{D13.4}` (the answer) | 0.0 | 0.2 |
| `<think>…</think>\boxed{Z99.89}` (wrong) | 0.0 | 0.2 |

All 5 tasks (`D13.4`, `K50.90`, `T84.623A`, `N99.61`, `M25.531`) behave the same way.

## Why

verifiers passes reward functions the whole reply as a message list. `_evaluate_accuracy`
treats `completion` as the extracted codes, calls `str(completion)` and splits it on
commas. For the reply above, that string is
`[AssistantMessage(role='assistant', content='\\boxed{D13.4}', ...)]`, so no piece ever
equals or prefixes the answer code. The `MaybeThinkParser(extract_fn=extract_boxed_answer)`
built in `load_environment` is never used for accuracy.

## Fix

```python
def _evaluate_accuracy(completion, answer, parser, **kwargs):
    completion = parser.parse_answer(completion)
    completion = str(completion) if completion else ""
    ...  # rest unchanged
```

With that change, the correct code scores 1.0 and the wrong code 0.2 on all 5 tasks.

Found with Churro, an open-source checker for RL graders ([link]). Happy to open a PR.
