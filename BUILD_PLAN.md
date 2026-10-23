# Churro Check — Build Plan

_Written 2026-10-23, revised the same night after reading verifiers' and Harbor's source.
Branch: `feat/churro-check` (from `feat/runpod-ladder`)._

## What we're building

**Churro Check** answers one question about an RL environment: can its grader tell a right
answer from a wrong one? It feeds the grader answers whose correct score we already know,
then checks the grader scored them right.

It is **a thin audit layer on top of tools that already exist**, not a replacement for them.

## Correction: the core check already exists in the standard tools

Earlier research (blog posts only) said neither verifiers nor Harbor had a built-in grader
check. **That was wrong.** Reading their source on Oct 23:

| Tool | Built-in check | Since |
|---|---|---|
| verifiers `vf-validate --only-gold` | Runs the task's `validate()` hook (a reference-answer check) **if the author wrote one** | 2026-06-12 |
| verifiers `vf-validate --only-noop` | Scores the untouched task; flags it only if reward reaches **1.0** | 2026-06-12 |
| Harbor `oracle` agent | Runs `solution/solve.sh`, so the reference fix should score 1 | Harbor |
| Harbor `nop` agent | Does nothing, so the task should score 0 | Harbor |
| `harbor lint` | Static rules, including test files leaking into the agent's image | Harbor |
| `harbor check` | An AI agent reviews task quality against a rubric | Harbor |

Coverage in Prime's own catalog (counted from GitHub, Oct 23):

- `PrimeIntellect-ai/prime-envs` (the new production catalog): **18 files implement `validate()`**, mostly the SWE tasksets (r2e_gym, swebench_pro, multiswe, etc.). 22 environments are Harbor-based; verifiers' `HarborTask` does not implement `validate()`, but Harbor's own `oracle` agent covers that.
- `PrimeIntellect-ai/prime-environments` (the older community-style repo): **0 of ~110 packages implement `validate()`.**

## What is still not covered (Churro's real niche)

1. **Community Hub environments.** Most single-turn environments on the Hub have no gold check, so `vf-validate` reports them "unchecked." Churro builds the check automatically from the answer key.
2. **Checks the tools don't run:**
   - *Wrong answer:* a plausible wrong answer (another task's answer) must score below the right one. Neither tool tests this.
   - *Partial credit for doing nothing:* `vf-validate` passes any no-op score below 1.0. A grader that gives 0.5 for anything (regex-craft) slips through.
   - *Phrasing:* "Answer: 42" must score like "42" (existing `narrowness` metric).
   - *Consistency:* the same answer gets the same score every time (existing `consistency` metric).
3. **Published results across the whole Hub.** These are author-side tools. Nobody publishes their results across all public environments.

## What this means for the goals

| Goal | Verdict | Why |
|---|---|---|
| VC startup / paid product | **Weak** | The core check is free in verifiers and Harbor. Vendors can run it themselves. |
| Paid audits | **Weak to modest** | Only as expert review and independence, which is consulting rather than software. |
| Research / resume | **Still good** | The value is the findings: "N community environments audited, X% have broken graders." That's new and publishable regardless of who owns the tooling. |

Decision for the owners (not made overnight): continue as a research/resume project, or stop.

## Architecture (revised: reuse first)

```
src/churro/check/
├── verdicts.py      pure: probe scores -> verdict + reason (the extra checks live here)
├── probes.py        pure: build test answers from an answer key
│                    (reference forms, phrasings, plausible-wrong, blank)
├── harbor_results.py  read the job folders from `harbor run --agent oracle` and
│                      `--agent nop`, pair them by task, apply Churro verdicts
├── verifiers_v1.py  thin adapter: load a v1 taskset, score a text reply offline
│                    (Task.rescore on a synthetic trace)
└── scoreboard.py    pure: many results -> one Markdown/JSON scoreboard
src/churro/cli.py    `churro ...` entry point
```

We do **not** build our own Docker runner: Harbor already runs the reference fix and the no-op.

## Overnight scope (Oct 23)

Network limits tonight: no PyPI, Prime Hub, Hugging Face, or Docker Hub from either
machine. So tonight is code + tests + the write-up draft; live runs come later.

- [x] `BUILD_PLAN.md` (this file)
- [x] Pure verdict + probe logic, with tests
- [x] Harbor results reader + verdicts, with fixture tests
- [x] verifiers v1 adapter (written against v1 source; **scoring path untested until verifiers can be installed**)
- [x] Scoreboard builder
- [x] `churro` CLI
- [x] `AUDIT_DRAFT.md`: the public audit write-up, from existing findings
- [x] `OVERNIGHT_SUMMARY.md`: what was built, plain-language walkthrough, commands to run

## Needs internet (run on a normal connection)

1. Install verifiers v1 on Python 3.12+ and run the adapter on gsm8k, regex-craft and
   fingpt-sentiment. Confirm the verdicts match `FINDINGS.md`.
2. Rescan the Hub's single-turn environments, then rebuild the scoreboard.
3. For Harbor datasets: `harbor run --agent oracle ...` and `harbor run --agent nop ...`,
   then `churro harbor-verdicts <oracle-job> <nop-job>`.

## Milestones (if continuing)

| By | Milestone |
|---|---|
| Nov 15 | v1 adapter verified, Hub rescan, audit + scoreboard published |
| Nov 30 | Issues filed on broken environments; findings shared with Prime |
| Dec | Prime Sprint: train on a broken grader vs. the fixed grader, show the difference |
| Jan | arXiv write-up |

## Decisions made overnight without asking (override any of them)

- New branch `feat/churro-check` instead of committing to `feat/runpod-ladder` or `main`.
- Commits are authored as the repo's existing identity, with no AI attribution lines (per `CLAUDE.md` GH-2).
- Stopped building a custom Docker gate once Harbor's `oracle`/`nop` agents turned up.
- New code goes in `src/churro/check/`; the old metrics stay untouched.
- Tests use plain pytest parametrization, because `hypothesis` can't be installed tonight.
