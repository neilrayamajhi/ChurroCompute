from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Literal

from churro.check.scoreboard import EnvResult
from churro.check.verdicts import EnvSummary

Failure = Literal["needs_v1", "needs_linux", "install_failed", "load_failed", "timeout"]

_REASONS: dict[Failure, str] = {
    "needs_v1": "built for verifiers 0.4+ (v1); not checked by the classic-environment pass",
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


def classify_failure(stderr: str) -> Failure:
    """Why an environment's check produced no result, read from the subprocess's stderr."""
    if "No solution found" in stderr and "verifiers>=0.4" in stderr:
        return "needs_v1"
    if any(marker in stderr for marker in _WINDOWS_ONLY):
        return "needs_linux"
    if any(marker in stderr for marker in _INSTALL):
        return "install_failed"
    return "load_failed"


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
