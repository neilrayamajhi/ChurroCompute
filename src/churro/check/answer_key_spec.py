from __future__ import annotations

from churro.check.answer_key import AnswerKeyTask, check_answer_key
from churro.check.verdicts import EnvSummary, Verdict
from churro.metrics.consistency import ConsistencyReport

TASKS = [
    AnswerKeyTask(key="t0", answer="391"),
    AnswerKeyTask(key="t1", answer="412"),
    AnswerKeyTask(key="t2", answer=None),
]


def _exact(task: AnswerKeyTask, text: str) -> float:
    return 1.0 if text.strip() == task.answer else 0.0


def _lenient(task: AnswerKeyTask, text: str) -> float:
    return 1.0 if task.answer is not None and task.answer in text else 0.0


def _anything_goes(task: AnswerKeyTask, text: str) -> float:
    # regex-craft: any non-empty reply earns half credit, right or wrong.
    return 0.5 if text else 0.0


def _cannot_score(task: AnswerKeyTask, text: str) -> float | None:
    return None


class TestCheckAnswerKey:
    def test_working_grader_passes_every_task_with_an_answer(self) -> None:
        report = check_answer_key(TASKS, _lenient, n_repeats=2)

        assert (report.verdicts, report.summary) == (
            {
                "t0": Verdict("ok", "ok", "the correct answer scores 1, a wrong one 0, nothing 0"),
                "t1": Verdict("ok", "ok", "the correct answer scores 1, a wrong one 0, nothing 0"),
                "t2": Verdict(
                    "no_reference", "unchecked", "no reference answer or solution to test with"
                ),
            },
            EnvSummary(3, 2, 0, 0, {"ok": 2, "no_reference": 1}, "ok"),
        )

    def test_half_credit_for_anything_cannot_tell_right_from_wrong(self) -> None:
        report = check_answer_key(TASKS, _anything_goes, n_repeats=2)

        assert report.verdicts["t0"] == Verdict(
            "cannot_tell_right_from_wrong",
            "broken",
            "a wrong answer scores 0.5, as much as the correct answer (0.5)",
        )
        assert report.summary.status == "broken"

    def test_exact_match_grader_is_flagged_for_rejecting_rephrasings(self) -> None:
        report = check_answer_key(TASKS, _exact, n_repeats=2)

        assert (report.summary.status, report.phrasing.n_answers_tested, report.phrasing.rejection_rate) == (
            "ok",
            2,
            1.0,
        )

    def test_unscoreable_tasks_are_unchecked_not_broken(self) -> None:
        report = check_answer_key(TASKS, _cannot_score, n_repeats=2)

        assert report.summary == EnvSummary(3, 0, 0, 0, {"no_reference": 3}, "unchecked")

    def test_flaky_grader_shows_up_in_consistency(self) -> None:
        calls = iter([1.0, 0.0] * 50)

        def flaky(task: AnswerKeyTask, text: str) -> float:
            return next(calls) if text == task.answer else 0.0

        report = check_answer_key(TASKS[:1], flaky, n_repeats=2)

        assert report.consistency == ConsistencyReport(
            n_items_tested=1, n_repeats=2, disagreement_rate=1.0, max_spread=1.0, deterministic=False
        )


class TestAnswerTags:
    def test_reference_is_tried_inside_the_environments_own_tag(self) -> None:
        def tagged_only(task: AnswerKeyTask, text: str) -> float:
            return 1.0 if text == f"<reversed_text>{task.answer}</reversed_text>" else 0.0

        report = check_answer_key(TASKS[:2], tagged_only, n_repeats=2, answer_tags=["reversed_text"])

        assert (report.summary.status, report.phrasing.n_answers_tested) == ("ok", 2)

    def test_wrong_answer_is_written_in_the_same_format_as_the_right_one(self) -> None:
        # Only checks for a \boxed{} answer, not what's in it. An unformatted wrong
        # answer would score 0 and hide that.
        def any_boxed(task: AnswerKeyTask, text: str) -> float:
            return 1.0 if text.startswith("\\boxed{") else 0.0

        report = check_answer_key(TASKS[:2], any_boxed, n_repeats=2)

        assert report.verdicts["t0"].code == "cannot_tell_right_from_wrong"

    def test_think_tag_parsers_get_answers_after_a_reasoning_block(self) -> None:
        def after_think(task: AnswerKeyTask, text: str) -> float:
            if "</think>" not in text:
                return 0.0
            return 1.0 if text.split("</think>")[-1].strip() == task.answer else 0.0

        without = check_answer_key(TASKS[:2], after_think, n_repeats=2)
        with_think = check_answer_key(TASKS[:2], after_think, n_repeats=2, think=True)

        assert (without.summary.status, with_think.summary.status) == ("unchecked", "ok")

