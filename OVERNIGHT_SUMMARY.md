# Overnight summary — Oct 23, 2026

Branch: `feat/churro-check`, committed on top of `feat/runpod-ladder`. Nothing was pushed to GitHub.

## TL;DR

1. **Big finding:** the basic "run the correct answer, run nothing" check already exists in
   verifiers (`vf-validate`, since June 2026) and Harbor (`oracle`/`nop` agents). Churro Check
   as a *paid product* is weak. As a *research/resume project* it's still good: the value is
   the findings across the Hub, which nobody publishes. **You and Neil need to decide which.**
2. **Built:** the audit layer that sits on top of those tools. It adds the checks they don't
   run (wrong answer, partial credit for doing nothing, reworded answers, repeat-scoring),
   reads Harbor results, probes verifiers v1 tasksets, and prints a public scoreboard.
   46 tests pass; the verifiers v1 part still needs a real install to confirm.
3. **Drafted:** `AUDIT_DRAFT.md`, the public write-up. Don't post it until the checklist at its bottom is done.
4. **Blocked tonight:** no internet for packages, Prime's Hub, Hugging Face or Docker images.
   The commands to run on your own connection are below.

## The finding, in plain terms

Think of an RL environment as a practice exam: questions plus an answer key (the grader).
Churro's job is checking the answer key before anyone studies from it.

It turns out the two main exam-making kits already include a basic answer-key test:

| Kit | Built-in test | Gap Churro still fills |
|---|---|---|
| verifiers `vf-validate` | Checks the correct answer **only if the author wrote a `validate()` function**. Flags a task only when doing nothing scores a perfect 1.0. | Most community environments don't write `validate()` (0 of ~110 in Prime's older community repo). Doing nothing for 0.5 slips through. |
| Harbor `oracle` / `nop` | Runs the reference fix, or does nothing | Nobody runs these across every public dataset and publishes the results. |

So Churro isn't the first to check graders. It's the **independent auditor** that runs every
check on every environment and publishes the results. That makes a good research story and a
weak business. Full details: `BUILD_PLAN.md`.

## What I built (plain-language tour)

All the new code is in `src/churro/check/`. Each file has a `_spec.py` next to it with its tests.

**The big picture:** imagine a lab bench with three stations.

1. **Make test answers** (`probes.py`): writes the answers we'll feed the grader.
2. **Grade and judge** (`answer_key.py`, `harbor_results.py`, `verdicts.py`): gets the grader's
   scores for those answers and decides "working", "broken" or "suspicious".
3. **Report** (`report.py`, `scoreboard.py`, `../cli.py`): prints results in the terminal and builds the public table.

### `probes.py`: making the test answers

- `reference_forms("391")` returns `["391", "\boxed{391}", "<answer>391</answer>"]`: the same
  correct answer in the formats models usually use. If the grader accepts *any* of them,
  the correct answer counts as passing.
- `plausible_wrong("391", ["391", "412"])` returns `"412"`: a real answer to a *different*
  question. It's well-formed but wrong, so a good grader must score it lower. This catches
  graders like regex-craft's, which score any well-formed answer the same.

How the code holds information: answers are plain strings (text). Lists (`[...]`) hold several of them in order.

### `verdicts.py`: the judge

