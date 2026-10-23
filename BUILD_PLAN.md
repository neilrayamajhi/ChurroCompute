# Churro Check — Build Plan

_Written 2026-10-23, revised the same night after reading verifiers' and Harbor's source,
and again on Oct 23 afternoon with the decided plan. Branch: `feat/churro-check`._

## Decided (Oct 23)

Churro continues as a **research project with an income side track**, aiming at impact,
prestige and speed. Context doc for collaborators: "Churro: Where It Stands and What's Next".

### Goals ranked by expected value

Chance (our estimate, assuming the Oct 31 recheck passes) x worth (impact + prestige + speed, 1-5 each).

| Rank | Outcome | Chance | Worth /15 | EV |
|---|---|---|---|---|
| 1 | Public audit + fixes accepted by environment authors | ~70% | 12 | 8.4 |
| 2 | arXiv preprint | ~85% | 9 | 7.7 |
| 3 | Code merged into Prime's verifiers (`vf-validate` checks) | ~35% | 13 | 4.6 |
| 4 | ICLR 2027 workshop acceptance | ~35% | 10 | 3.5 |
| 5 | First $500 income | ~40% | 7 | 2.8 |
| 6 | Internship or job offer | ~20% | 8 | 1.6 |
| 7 | Startup with recurring revenue | ~7% | 8 | 0.6 |
| 8 | VC funding | ~2% | 9 | 0.2 |

### Timeline

| Weeks | Dates | Main track | Income side track (~2 h/week) |
|---|---|---|---|
| 1 | Oct 24-31 | Recheck (`RUN_RECHECK.bat`) -> go/stop; open the verifiers proposal | Ask in Prime's Discord whether bounties are open |
| 2-4 | Nov 1-21 | Publish the audit; file issues on broken environments | - |
| 3-6 | Nov 8-Dec 5 | Send the verifiers code if Prime agrees | Fix broken environments for bounties |
| 4-8 | Nov 15-Dec 19 | - | Apply to 5 contractor listings; email 5 vendors with the audit link |
| 6-12 | Dec 1-Jan 15 | arXiv paper | Target: first $500 by Dec 31 |
| - | ~Feb 1, 2027 | ICLR 2027 workshop submission (workshops announced Nov 29) | - |

### Checkpoints

- **Oct 31:** fewer than 3 real broken graders on the latest classic verifiers (0.3.1) -> stop.
- **Dec 5:** no outside response (no fixes accepted, no reply from Prime) -> finish the paper and stop.
- **Jan 15:** consider a startup only if someone has paid twice.

### Finding from Oct 23: the Hub is split across two verifiers stacks

verifiers 0.3.1 (Aug 24, 2026) is the last release with the classic `load_environment()` API;
0.4.0 (Oct 12, 2026) ships only `verifiers.v1`. Most community Hub environments use the classic
API, so they are checked under 0.3.1 (`tools/recheck.py`), and v1 tasksets go through
`churro check-taskset`. How many Hub environments can't run on current verifiers is itself a
number worth reporting.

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
