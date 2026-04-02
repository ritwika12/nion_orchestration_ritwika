"""Identifiers for L2 domains, domain L3 agents, and cross-cutting agents."""

from __future__ import annotations

from enum import Enum


class L2Domain(str, Enum):
    """L2 coordinator domains — the only execution domains visible to L1."""

    TRACKING_EXECUTION = "TRACKING_EXECUTION"
    COMMUNICATION_COLLABORATION = "COMMUNICATION_COLLABORATION"
    LEARNING_IMPROVEMENT = "LEARNING_IMPROVEMENT"


class CrossCuttingAgentId(str, Enum):
    """Agents visible to L1 and all L2 coordinators."""

    KNOWLEDGE_RETRIEVAL = "knowledge_retrieval"
    EVALUATION = "evaluation"


class L3AgentId(str, Enum):
    """Domain-scoped L3 agents — not directly visible to L1."""

    # TRACKING_EXECUTION
    ACTION_ITEM_EXTRACTION = "action_item_extraction"
    ACTION_ITEM_VALIDATION = "action_item_validation"
    ACTION_ITEM_TRACKING = "action_item_tracking"
    RISK_EXTRACTION = "risk_extraction"
    RISK_TRACKING = "risk_tracking"
    ISSUE_EXTRACTION = "issue_extraction"
    ISSUE_TRACKING = "issue_tracking"
    DECISION_EXTRACTION = "decision_extraction"
    DECISION_TRACKING = "decision_tracking"
    # COMMUNICATION_COLLABORATION
    QNA = "qna"
    REPORT_GENERATION = "report_generation"
    MESSAGE_DELIVERY = "message_delivery"
    MEETING_ATTENDANCE = "meeting_attendance"
    # LEARNING_IMPROVEMENT
    INSTRUCTION_LED_LEARNING = "instruction_led_learning"


def l3_agents_for_domain(domain: L2Domain) -> frozenset[L3AgentId]:
    """Return L3 agent ids owned by an L2 domain (for registry validation)."""
    te = frozenset(
        {
            L3AgentId.ACTION_ITEM_EXTRACTION,
            L3AgentId.ACTION_ITEM_VALIDATION,
            L3AgentId.ACTION_ITEM_TRACKING,
            L3AgentId.RISK_EXTRACTION,
            L3AgentId.RISK_TRACKING,
            L3AgentId.ISSUE_EXTRACTION,
            L3AgentId.ISSUE_TRACKING,
            L3AgentId.DECISION_EXTRACTION,
            L3AgentId.DECISION_TRACKING,
        }
    )
    cc = frozenset(
        {
            L3AgentId.QNA,
            L3AgentId.REPORT_GENERATION,
            L3AgentId.MESSAGE_DELIVERY,
            L3AgentId.MEETING_ATTENDANCE,
        }
    )
    li = frozenset({L3AgentId.INSTRUCTION_LED_LEARNING})
    mapping = {
        L2Domain.TRACKING_EXECUTION: te,
        L2Domain.COMMUNICATION_COLLABORATION: cc,
        L2Domain.LEARNING_IMPROVEMENT: li,
    }
    return mapping[domain]