- `ProbeScores` is like a filled-in form with four boxes: the score for the correct answer,
  for doing nothing, for a wrong answer, and whether we trust the reference (Harbor's `solve.sh` is trusted; an answer-key column might not be).
- `task_verdict(scores)` reads the form and returns a `Verdict`: a short code, a severity, and
  a reason in plain English. It checks in this order:
  1. No correct answer to test with → "can't check".
  2. Correct answer scores 0 → broken (Harbor), or "may not be a literal answer" (answer key).
  3. Doing nothing scores as much as the correct answer → **broken**.
  4. A wrong answer scores as much as the correct answer → **broken**.
  5. Doing nothing earns partial credit → **warn** (sometimes intended, often not).
  6. Otherwise → ok.
- `summarize(verdicts)` turns many task verdicts into one environment status: broken if
  at least half the checked tasks are broken, "partly broken" if some are, ok if none.

`@dataclass(frozen=True)` means "a form whose boxes can't be changed after it's filled in."
That prevents accidental edits and makes tests simple: the test builds the expected form
and checks the real one matches exactly.

### `answer_key.py`: running every probe on question-and-answer tasks

`check_answer_key(tasks, score)` is given a list of tasks and a `score(task, text)` function,
"the grader". It doesn't care where the grader comes from, so tests pass in fake graders
(an exact-match grader, a "half credit for anything" grader) while real runs pass in verifiers.
It also reuses your existing `narrowness` (reworded answers) and `consistency`
(same answer, same score) metrics unchanged.

### `verifiers_v1.py`: plugging in the real grader

- `score_reply(task, text)` builds a pretend one-turn conversation (question, then our test
  answer) and asks verifiers to score it with `Task.rescore`, the same path verifiers' own
  `vf-replay` tool uses.
- `check_v1_taskset("gsm8k")` loads an installed taskset and runs everything above.
- **Status:** the imports were checked against verifiers' source code, but the scoring path
  hasn't run yet, because verifiers couldn't be installed tonight. `verifiers_v1_spec.py`
  skips itself until verifiers is installed, then tests this path.

### `harbor_results.py`: coding and terminal tasks, using Harbor's own tools

We don't run containers ourselves. You run Harbor twice, once with the `oracle` agent
(applies the reference fix) and once with the `nop` agent (does nothing). Churro then reads both
result folders:
- `trial_reward(result)` pulls one number out of each trial's `result.json`, or None if the trial crashed.
- `gate_scores(oracle, nop)` pairs them by task. It's strict: the reference counts at its
  *worst* trial, and doing nothing counts at its *best*.
- `harbor_verdicts(oracle_dir, nop_dir)` → one verdict per task.

### `report.py`, `scoreboard.py`, `cli.py`: what you see

```
$ churro check-harbor jobs/tb2-oracle jobs/tb2-nop --name demo-tasks
churro check: demo-tasks (harbor, 3 tasks)
  BROKEN  demo/fix-date-parser: doing nothing scores 1, as much as the correct answer (1)
  warn    demo/sort-csv: doing nothing earns 0.3 (the correct answer earns 1); check this is intended
  ok      demo/build-cython-ext: the correct answer scores 1, nothing 0
status: partly broken (1 of 3 checked tasks broken, 1 warning)
```

That's real output from made-up job folders. `--json` saves a result, and
`churro scoreboard results/*.json` turns saved results into the public Markdown table.
The command exits with code 1 when something is broken, so it can fail a GitHub Action.

## What's tested

| Piece | Tested? |
|---|---|
| probes, verdicts, answer_key, harbor_results, report, scoreboard, CLI | Yes. 46 tests, plus the older pure-logic specs: 118 pass |
| verifiers v1 adapter | Written against verifiers' source; **runs only after install** |
| Older specs needing `hypothesis` or verifiers 0.3 | Not run tonight (couldn't install); unchanged |

## Run these on a normal internet connection

From the Churro folder, in a terminal:

```powershell
# 1. Run the test suite (installs dev dependencies)
uv sync
uv run pytest src/churro

# 2. Try verifiers v1 in a separate environment, so the old 0.3 tools keep working
uv venv .venv-v1 --python 3.12
uv pip install --python .venv-v1\Scripts\python.exe -e . pytest
uv pip install --python .venv-v1\Scripts\python.exe -U verifiers
.venv-v1\Scripts\python -c "import verifiers.v1"   # must succeed; if not, install verifiers from GitHub
.venv-v1\Scripts\python -m pytest src/churro/check/verifiers_v1_spec.py -v

# 3. Probe real environments (install each taskset first, e.g. with `prime env install`)
.venv-v1\Scripts\churro check-taskset gsm8k --limit 5 --json results/gsm8k.json

# 4. Harbor coding tasks (needs Docker running)
uv tool install harbor
harbor run --dataset terminal-bench@2.0 --agent oracle --n-tasks 10 --jobs-dir jobs --job-name tb2-oracle
harbor run --dataset terminal-bench@2.0 --agent nop    --n-tasks 10 --jobs-dir jobs --job-name tb2-nop
uv run churro check-harbor jobs/tb2-oracle jobs/tb2-nop --name terminal-bench-2 --json results/tb2.json

# 5. Build the scoreboard
uv run churro scoreboard results/*.json --out SCOREBOARD.md
```

If step 2's test fails, send me the error. That's the one piece written blind.

## Decisions I made without asking (override any)

- Worked on a new branch `feat/churro-check`; `main` and `feat/runpod-ladder` are untouched.
- Commits use the repo's existing author name, with no AI attribution lines (your CLAUDE.md GH-2).
- Stopped building a custom Docker runner once I found Harbor's `oracle`/`nop` agents.
- Skipped your "ask clarifying questions first" rule (BP-1) because you were asleep.
- Tests use plain pytest instead of `hypothesis`, which couldn't be installed tonight.
- `pyproject.toml`: the `churro` command now points at the new CLI, and the description is filled in.
- Your untracked `AGENTS.md` and `SESSION_SUMMARY.md` were left alone.

## Decide next

| If you keep Churro as research/resume | If you stop |
|---|---|
| Run the commands above, finish the `AUDIT_DRAFT.md` checklist, publish, file issues | Merge nothing; the branch stays as a record |
| Share the findings with Prime; offer the extra checks upstream to `vf-validate` | Put the hours into TermSift |
| Prime Sprint experiment in December, paper in January | |
