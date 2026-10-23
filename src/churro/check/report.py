from __future__ import annotations

from collections.abc import Mapping

from churro.check.scoreboard import STATUS_WORDS, EnvResult
from churro.check.verdicts import Verdict

_LABELS = {"broken": "BROKEN", "warn": "warn", "ok": "ok", "unchecked": "--"}
_ORDER = {"broken": 0, "warn": 1, "ok": 2, "unchecked": 3}


def format_env_report(result: EnvResult, verdicts: Mapping[str, Verdict]) -> str:
    """The terminal report for one environment: problems first, then the overall status."""
    summary = result.summary
    rows = sorted(verdicts.items(), key=lambda item: (_ORDER[item[1].severity], item[0]))
    return "\n".join(
        [
            f"churro check: {result.env_id} ({result.source}, {summary.n_tasks} tasks)",
            *(f"  {_LABELS[v.severity]:<7} {task}: {v.reason}" for task, v in rows),
            f"status: {STATUS_WORDS[summary.status]} ({summary.n_broken} of {summary.n_checked} "
            f"checked tasks broken, {summary.n_warn} warning{_s(summary.n_warn)})",
        ]
    )


def _s(count: int) -> str:
    return "" if count == 1 else "s"
