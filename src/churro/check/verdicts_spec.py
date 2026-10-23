from __future__ import annotations

import pytest

from churro.check.verdicts import EnvSummary, ProbeScores, Verdict, summarize, task_verdict


class TestTaskVerdict:
    @pytest.mark.parametrize(
        ("scores", "expected"),
        [
            (
                ProbeScores(reference=1.0, noop=0.0, wrong=0.0),
                Verdict("ok", "ok", "the correct answer scores 1, a wrong one 0, nothing 0"),
            ),
            (
                ProbeScores(reference=None, noop=0.0),
                Verdict("no_reference", "unchecked", "no reference answer or solution to test with"),
            ),
            (
                ProbeScores(reference=0.0, noop=0.0, wrong=0.0),
                Verdict(
                    "reference_not_literal",
                    "unchecked",
                    "the answer key scores 0 in every format; it may not be a literal answer",
                ),
            ),
            (
                ProbeScores(reference=0.0, noop=0.0, trusted_reference=True),
                Verdict("rejects_correct_answer", "broken", "the reference solution scores 0"),
            ),
            (
                ProbeScores(reference=0.5, noop=0.0, trusted_reference=True),
                Verdict(
                    "reference_not_full_marks",
                    "warn",
                    "the reference solution only scores 0.5 of 1",
                ),
            ),
            (
                ProbeScores(reference=1.0, noop=1.0, wrong=0.0),
                Verdict(
                    "rewards_doing_nothing",
                    "broken",
                    "doing nothing scores 1, as much as the correct answer (1)",
                ),
            ),
            (
                ProbeScores(reference=0.5, noop=0.0, wrong=0.5),
                Verdict(
                    "cannot_tell_right_from_wrong",
                    "broken",
                    "a wrong answer scores 0.5, as much as the correct answer (0.5)",
                ),
            ),
            (
                ProbeScores(reference=1.0, noop=0.25, wrong=0.0),
                Verdict(
                    "partial_credit_for_nothing",
                    "warn",
                    "doing nothing earns 0.25 (the correct answer earns 1); check this is intended",
                ),
            ),
            (
                ProbeScores(reference=1.0, noop=None, wrong=None),
                Verdict("ok", "ok", "the correct answer scores 1"),
            ),
        ],
        ids=[
            "working-grader",
            "nothing-to-test-with",
            "answer-key-never-scores",
            "reference-solution-fails",
            "reference-solution-partial",
            "noop-matches-reference",
            "wrong-matches-reference",
            "noop-partial-credit",
            "only-reference-available",
        ],
    )
    def test_classifies_probe_scores(self, scores: ProbeScores, expected: Verdict) -> None:
        assert task_verdict(scores) == expected

    def test_doing_nothing_is_checked_before_the_wrong_answer(self) -> None:
        verdict = task_verdict(ProbeScores(reference=1.0, noop=1.0, wrong=1.0))

        assert verdict.code == "rewards_doing_nothing"


def _v(code: str, severity: str) -> Verdict:
    return Verdict(code, severity, "")  # type: ignore[arg-type]


class TestSummarize:
    @pytest.mark.parametrize(
        ("verdicts", "expected"),
        [
            (
                [_v("ok", "ok"), _v("ok", "ok")],
                EnvSummary(2, 2, 0, 0, {"ok": 2}, "ok"),
            ),
            (
                [_v("ok", "ok"), _v("rewards_doing_nothing", "broken"), _v("ok", "ok")],
                EnvSummary(3, 3, 1, 0, {"ok": 2, "rewards_doing_nothing": 1}, "partly_broken"),
            ),
            (
                [
                    _v("cannot_tell_right_from_wrong", "broken"),
                    _v("cannot_tell_right_from_wrong", "broken"),
                    _v("ok", "ok"),
                    _v("no_reference", "unchecked"),
                ],
                EnvSummary(
                    4,
                    3,
                    2,
                    0,
                    {"cannot_tell_right_from_wrong": 2, "ok": 1, "no_reference": 1},
                    "broken",
                ),
            ),
            (
                [_v("ok", "ok"), _v("partial_credit_for_nothing", "warn")],
                EnvSummary(2, 2, 0, 1, {"ok": 1, "partial_credit_for_nothing": 1}, "ok"),
            ),
            (
                [_v("no_reference", "unchecked")],
                EnvSummary(1, 0, 0, 0, {"no_reference": 1}, "unchecked"),
            ),
            ([], EnvSummary(0, 0, 0, 0, {}, "unchecked")),
        ],
        ids=["all-ok", "one-broken", "mostly-broken", "warn-only", "nothing-checked", "empty"],
    )
    def test_rolls_task_verdicts_up_to_an_environment_status(
        self, verdicts: list[Verdict], expected: EnvSummary
    ) -> None:
        assert summarize(verdicts) == expected
