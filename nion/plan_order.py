"""Topological ordering of L1 plan tasks by ``depends_on`` edges."""

from __future__ import annotations

from collections import defaultdict, deque

from nion.l1_types import L1PlanTask


def order_plan_tasks(tasks: list[L1PlanTask]) -> list[L1PlanTask]:
    """
    Return tasks in dependency order (dependencies before dependents).

    Unknown dependency ids are ignored. Cycles fall back to input order for stability.

    Deduplicates task ids and dependency edges so duplicate edges cannot enqueue
    the same task multiple times (which would repeat execution blocks).
    """
    if not tasks:
        return []

    unique_tasks: list[L1PlanTask] = []
    seen_ids: set[str] = set()
    for t in tasks:
        if t.task_id not in seen_ids:
            seen_ids.add(t.task_id)
            unique_tasks.append(t)

    by_id = {t.task_id: t for t in unique_tasks}
    ids = set(by_id.keys())
    incoming: dict[str, int] = {tid: 0 for tid in ids}
    children: dict[str, set[str]] = defaultdict(set)

    for t in unique_tasks:
        for dep in set(t.depends_on):
            if dep in ids:
                if t.task_id not in children[dep]:
                    children[dep].add(t.task_id)
                    incoming[t.task_id] += 1

    q = deque(sorted(tid for tid in ids if incoming[tid] == 0))
    ordered: list[L1PlanTask] = []
    while q:
        tid = q.popleft()
        ordered.append(by_id[tid])
        for ch in sorted(children[tid]):
            incoming[ch] -= 1
            if incoming[ch] == 0:
                q.append(ch)
    if len(ordered) != len(unique_tasks):
        seen_done = {t.task_id for t in ordered}
        for t in unique_tasks:
            if t.task_id not in seen_done:
                ordered.append(t)
    return ordered
