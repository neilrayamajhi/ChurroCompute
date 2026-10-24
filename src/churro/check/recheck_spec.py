from __future__ import annotations

from pathlib import Path

import pytest

from churro.check.recheck import (
    CHECKER_VERSION,
    classify_failure,
    failure_result,
    fallback_verifiers,
    final_error,
    is_current,
    merge_candidates,
    relabel_windows_only,
    required_verifiers,
    result_path,
    shared_setup_error,
)
from churro.check.verdicts import EnvSummary


class TestClassifyFailure:
    @pytest.mark.parametrize(
        ("stderr", "expected"),
        [
            (
                "No solution found when resolving `--with` dependencies:\n"
                "  Because regex-craft==0.2.0 depends on verifiers>=0.4.0 and you require verifiers==0.3.1",
                "needs_v1",
            ),
            ("OSError: [WinError 6] The handle is invalid", "needs_linux"),
            ("error: Failed to build `foo==0.1.0`", "install_failed"),
            ("Because foo was not found in the package registry", "install_failed"),
            ("  x Failed to resolve `--with` requirement", "install_failed"),
            ("ModuleNotFoundError: No module named 'datasets_extra'", "load_failed"),
        ],
        ids=[
            "needs-new-verifiers",
            "windows-process-pool",
            "build-error",
            "missing-package",
            "unresolvable-requirement",
            "other",
        ],
    )
    def test_reads_the_cause_from_stderr(self, stderr: str, expected: str) -> None:
        assert classify_failure(stderr) == expected


OLD_PIN = (
    "  × No solution found when resolving `--with` dependencies:\n"
    "  ╰─▶ Because all versions of sad depend on verifiers==0.1.5 and you require\n"
    "      verifiers==0.3.1, we can conclude that your requirements and all\n"
    "      versions of sad are incompatible.\n"
)
OLD_RANGE_VIA_HELPER = (
    "  × No solution found when resolving `--with` dependencies:\n"
    "  ╰─▶ Because all versions of mmlu-pro-health depend on\n"
    "      medarc-verifiers==0.1.0 and all versions of medarc-verifiers depend\n"
    "      on verifiers>=0.1.10,<0.1.12, we can conclude that all versions of\n"
    "      mmlu-pro-health depend on verifiers>=0.1.10,<0.1.12.\n"
    "      And because you require verifiers==0.3.1 and mmlu-pro-health, we can\n"
    "      conclude that your requirements are unsatisfiable.\n"
)
SIBLING_PIN = (
    "  × No solution found when resolving `--with` dependencies:\n"
    "  ╰─▶ Because all versions of commonground-elicit depend on verifiers==0.3.0\n"
    "      and you require verifiers==0.3.1, we can conclude that your requirements\n"
)
PACKAGE_CLASH = (
    "Traceback (most recent call last):\n"
    '  File "prime_sandboxes/_connectrpc.py", line 16, in _reject_legacy_connect_python\n'
    "    raise RuntimeError(\n"
    "RuntimeError: Legacy connect-python=0.9.0 is still installed.\n"
)


class TestOlderVerifiers:
    @pytest.mark.parametrize(
        ("stderr", "expected"),
        [(OLD_PIN, "needs_old_verifiers"), (OLD_RANGE_VIA_HELPER, "needs_old_verifiers")],
        ids=["exact-old-pin", "old-range-through-a-helper-package"],
    )
    def test_environments_needing_pre_0_3_verifiers_are_named_as_such(
        self, stderr: str, expected: str
    ) -> None:
        assert classify_failure(stderr) == expected

    def test_reads_the_concluded_range_across_wrapped_lines(self) -> None:
        assert required_verifiers(OLD_RANGE_VIA_HELPER) == [(">=", (0, 1, 10)), ("<", (0, 1, 12))]

    def test_ignores_packages_that_merely_end_in_verifiers(self) -> None:
        text = "Because all versions of x depend on medarc-verifiers==0.1.0 and ..."

        assert required_verifiers(text) == []

    @pytest.mark.parametrize(
        ("stderr", "expected"),
        [(SIBLING_PIN, "0.3.0"), (OLD_PIN, None), (PACKAGE_CLASH, None)],
        ids=["pins-another-0.3", "pins-0.1", "not-an-install-conflict"],
    )
    def test_retries_only_with_another_0_3_release(self, stderr: str, expected: str | None) -> None:
        assert fallback_verifiers(stderr) == expected


class TestSetupErrors:
    def test_final_error_is_the_last_exception_line(self) -> None:
        assert final_error(PACKAGE_CLASH) == "RuntimeError: Legacy connect-python=0.9.0 is still installed."

    def test_final_error_is_none_without_a_traceback(self) -> None:
        assert final_error(OLD_PIN) is None

    @pytest.mark.parametrize(
        ("errors", "expected"),
        [
            (["RuntimeError: clash"] * 3, "RuntimeError: clash"),
            (["RuntimeError: clash", "KeyError: 'answer'", "RuntimeError: clash"], None),
            (["RuntimeError: clash", None, "RuntimeError: clash"], None),
            ([], None),
        ],
        ids=["all-the-same", "different-errors", "one-succeeded", "nothing-yet"],
    )
    def test_only_an_identical_error_everywhere_counts(
        self, errors: list[str | None], expected: str | None
    ) -> None:
        assert shared_setup_error(errors) == expected


class TestFailureResult:
    def test_is_unchecked_with_a_plain_reason(self) -> None:
        result = failure_result("org/env", "needs_v1")

        assert (result.summary, result.main_problem) == (
            EnvSummary(0, 0, 0, 0, {}, "unchecked"),
            "built for verifiers 0.4+ (v1); not checked by the classic-environment pass",
        )


class TestMergeCandidates:
    def test_must_check_first_then_previous_scan_then_listing_without_repeats(self) -> None:
        merged = merge_candidates(
            must_check=["a/one", "b/two"],
            previous=["b/two", "c/three"],
            listing=["c/three", "d/four", "e/five"],
            limit=4,
        )

        assert merged == ["a/one", "b/two", "c/three", "d/four"]


class TestResultPath:
    def test_owner_and_name_become_one_safe_file_name(self) -> None:
        assert result_path(Path("results"), "liuliu/regex-craft") == Path(
            "results/liuliu__regex-craft.json"
        )


class TestWindowsOnly:
    CRASH = "  File spawn.py\nOSError: [WinError 6] The handle is invalid\n"

    def test_answer_key_scoring_zero_after_the_crash_is_relabelled(self) -> None:
        payload = {"summary": {"status": "unchecked"}, "main_problem": "the answer key scores 0"}

        relabelled = relabel_windows_only(payload, self.CRASH)

        assert (relabelled["failure"], relabelled["main_problem"]) == (
            "needs_linux",
            "its grader can't run on Windows (process pool); recheck on Linux",
        )

    def test_real_results_are_kept_even_with_the_crash_in_the_log(self) -> None:
        payload = {"summary": {"status": "broken"}, "main_problem": "a wrong answer scores 1"}

        assert relabel_windows_only(payload, self.CRASH) == payload


class TestIsCurrent:
    def test_only_results_from_this_checker_with_verdicts_count_as_done(self) -> None:
        assert is_current({"verdicts": {}, "checker": CHECKER_VERSION})
        assert not is_current({"verdicts": {}})
        assert not is_current({"checker": CHECKER_VERSION, "failure": "timeout"})
