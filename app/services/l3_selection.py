"""Choose which domain L3 agents L2 should run for a given L1 task (application layer only)."""

from __future__ import annotations

from nion.enums import L2Domain, L3AgentId
from nion.l1_types import InboundMessage, L1PlanTask


def select_l3_agents_for_task(
    domain: L2Domain,
    task: L1PlanTask,
    inbound: InboundMessage,
    *,
    registered: frozenset[L3AgentId],
) -> list[L3AgentId]:
    """Heuristic routing from L1 task purpose + message text to L3 agent ids (subset of registered)."""
    purpose = (task.purpose or "").lower()
    content = (inbound.content or "").lower()
    chosen: list[L3AgentId] = []

    def add(aid: L3AgentId) -> None:
        if aid in registered and aid not in chosen:
            chosen.append(aid)

    if domain == L2Domain.TRACKING_EXECUTION:
        if any(k in purpose or k in content for k in ("action", "follow", "item", "todo")):
            add(L3AgentId.ACTION_ITEM_EXTRACTION)
        if "risk" in purpose or "risk" in content:
            add(L3AgentId.RISK_EXTRACTION)
        if "issue" in purpose or "issue" in content or "bug" in content:
            add(L3AgentId.ISSUE_EXTRACTION)
        if "decision" in purpose or "decision" in content or "priorit" in content:
            add(L3AgentId.DECISION_EXTRACTION)
        if not chosen:
            add(L3AgentId.ACTION_ITEM_EXTRACTION)
    elif domain == L2Domain.COMMUNICATION_COLLABORATION:
        if any(k in purpose for k in ("q&a", "qna", "answer", "question")) or "?" in inbound.content:
            add(L3AgentId.QNA)
        if "report" in purpose or "report" in content:
            add(L3AgentId.REPORT_GENERATION)
        if "meet" in purpose or "transcript" in content or "minute" in purpose:
            add(L3AgentId.MEETING_ATTENDANCE)
        if "deliver" in purpose or "slack" in content or "email" in content:
            add(L3AgentId.MESSAGE_DELIVERY)
        if not chosen:
            add(L3AgentId.QNA)
    elif domain == L2Domain.LEARNING_IMPROVEMENT:
        add(L3AgentId.INSTRUCTION_LED_LEARNING)

    return chosen
