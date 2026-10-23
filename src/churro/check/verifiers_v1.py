"""Thin adapter between Churro's answer-key checks and verifiers v1.

Untested against a real install as of 2026-10-23 (no package index was reachable when
it was written). Run `verifiers_v1_spec.py` after installing verifiers>=1.0 to confirm.
"""

from __future__ import annotations

import asyncio
from typing import Any

from churro.check.answer_key import AnswerKeyReport, AnswerKeyTask, check_answer_key


def load_v1_tasks(taskset_id: str, limit: int) -> list[Any]:
    """The first `limit` tasks of an installed v1 taskset, configured with its defaults."""
    from verifiers.v1.utils.loaders import load_taskset, taskset_config_type

    config = taskset_config_type(taskset_id)(id=taskset_id)
    return list(load_taskset(config).take(limit))


async def score_reply(task: Any, text: str) -> float | None:
    """Score `text` as the final reply to `task`, offline, the way a rollout would.

    Builds a one-turn trace and calls `Task.rescore`, the same path `vf-replay` uses.
    Returns None for tasks that need a container to score, or that record no reward."""
    import verifiers.v1 as vf
    from verifiers.v1.state import state_cls

    if getattr(task, "NEEDS_CONTAINER", False):
        return None
    trace = vf.Trace(
        task=vf.TraceTask(type=type(task).__name__, data=task.data, key=task.key, hash=task.hash),
        state=state_cls(type(task))(),
        agent=vf.AgentInfo(config=vf.AgentConfig(), name="churro", trainable=False),
        nodes=[
            vf.MessageNode(message=vf.UserMessage(content=task.data.prompt_text)),
            vf.MessageNode(parent=0, message=vf.AssistantMessage(content=text), sampled=True),
        ],
        is_completed=True,
        ok=True,
    )
    await task.rescore(trace)
    return trace.reward if trace.rewards else None


def answer_of(task: Any) -> str | None:
    answer = getattr(task.data, "answer", None)
    return None if answer is None else str(answer)


def check_v1_tasks(tasks: list[Any], n_repeats: int = 3) -> AnswerKeyReport:
    by_key = {str(i): task for i, task in enumerate(tasks)}
    items = [AnswerKeyTask(key=key, answer=answer_of(task)) for key, task in by_key.items()]
    return check_answer_key(
        items,
        lambda item, text: asyncio.run(score_reply(by_key[item.key], text)),
        n_repeats=n_repeats,
    )


def check_v1_taskset(taskset_id: str, limit: int = 5, n_repeats: int = 3) -> AnswerKeyReport:
    return check_v1_tasks(load_v1_tasks(taskset_id, limit), n_repeats=n_repeats)
