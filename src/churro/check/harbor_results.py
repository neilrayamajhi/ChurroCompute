from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

from churro.check.verdicts import ProbeScores, Verdict, task_verdict

TaskRewards = dict[str, list[float | None]]
"""Task name -> one reward per trial; None when the trial errored or its reward is unreadable."""


def trial_reward(result: Mapping[str, object]) -> float | None:
    """The single reward of one Harbor trial `result.json`, or None if it can't be trusted."""
    if result.get("exception_info"):
        return None
    verifier = result.get("verifier_result")
    rewards = verifier.get("rewards") if isinstance(verifier, Mapping) else None
    if not isinstance(rewards, Mapping) or not rewards:
        return None
    if "reward" in rewards:
        return float(rewards["reward"])
    if len(rewards) == 1:
        return float(next(iter(rewards.values())))
    return None


def read_trial_rewards(job_dir: Path) -> TaskRewards:
    """Collect every trial in a `harbor run` job folder, grouped by task."""
    rewards: TaskRewards = {}
    for path in sorted(job_dir.glob("*/result.json")):
        result = json.loads(path.read_text())
        if "task_name" not in result:
            continue
        rewards.setdefault(result["task_name"], []).append(trial_reward(result))
    return rewards


def gate_scores(oracle: TaskRewards, nop: TaskRewards) -> dict[str, ProbeScores]:
    """Pair an `--agent oracle` job with an `--agent nop` job, strictly.

    The reference counts only as well as its worst trial; doing nothing counts as well
    as its best trial. Errored trials are ignored."""
    return {
        task: ProbeScores(
            reference=_lowest(oracle.get(task, [])),
            noop=_highest(nop.get(task, [])),
            trusted_reference=True,
        )
        for task in sorted(oracle.keys() | nop.keys())
    }


def harbor_verdicts(oracle_job_dir: Path, nop_job_dir: Path) -> dict[str, Verdict]:
    scores = gate_scores(read_trial_rewards(oracle_job_dir), read_trial_rewards(nop_job_dir))
    return {task: task_verdict(probe) for task, probe in scores.items()}


def _lowest(values: list[float | None]) -> float | None:
    known = [v for v in values if v is not None]
    return min(known) if known else None


def _highest(values: list[float | None]) -> float | None:
    known = [v for v in values if v is not None]
    return max(known) if known else None
