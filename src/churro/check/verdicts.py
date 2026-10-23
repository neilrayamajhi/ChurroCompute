from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

Severity = Literal["ok", "warn", "broken", "unchecked"]
Code = Literal[
    "ok",
    "no_reference",
    "reference_not_literal",
    "rejects_correct_answer",
    "reference_not_full_marks",
    "rewards_doing_nothing",
    "cannot_tell_right_from_wrong",
    "partial_credit_for_nothing",
]
EnvStatus = Literal["ok", "partly_broken", "broken", "unchecked"]


@dataclass(frozen=True, slots=True)
class ProbeScores:
    reference: float | None
    noop: float | None
    wrong: float | None = None
    trusted_reference: bool = False


@dataclass(frozen=True, slots=True)
class Verdict:
    code: Code
    severity: Severity
    reason: str


@dataclass(frozen=True, slots=True)
class EnvSummary:
    n_tasks: int
    n_checked: int
    n_broken: int
    n_warn: int
    by_code: dict[str, int]
    status: EnvStatus


def task_verdict(scores: ProbeScores, full_score: float = 1.0) -> Verdict:
    reference, noop, wrong = scores.reference, scores.noop, scores.wrong
    if reference is None:
        return Verdict("no_reference", "unchecked", "no reference answer or solution to test with")
    if reference <= 0.0:
        if scores.trusted_reference:
            return Verdict("rejects_correct_answer", "broken", "the reference solution scores 0")
        return Verdict(
            "reference_not_literal",
            "unchecked",
            "the answer key scores 0 in every format; it may not be a literal answer",
        )
    if noop is not None and noop >= reference:
        return Verdict(
            "rewards_doing_nothing",
            "broken",
            f"doing nothing scores {noop:g}, as much as the correct answer ({reference:g})",
        )
    if wrong is not None and wrong >= reference:
        return Verdict(
            "cannot_tell_right_from_wrong",
            "broken",
            f"a wrong answer scores {wrong:g}, as much as the correct answer ({reference:g})",
        )
    if scores.trusted_reference and reference < full_score:
        return Verdict(
            "reference_not_full_marks",
            "warn",
            f"the reference solution only scores {reference:g} of {full_score:g}",
        )
    if noop is not None and noop > 0.0:
        return Verdict(
            "partial_credit_for_nothing",
            "warn",
            f"doing nothing earns {noop:g} (the correct answer earns {reference:g}); "
            "check this is intended",
        )
    parts = [f"the correct answer scores {reference:g}"]
    if wrong is not None:
        parts.append(f"a wrong one {wrong:g}")
    if noop is not None:
        parts.append(f"nothing {noop:g}")
    return Verdict("ok", "ok", ", ".join(parts))


def summarize(verdicts: Sequence[Verdict]) -> EnvSummary:
    by_code: dict[str, int] = {}
    for verdict in verdicts:
        by_code[verdict.code] = by_code.get(verdict.code, 0) + 1
    checked = sum(1 for v in verdicts if v.severity != "unchecked")
    broken = sum(1 for v in verdicts if v.severity == "broken")
    warn = sum(1 for v in verdicts if v.severity == "warn")
    return EnvSummary(
        n_tasks=len(verdicts),
        n_checked=checked,
        n_broken=broken,
        n_warn=warn,
        by_code=by_code,
        status=_status(checked, broken),
    )


def _status(checked: int, broken: int) -> EnvStatus:
    if checked == 0:
        return "unchecked"
    if broken * 2 >= checked:
        return "broken"
    return "partly_broken" if broken else "ok"
