from __future__ import annotations

import pytest

vf = pytest.importorskip("verifiers.v1", reason="needs verifiers>=1.0 installed")

from churro.check.verifiers_v1 import check_v1_tasks  # noqa: E402


class AdditionData(vf.TaskData):
    answer: int


class ExactAddition(vf.Task[AdditionData]):
    @vf.reward
    async def exact_match(self, trace: vf.Trace) -> float:
        return float(trace.last_reply == str(self.data.answer))


class AnythingGoes(vf.Task[AdditionData]):
    @vf.reward
    async def half_credit(self, trace: vf.Trace) -> float:
        return 0.5 if trace.last_reply else 0.0


def _tasks(task_cls: type) -> list:
    return [
        task_cls(AdditionData(prompt=f"What is {i} + {i}?", answer=2 * i), vf.TaskConfig())
        for i in (3, 4)
    ]


class TestCheckV1Tasks:
    def test_exact_match_grader_passes_but_rejects_rephrasings(self) -> None:
        report = check_v1_tasks(_tasks(ExactAddition), n_repeats=2)

        assert (report.summary.status, report.phrasing.rejection_rate) == ("ok", 1.0)

    def test_half_credit_grader_cannot_tell_right_from_wrong(self) -> None:
        report = check_v1_tasks(_tasks(AnythingGoes), n_repeats=2)

        assert report.summary.status == "broken"
