from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Literal

from churro.check.scoreboard import EnvResult
from churro.check.verdicts import EnvSummary

# Bumped whenever a change to the checks would change a verdict, so the next recheck
# redoes results saved by an older checker instead of skipping them.
CHECKER_VERSION = 2

Failure = Literal[
    "needs_v1", "needs_old_verifiers", "needs_linux", "install_failed", "load_failed", "timeout"
]

_REASONS: dict[Failure, str] = {
    "needs_v1": "built for verifiers 0.4+ (v1); not checked by the classic-environment pass",
    "needs_old_verifiers": "built for a verifiers older than 0.3; not checked",
    "needs_linux": "its grader can't run on Windows (process pool); recheck on Linux",
    "install_failed": "the environment package failed to install",
    "load_failed": "the environment failed to load",
    "timeout": "the check took longer than the time limit",
}
_WINDOWS_ONLY = ("[WinError 6] The handle is invalid", "process pool")
_INSTALL = (
    "No solution found",
    "not found in the package registry",
    "Failed to build",
    "Failed to resolve",
)
_NO_SOLUTION = "No solution found"

# uv explains a failed install as "Because <env> depends on verifiers>=0.1.10,<0.1.12 and ...".
# The explanation wraps across lines, so any whitespace may separate the words.
_CLAUSE_PATTERN = r"[<>=!~]=?\s*[0-9][\w.*]*"
_VERIFIERS_REQUIREMENT = re.compile(
    rf"depends?\s+on\s+verifiers\s*({_CLAUSE_PATTERN}(?:\s*,\s*{_CLAUSE_PATTERN})*)"
)
_CLAUSE = re.compile(r"([<>=!~]=?)\s*([0-9][\w.*]*)")
_ERROR_LINE = re.compile(r"^[A-Za-z_][\w.]*(?:Error|Exception): .+$", re.MULTILINE)

Version = tuple[int, int, int]


def classify_failure(stderr: str) -> Failure:
    """Why an environment's check produced no result, read from the subprocess's stderr."""
    if _NO_SOLUTION in stderr:
        era = _verifiers_era(required_verifiers(stderr))
        if era is not None:
            return era
    if windows_only(stderr):
        return "needs_linux"
    if any(marker in stderr for marker in _INSTALL):
        return "install_failed"
    return "load_failed"


def windows_only(stderr: str) -> bool:
    """The grader hit a Windows-only process-pool crash (it works on Linux)."""
    return any(marker in stderr for marker in _WINDOWS_ONLY)


def relabel_windows_only(payload: dict[str, object], stderr: str) -> dict[str, object]:
    """A result whose answer key scored 0 because of the Windows crash, marked as such.

    Graders like verifiers' MathRubric catch that crash and score 0, so it looks like a
    check that ran but couldn't verify the answer key. It's a platform problem instead."""
    summary = payload.get("summary")
    status = summary.get("status") if isinstance(summary, dict) else None
    if status != "unchecked" or not windows_only(stderr):
        return payload
    return {**payload, "failure": "needs_linux", "main_problem": _REASONS["needs_linux"]}


def is_current(payload: dict[str, object]) -> bool:
    """Saved by this version of the checker, with its verdicts."""
    return "verdicts" in payload and payload.get("checker") == CHECKER_VERSION


def required_verifiers(stderr: str) -> list[tuple[str, Version]]:
    """The verifiers versions an environment accepts, from uv's explanation of a failed install.

    uv may restate the requirement while explaining; the last statement is its conclusion.
    Returns (operator, version) pairs, e.g. [(">=", (0, 1, 10)), ("<", (0, 1, 12))].
    """
    statements = _VERIFIERS_REQUIREMENT.findall(stderr)
    if not statements:
        return []
    return [(op, _version(text)) for op, text in _CLAUSE.findall(statements[-1])]


def fallback_verifiers(stderr: str) -> str | None:
    """Another 0.3-series verifiers to retry with, when the environment pins one exactly.

    Classic environments run on any 0.3 release, so one that pins 0.3.0 can still be
    checked. Older pins (0.1, 0.2) use a different API and are reported instead.
    """
    if _NO_SOLUTION not in stderr:
        return None
    for op, version in required_verifiers(stderr):
        if op == "==" and version[:2] == (0, 3) and version != (0, 3, 1):
            return ".".join(str(part) for part in version)
    return None


def final_error(stderr: str) -> str | None:
    """The exception a crashed Python process ended with, e.g. "RuntimeError: ..."."""
    found = _ERROR_LINE.findall(stderr)
    return found[-1].strip() if found else None


def shared_setup_error(first_errors: Sequence[str | None]) -> str | None:
    """The error, when the first environments all failed to load with the very same one.

    Different environments failing identically means the checking setup is broken (a
    package clash, say), not the environments, so the rest of the run would be wasted.
    """
    if not first_errors or None in first_errors or len(set(first_errors)) != 1:
        return None
    return first_errors[0]


def failure_from_reason(reason: str) -> Failure | None:
    """Which failure a saved failure note describes (results saved before notes named it)."""
    return next((failure for failure, text in _REASONS.items() if text == reason), None)


def failure_result(env_id: str, failure: Failure) -> EnvResult:
    return EnvResult(
        env_id=env_id,
        source="answer-key",
        summary=EnvSummary(0, 0, 0, 0, {}, "unchecked"),
        main_problem=_REASONS[failure],
        phrasing_rejection_rate=None,
        deterministic=None,
    )


def merge_candidates(
    must_check: Iterable[str], previous: Iterable[str], listing: Iterable[str], limit: int
) -> list[str]:
    """Environments to check, in priority order, each once."""
    merged: list[str] = []
    for slug in [*must_check, *previous, *listing]:
        if slug not in merged:
            merged.append(slug)
    return merged[:limit]


def result_path(results_dir: Path, env_slug: str) -> Path:
    return results_dir / f"{env_slug.replace('/', '__')}.json"


def _verifiers_era(clauses: Sequence[tuple[str, Version]]) -> Failure | None:
    for op, version in clauses:
        if op in (">=", ">", "==", "~=") and version >= (0, 4, 0):
            return "needs_v1"
        if (op in ("==", "<=") and version < (0, 3, 0)) or (op == "<" and version <= (0, 3, 0)):
            return "needs_old_verifiers"
    return None


def _version(text: str) -> Version:
    parts = [int(part) for part in re.findall(r"\d+", text)[:3]]
    major, minor, patch = (parts + [0, 0, 0])[:3]
    return (major, minor, patch)
