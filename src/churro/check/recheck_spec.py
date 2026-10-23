from __future__ import annotations

from pathlib import Path

import pytest

from churro.check.recheck import (
    classify_failure,
    failure_result,
    merge_candidates,
    result_path,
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
