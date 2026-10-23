from __future__ import annotations

from churro.check.scoreboard import (
    EnvResult,
    env_result_from_verdicts,
    result_from_json,
    result_to_json,
    scoreboard_markdown,
)
from churro.check.verdicts import EnvSummary, Verdict

OK = Verdict("ok", "ok", "the correct answer scores 1, nothing 0")
LAZY = Verdict("rewards_doing_nothing", "broken", "doing nothing scores 1, as much as the correct answer (1)")
VAGUE = Verdict("cannot_tell_right_from_wrong", "broken", "a wrong answer scores 0.5, as much as the correct answer (0.5)")
PARTIAL = Verdict("partial_credit_for_nothing", "warn", "doing nothing earns 0.25 (the correct answer earns 1); check this is intended")
NO_REF = Verdict("no_reference", "unchecked", "no reference answer or solution to test with")


class TestEnvResultFromVerdicts:
    def test_names_the_most_common_broken_problem(self) -> None:
        result = env_result_from_verdicts(
            "org/env", "harbor", {"a": LAZY, "b": VAGUE, "c": VAGUE, "d": OK, "e": PARTIAL}
        )

        assert result == EnvResult(
            env_id="org/env",
            source="harbor",
            summary=EnvSummary(
                5,
                5,
                3,
                1,
                {"rewards_doing_nothing": 1, "cannot_tell_right_from_wrong": 2, "ok": 1, "partial_credit_for_nothing": 1},
                "broken",
            ),
            main_problem="a wrong answer scores 0.5, as much as the correct answer (0.5)",
            phrasing_rejection_rate=None,
            deterministic=None,
        )

    def test_falls_back_to_warnings_then_why_nothing_was_checked(self) -> None:
        warned = env_result_from_verdicts("w", "harbor", {"a": OK, "b": PARTIAL})
        clean = env_result_from_verdicts("c", "harbor", {"a": OK, "b": NO_REF})
        unchecked = env_result_from_verdicts("u", "harbor", {"a": NO_REF})

        assert (warned.main_problem, clean.main_problem, unchecked.main_problem) == (
            PARTIAL.reason,
            None,
            NO_REF.reason,
        )


class TestJsonRoundTrip:
    def test_result_survives_a_round_trip(self) -> None:
        result = EnvResult(
            "org/env", "answer-key", EnvSummary(2, 2, 0, 0, {"ok": 2}, "ok"), None, 0.4, True
        )

        assert result_from_json(result_to_json(result)) == result

    def test_extra_keys_saved_by_a_runner_are_ignored(self) -> None:
        result = EnvResult("e", "answer-key", EnvSummary(1, 1, 0, 0, {"ok": 1}, "ok"), None, None, None)

        assert result_from_json({**result_to_json(result), "grader_errors": 2}) == result


class TestScoreboardMarkdown:
    def test_broken_first_then_by_name_with_plain_words(self) -> None:
        results = [
            EnvResult("zeta", "answer-key", EnvSummary(5, 5, 0, 0, {"ok": 5}, "ok"), None, 0.0, True),
            EnvResult(
                "alpha",
                "answer-key",
                EnvSummary(5, 5, 0, 0, {"ok": 5}, "ok"),
                None,
                0.6,
                False,
            ),
            EnvResult(
                "regex-craft",
                "answer-key",
                EnvSummary(5, 5, 5, 0, {"cannot_tell_right_from_wrong": 5}, "broken"),
                VAGUE.reason,
                None,
                True,
            ),
            EnvResult(
                "ifeval",
                "answer-key",
                EnvSummary(5, 0, 0, 0, {"no_reference": 5}, "unchecked"),
                NO_REF.reason,
                None,
                None,
            ),
        ]

        assert scoreboard_markdown(results, checked_on="2026-11-14") == "\n".join(
            [
                "# Churro scoreboard",
                "",
                "Checked 2026-11-14. 4 environments: 1 broken, 0 partly broken, 2 ok, 1 can't check.",
                "",
                "| Environment | Status | Tasks checked | Broken | Notes |",
                "| --- | --- | --- | --- | --- |",
                "| regex-craft | broken | 5 | 5 | a wrong answer scores 0.5, as much as the correct answer (0.5) |",
                "| alpha | ok | 5 | 0 | rejects 60% of reworded correct answers; scores change between runs |",
                "| zeta | ok | 5 | 0 |  |",
                "| ifeval | can't check | 0 | 0 | no reference answer or solution to test with |",
                "",
            ]
        )


class TestPhrasingNote:
    def test_rejecting_most_reworded_correct_answers_leads_the_notes_but_stays_ok(self) -> None:
        result = env_result_from_verdicts("fingpt", "answer-key", {"a": OK, "b": OK}, phrasing_rejection_rate=1.0)

        assert (result.summary.status, result.main_problem) == (
            "ok",
            "strict about format: rejects 100% of correct answers worded differently (e.g. 'Answer: X')",
        )

    def test_a_few_rejected_rewordings_stay_a_note(self) -> None:
        result = env_result_from_verdicts("gsm", "answer-key", {"a": OK}, phrasing_rejection_rate=0.2)

        assert (result.summary.status, result.main_problem) == ("ok", None)
