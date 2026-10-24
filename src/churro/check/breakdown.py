"""Sort a recheck's results into what they mean for the audit.

A scoreboard lists every environment; the audit needs counts that separate real grading
bugs from environments that simply couldn't be checked. An environment written for
another verifiers version is not a grading bug, and claiming it is would be wrong.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Literal

from churro.check.recheck import failure_from_reason
from churro.check.scoreboard import PHRASING_LIMIT

Category = Literal["broken", "version_mismatch", "cant_check", "format_strict", "ok"]

CATEGORY_WORDS: dict[Category, str] = {
    "broken": "Broken grader",
    "version_mismatch": "Written for another verifiers version",
    "cant_check": "Couldn't be checked",
    "format_strict": "Grades correctly, but rejects reworded correct answers",
    "ok": "Grades correctly",
}
_VERSION_FAILURES = {"needs_v1", "needs_old_verifiers"}


@dataclass(frozen=True)
class Entry:
    env_id: str
    note: str | None


@dataclass(frozen=True)
class Breakdown:
    by_category: dict[Category, list[Entry]]
    inconsistent: list[str] = field(default_factory=list)  # same answer, different scores

    @property
    def total(self) -> int:
        return sum(len(entries) for entries in self.by_category.values())

    @property
    def checked(self) -> int:
        return self.total - len(self.by_category["version_mismatch"]) - len(self.by_category["cant_check"])


def categorize(payload: Mapping[str, object]) -> Category:
    """What one saved result means: a grading bug, a version mismatch, or neither."""
    failure = payload.get("failure") or failure_from_reason(str(payload.get("main_problem") or ""))
    if payload.get("dict_only_grader") or failure in _VERSION_FAILURES:
        return "version_mismatch"
    status = _status(payload)
    if status in ("broken", "partly_broken"):
        return "broken"
    if status != "ok":
        return "cant_check"
    rate = payload.get("phrasing_rejection_rate")
    if isinstance(rate, (int, float)) and rate >= PHRASING_LIMIT:
        return "format_strict"
    return "ok"


def breakdown(payloads: Sequence[Mapping[str, object]]) -> Breakdown:
    by_category: dict[Category, list[Entry]] = {category: [] for category in CATEGORY_WORDS}
    inconsistent: list[str] = []
    for payload in sorted(payloads, key=lambda p: str(p.get("env_id"))):
        env_id = str(payload.get("env_id"))
        note = payload.get("main_problem")
        by_category[categorize(payload)].append(Entry(env_id, str(note) if note else None))
        if payload.get("deterministic") is False:
            inconsistent.append(env_id)
    return Breakdown(by_category, inconsistent)


def breakdown_markdown(result: Breakdown) -> str:
    counts = result.by_category
    lines = [
        (
            f"**{result.total} environments.** {result.checked} could be checked; "
            f"{_count(len(counts['broken']), 'has', 'have')} a broken grader."
        ),
        "",
        "| Result | Environments |",
        "|---|---|",
        *(f"| {CATEGORY_WORDS[c]} | {len(entries)} |" for c, entries in counts.items()),
    ]
    if result.inconsistent:
        lines += ["", f"Scored the same answer differently on repeats: {', '.join(result.inconsistent)}"]
    for category, entries in counts.items():
        if not entries:
            continue
        lines += ["", f"### {CATEGORY_WORDS[category]} ({len(entries)})", ""]
        lines += [f"- `{e.env_id}`" + (f": {e.note}" if e.note else "") for e in entries]
    return "\n".join(lines) + "\n"


def _count(n: int, singular: str, plural: str) -> str:
    return f"{n} of those {singular if n == 1 else plural}"


def _status(payload: Mapping[str, object]) -> str:
    summary = payload.get("summary")
    return str(summary.get("status")) if isinstance(summary, Mapping) else "unchecked"
