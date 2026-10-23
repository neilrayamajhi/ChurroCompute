from __future__ import annotations

from churro.check.report import format_env_report
from churro.check.scoreboard import env_result_from_verdicts
from churro.check.verdicts import Verdict


class TestFormatEnvReport:
    def test_lists_problems_first_then_the_overall_status(self) -> None:
        verdicts = {
            "org/good": Verdict("ok", "ok", "the correct answer scores 1, nothing 0"),
            "org/lazy-tests": Verdict(
                "rewards_doing_nothing",
                "broken",
                "doing nothing scores 1, as much as the correct answer (1)",
            ),
            "org/no-solution": Verdict(
                "no_reference", "unchecked", "no reference answer or solution to test with"
            ),
        }
        result = env_result_from_verdicts("tb2-sample", "harbor", verdicts)

        assert format_env_report(result, verdicts) == "\n".join(
            [
                "churro check: tb2-sample (harbor, 3 tasks)",
                "  BROKEN  org/lazy-tests: doing nothing scores 1, as much as the correct answer (1)",
                "  ok      org/good: the correct answer scores 1, nothing 0",
                "  --      org/no-solution: no reference answer or solution to test with",
                "status: broken (1 of 2 checked tasks broken, 0 warnings)",
            ]
        )
