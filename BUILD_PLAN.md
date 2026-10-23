# Churro Check — Build Plan

_Written 2026-10-23. Branch: `feat/churro-check` (from `feat/runpod-ladder`)._

## What we're building

**Churro Check**: one command that tells you whether an RL environment's grading works,
before anyone spends money training on it. It feeds the grader answers whose correct
score we already know, then checks the grader scored them right.

```
churro check <harbor-task-folder>      # coding / terminal tasks (Harbor format)
churro check --taskset <id>            # question-and-answer tasks (verifiers v1)
```

Who it's for:

1. **Environment authors**: check before publishing (CLI / GitHub Action).
2. **Environment vendors**: paid private audits before delivering tasks to a lab.
3. **Everyone**: a public scoreboard of every environment on Prime's Hub.

## Important discovery (Oct 23): verifiers already has part of this

verifiers v1 shipped `vf-validate` on **2026-06-12**. It runs two checks per task without an AI model:

| vf-validate check | What it does | Gap Churro fills |
|---|---|---|
| `--only-gold` | Runs the task's `validate()` hook, if the author wrote one | Default `validate()` returns `None` ("unchecked"). **Harbor tasks don't implement it**, and only 1 of the 19 example environments in the verifiers repo does (gsm8k). Churro builds the gold check automatically: run `solution/solve.sh` for Harbor tasks, or use the answer key for Q&A tasks. |
| `--only-noop` | Scores the untouched task; flags it only if reward reaches **1.0** | Partial credit for doing nothing passes. regex-craft-style graders (0.5 for anything) slip through. Churro flags any no-op score that is not clearly below the gold score. |
| _(none)_ | — | **Wrong-answer check**: a plausible wrong answer (another task's answer) must score below the right one. |
| _(none)_ | — | **Phrasing check**: "Answer: 42" must score like "42" (existing `narrowness` metric). |
| _(none)_ | — | **Consistency check**: same answer, same score every time (existing `consistency` metric). |
| _(none)_ | — | **Hub-wide results, published**: nobody publishes these checks across the whole Hub. |

**What this means for positioning:** Churro is not "the first grader check." It's the
independent audit layer on top of the tools authors already have. It runs every check on
every environment whether or not the author wrote a `validate()` hook, and publishes the
results. Where a task *does* implement `validate()`, Churro should call it rather than
re-implement it.

**Honest risk:** Prime can extend `vf-validate` themselves. Our edge is coverage,
the extra checks, public results, and speed. Getting Prime to adopt or link Churro counts as a win.

## Architecture

```
src/churro/check/
├── verdicts.py      pure: probe scores -> verdict + reason (no I/O, fully tested)
├── probes.py        pure: build test answers from an answer key (reference forms,
│                    phrasings, plausible-wrong, blank)
├── harbor.py        discover Harbor task folders; read task.toml; static checks
├── gate.py          the two-sided gate: run reference fix -> score; fresh box,
│                    run nothing -> score; verdict + evidence
├── runtime.py       how a task "box" runs: DockerRuntime (docker CLI) and a
│                    FakeRuntime for tests
├── verifiers_v1.py  thin adapter: load a v1 taskset, score a text reply
└── report.py        human-readable + JSON report
src/churro/cli.py    `churro check ...`
```

Rule: everything that decides a verdict is a pure function with tests. Anything that
touches Docker, the network, or verifiers lives in a thin adapter.

## Overnight scope (Oct 23)

Network limits tonight: no PyPI, Prime Hub, Hugging Face, or Docker Hub from either
machine. So tonight is code + tests + one real static audit; the live runs come after.

- [ ] `BUILD_PLAN.md` (this file)
- [ ] Pure verdict + probe logic, with tests
- [ ] Harbor task discovery + static checks, with tests
- [ ] Two-sided gate with a Docker runtime and a fake runtime for tests
- [ ] verifiers v1 adapter (written against v1 source; **untested until verifiers can be installed**)
- [ ] `churro check` CLI
- [ ] Static audit of the 89 Terminal-Bench 2 tasks (real data from GitHub)
- [ ] `OVERNIGHT_SUMMARY.md`: what was built, plain-language walkthrough, commands to run

## Needs internet (run on a normal connection)

1. `uv sync` with verifiers v1 (`verifiers>=1.0`) on Python 3.12+.
2. Run the v1 adapter on 3 known environments (gsm8k, regex-craft, fingpt-sentiment) and
   confirm the verdicts match `FINDINGS.md`.
3. Rescan the Hub's single-turn environments.
4. Run the gate on a handful of Terminal-Bench 2 tasks with Docker (images are on Docker Hub).

## Milestones

| By | Milestone |
|---|---|
| Nov 15 | v1 migration verified, Hub rescan, public audit + scoreboard published |
| Nov 30 | Issues filed on broken environments; 10 vendor emails; repo in a `churro` GitHub org |
| Dec | Prime Sprint: train on a broken grader vs. the fixed grader, show the difference |
| Jan | arXiv write-up; ask Prime to link Churro results |

## Decisions made overnight without asking (override any of them)

- New branch `feat/churro-check` instead of committing to `feat/runpod-ladder` or `main`.
- Commits are authored as the repo's existing identity, with no AI attribution lines (per `CLAUDE.md` GH-2).
- New code goes in `src/churro/check/`; the old metrics stay untouched.
- Tests use plain pytest parametrization, because `hypothesis` can't be installed tonight.
