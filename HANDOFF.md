# Churro handoff (Oct 28, 2026)

For whoever picks this up next, including Claude in VS Code. Read this first, then
`BUILD_PLAN.md` for the plan and goals.

## What Churro is

Churro checks whether an RL environment's grader can tell a right answer from a wrong
one. It feeds each grader the correct answer, a blank answer, a real answer to a
different task, and the correct answer reworded, then checks the scores make sense. The
goal is a public audit of Prime Intellect's Environments Hub (see `BUILD_PLAN.md`).

## Where things stand

- Branch `feat/churro-check`, 21 commits ahead of `feat/runpod-ladder`, **not pushed**
  (waiting for repo access). This folder is the source of truth.
- **Round 1 recheck** (Oct 24, checker v1), 60 Hub environments. Saved in
  `results/round1/` and `results/BREAKDOWN_round1.md`:

  | Result | Count |
  |---|---|
  | Broken grader | 1 (`liuliu/regex-craft`: a wrong answer scores 0.5, same as the right one) |
  | Grades correctly but rejects reworded correct answers | 4 (incl. `sgzsh269/fingpt-sentiment`) |
  | Grades correctly | 18 |
  | Written for another verifiers version | 3 |
  | Couldn't be checked | 34 |

- **Round 1 undercounts**, so its numbers are not for publishing. Fixed in commit
  `1ff7974` (checker v2):
  1. The wrong-answer probe sent the bare wrong answer, so graders that check format
     first passed it trivially. It's now written in the same format as the right answer.
  2. ThinkParser environments ignore replies without `</think>`; reference answers now
     come after a reasoning block for them.
  3. `math_verify`'s process pool crashes on Windows (WinError 6) and MathRubric turns it
     into a silent 0. Those results are now labelled "can't run on Windows".
  4. Datasets built on demand (`get_eval_dataset()`) are read; time limit 420s -> 900s.
- **Round 2 ran Oct 28** (checker v2, `results/BREAKDOWN.md`): 2 broken, 7 reject reworded
  answers, 21 grade correctly, 3 version mismatches, 27 couldn't be checked.
- **3 broken graders confirmed by hand** with verifiers 0.3.1 (meets the Oct 31 "go" bar):
  1. `liuliu/regex-craft`: any valid regex scores 0.5, right or wrong.
  2. `maziyar/OpenMed_ICD10`: `_evaluate_accuracy` (80% of the reward) gets the raw message
     list instead of the parsed `\boxed{}` codes, so accuracy is always 0. Right and wrong
     codes both total 0.2 on all 5 tasks tested.
  3. `shashwat23/ifbench`: `constraint_params` never reaches the reward, so it scores length
     and layout, not the instruction. On "include exactly 2 numbers": obeying 0.61, same text
     with 7 numbers 0.61, longer reply with none 0.70. The checker only flagged this as a
     warning (its answer key is a constraint name, not a response); found by reading the code.
     Its loader also crashes on Windows without `python -X utf8`, and it clones
     `temp_ifbench/` into the current folder.

## Next steps, in order

1. ~~Run round 2~~ and ~~confirm the broken graders~~: done Oct 28, 3 confirmed (above).
2. ~~Recheck the 6 Windows-only math environments on Linux~~: done Oct 28 in Docker
   (`python:3.12-slim`), results in `results/linux/`. All 6 grade correctly (5/5 tasks,
   no warnings). Combined round-2 totals: 3 broken, 7 reject reworded answers,
   26 grade correctly, 3 version mismatches, 21 couldn't be checked (60 total).
   A RunPod rerun of all 60 was tried and abandoned: Prime's hub and HF rate-limit
   datacenter IPs (403/429), and the account has no credit left.
3. **Oct 31 go/stop:** go if there are **3 or more real broken graders** (currently 3).
4. **If go:** put the real numbers into `drafts/verifiers_issue.md` and `AUDIT_DRAFT.md`
   (the `[bracket]` placeholders); file issues on the broken environments; ask in Prime's
   Discord whether bounties are open (income side track). Timeline in `BUILD_PLAN.md`.
5. **Later:** recheck the Windows-only environments on Linux (WSL works).

## Why environments couldn't be checked in round 1 (worth knowing)

| Cause | Environments |
|---|---|
| Windows-only crash (needs Linux) | acereason-math, deepscaler-math, skywork-math |
| Needs an API key (LLM judge) | misguided_attention (`OPENAI_API_KEY`) |
| Environment's own bug at load | deepconf (no `train` split), geroprotector-ranking (broken packaging), thematic-generalization (git clone fails if the folder exists), blind-cartographer (dataset missing or private) |
| Won't install | backend-bench (git URL dependency) |
| Needs verifiers < 0.3 | sad (0.1.5), mmlu-pro-health (< 0.1.12) |
| Grader judges something other than an exact answer | ifeval, countdown, socratic-method, context-select, cybersoceval; exact-determinant still to look into |
| Over the old time limit | capa, GoodSirMath8k, sv-env-network-logs, mnist-adversarial |

Environments that don't load at all are a finding in their own right ("X of 60 Hub
environments don't load on the verifiers version they declare"), but keep them separate
from grader bugs.

## How the recheck works

- `tools/recheck.py` picks environments and runs 3 at a time. For each one it makes a
  fresh virtual environment in `%TEMP%`, installs the verifiers 0.3.1 stack plus the
  environment from Prime's Hub index, runs `tools/recheck_env.py`, then deletes it.
- The checks themselves are in `src/churro/check/` (pure functions, each with a
  `*_spec.py` test file). `churro breakdown results/*.json` makes the audit counts.
- **Don't run checks inside this folder's `.venv`.** It has verifiers 0.3.0 and an old
  `connect-python` that crashed every check in the first runs.
- Tests: `uv run --no-project --with pytest --with-editable . python -m pytest src/churro/check -q`

## Rules (from `CLAUDE.md` and the owners)

- Don't push until Yahdel has access to the GitHub repo.
- No AI attribution lines in commits (`CLAUDE.md` GH-2).
- Explain code in plain language, as if to someone new to code (`CLAUDE.md`).
- Credits: Yahdel Samson and Neil Rayamajhi (Neil had the original idea).
