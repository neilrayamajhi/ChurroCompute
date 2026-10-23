from __future__ import annotations

import json
from pathlib import Path

import pytest

from churro.check.harbor_results import (
    gate_scores,
    harbor_verdicts,
    read_trial_rewards,
    trial_reward,
)
from churro.check.verdicts import ProbeScores, Verdict


def _write_trial(
    job_dir: Path,
    trial: str,
    task: str,
    rewards: dict[str, float] | None,
    error: bool = False,
) -> None:
    trial_dir = job_dir / trial
    trial_dir.mkdir(parents=True)
    result = {
        "task_name": task,
        "trial_name": trial,
        "verifier_result": None if rewards is None else {"rewards": rewards},
        "exception_info": (
            {"exception_type": "TimeoutError", "exception_message": "verifier timed out"}
            if error
            else None
        ),
    }
    (trial_dir / "result.json").write_text(json.dumps(result))


class TestTrialReward:
    @pytest.mark.parametrize(
        ("result", "expected"),
        [
            ({"verifier_result": {"rewards": {"reward": 1}}}, 1.0),
            ({"verifier_result": {"rewards": {"accuracy": 0.5}}}, 0.5),
            ({"verifier_result": {"rewards": {"reward": 0.0, "style": 1.0}}}, 0.0),
            ({"verifier_result": {"rewards": {"a": 1.0, "b": 0.0}}}, None),
            ({"verifier_result": {"rewards": {}}}, None),
            ({"verifier_result": None}, None),
            (
                {
                    "verifier_result": {"rewards": {"reward": 1.0}},
                    "exception_info": {"exception_type": "RuntimeError"},
                },
                None,
            ),
        ],
        ids=[
            "named-reward",
            "single-unnamed-reward",
            "prefers-reward-key",
            "ambiguous-multiple-rewards",
            "empty-rewards",
            "verifier-never-ran",
            "trial-errored",
        ],
    )
    def test_reads_one_number_or_none(self, result: dict[str, object], expected: float | None) -> None:
        assert trial_reward(result) == expected


class TestReadTrialRewards:
    def test_groups_rewards_by_task_and_skips_the_job_summary(self, tmp_path: Path) -> None:
        _write_trial(tmp_path, "fix-parser__a1", "org/fix-parser", {"reward": 1.0})
        _write_trial(tmp_path, "fix-parser__b2", "org/fix-parser", {"reward": 0.0})
        _write_trial(tmp_path, "build-ext__c3", "org/build-ext", None, error=True)
        (tmp_path / "result.json").write_text(json.dumps({"n_total_trials": 3}))

        assert read_trial_rewards(tmp_path) == {
            "org/build-ext": [None],
            "org/fix-parser": [1.0, 0.0],
        }


class TestGateScores:
    def test_strict_pairing_of_oracle_and_nop_runs(self) -> None:
        oracle = {"a": [1.0, 0.0], "b": [1.0], "c": [None], "d": [1.0]}
        nop = {"a": [0.0], "b": [0.0, 1.0], "c": [0.0]}

        assert gate_scores(oracle, nop) == {
            "a": ProbeScores(reference=0.0, noop=0.0, trusted_reference=True),
            "b": ProbeScores(reference=1.0, noop=1.0, trusted_reference=True),
            "c": ProbeScores(reference=None, noop=0.0, trusted_reference=True),
            "d": ProbeScores(reference=1.0, noop=None, trusted_reference=True),
        }

    def test_includes_tasks_only_the_nop_run_saw(self) -> None:
        assert gate_scores({}, {"e": [0.0]}) == {
            "e": ProbeScores(reference=None, noop=0.0, trusted_reference=True)
        }


class TestHarborVerdicts:
    def test_reads_both_jobs_and_classifies_every_task(self, tmp_path: Path) -> None:
        oracle_dir, nop_dir = tmp_path / "oracle", tmp_path / "nop"
        _write_trial(oracle_dir, "t1", "org/good", {"reward": 1.0})
        _write_trial(oracle_dir, "t2", "org/lazy-tests", {"reward": 1.0})
        _write_trial(nop_dir, "t3", "org/good", {"reward": 0.0})
        _write_trial(nop_dir, "t4", "org/lazy-tests", {"reward": 1.0})

        assert harbor_verdicts(oracle_dir, nop_dir) == {
            "org/good": Verdict("ok", "ok", "the correct answer scores 1, nothing 0"),
            "org/lazy-tests": Verdict(
                "rewards_doing_nothing",
                "broken",
                "doing nothing scores 1, as much as the correct answer (1)",
            ),
        }
