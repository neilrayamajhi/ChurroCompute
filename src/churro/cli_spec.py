from __future__ import annotations

import json
from pathlib import Path

import pytest

from churro.cli import main


def _trial(job_dir: Path, trial: str, task: str, reward: float) -> None:
    (job_dir / trial).mkdir(parents=True)
    (job_dir / trial / "result.json").write_text(
        json.dumps(
            {"task_name": task, "trial_name": trial, "verifier_result": {"rewards": {"reward": reward}}}
        )
    )


@pytest.fixture
def harbor_jobs(tmp_path: Path) -> tuple[Path, Path]:
    oracle, nop = tmp_path / "oracle", tmp_path / "nop"
    _trial(oracle, "t1", "org/good", 1.0)
    _trial(oracle, "t2", "org/lazy", 1.0)
    _trial(nop, "t3", "org/good", 0.0)
    _trial(nop, "t4", "org/lazy", 1.0)
    return oracle, nop


class TestCheckHarbor:
    def test_prints_the_report_saves_json_and_fails_on_broken_tasks(
        self, harbor_jobs: tuple[Path, Path], tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        oracle, nop = harbor_jobs
        out = tmp_path / "result.json"

        code = main(["check-harbor", str(oracle), str(nop), "--name", "sample", "--json", str(out)])

        assert (code, capsys.readouterr().out.splitlines()[-1], json.loads(out.read_text())["summary"]["status"]) == (
            1,
            "status: broken (1 of 2 checked tasks broken, 0 warnings)",
            "broken",
        )


class TestScoreboard:
    def test_turns_saved_results_into_a_markdown_table(
        self, harbor_jobs: tuple[Path, Path], tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        oracle, nop = harbor_jobs
        saved = tmp_path / "sample.json"
        main(["check-harbor", str(oracle), str(nop), "--name", "sample", "--json", str(saved)])
        capsys.readouterr()
        board = tmp_path / "SCOREBOARD.md"

        code = main(["scoreboard", str(saved), "--date", "2026-11-14", "--out", str(board)])

        assert (code, board.read_text().splitlines()[2]) == (
            0,
            "Checked 2026-11-14. 1 environments: 1 broken, 0 partly broken, 0 ok, 0 can't check.",
        )
