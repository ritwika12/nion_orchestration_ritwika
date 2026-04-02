"""
Execute an ordered L1 plan through L1 → L2 → L3 (and L1 → cross-cutting).

L1 never references L3AgentId; this module performs L3 selection and calls
``L2Coordinator.run_domain_l3`` only after obtaining L2 via ``L1Orchestrator.delegate_to_l2``.
"""

from __future__ import annotations

from collections.abc import Mapping

from nion.enums import CrossCuttingAgentId, L2Domain, L3AgentId
from nion.l1_types import InboundMessage, L1PlanTask
from nion.layers.l1 import L1Orchestrator
from nion.orchestration_log import CrossCuttingRunLog, ExecutionLogEntry, L2ExecutionLog, L3RunLog
from nion.plan_order import order_plan_tasks

from app.services.l3_selection import select_l3_agents_for_task


def inbound_to_payload(inbound: InboundMessage) -> dict[str, object]:
    return {
        "message_id": inbound.message_id,
        "source": inbound.source,
        "sender_name": inbound.sender_name,
        "sender_role": inbound.sender_role,
        "content": inbound.content,
        "project": inbound.project,
    }


def execute_plan(
    l1: L1Orchestrator,
    plan: list[L1PlanTask],
    inbound: InboundMessage,
    *,
    domain_l3_registered: Mapping[L2Domain, frozenset[L3AgentId]],
) -> tuple[ExecutionLogEntry, ...]:
    """Run tasks in dependency order; L2 invokes L3; cross-cutting goes through L1 only."""
    ordered = order_plan_tasks(plan)
    payload: Mapping[str, object] = inbound_to_payload(inbound)
    entries: list[ExecutionLogEntry] = []

    for task in ordered:
        target = task.target
        if isinstance(target, CrossCuttingAgentId):
            result = l1.invoke_cross_cutting(target, payload)
            entries.append(
                CrossCuttingRunLog(
                    l1_task_id=task.task_id,
                    agent=target.value,
                    status=result.status,
                    output_lines=result.lines,
                )
            )
            continue

        if not isinstance(target, L2Domain):
            continue

        l2 = l1.delegate_to_l2(target)
        registered = domain_l3_registered.get(target, frozenset())
        agent_ids = select_l3_agents_for_task(target, task, inbound, registered=registered)
        runs: list[L3RunLog] = []
        for i, aid in enumerate(agent_ids):
            sub_id = f"{task.task_id}-{chr(ord('A') + i)}"
            result = l2.run_domain_l3(aid, payload)
            runs.append(
                L3RunLog(
                    sub_task_id=sub_id,
                    agent=aid.value,
                    status=result.status,
                    output_lines=result.lines,
                )
            )
        entries.append(
            L2ExecutionLog(l1_task_id=task.task_id, domain=target, l3_runs=tuple(runs))
        )

    return tuple(entries)
