"""L3 and cross-cutting agent implementations as plain functions."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from nion.enums import CrossCuttingAgentId, L3AgentId
from nion.layers.l3 import AgentResult


def _msg_preview(payload: Mapping[str, Any]) -> str:
    c = str(payload.get("content") or "")
    return (c[:120] + "…") if len(c) > 120 else c


def make_domain_fn(agent_id: L3AgentId):
    def run(payload: Mapping[str, Any]) -> AgentResult:
        return AgentResult(
            status="COMPLETED",
            lines=(
                f"{agent_id.value}: processed inbound message {payload.get('message_id', '?')}.",
                f"Preview: {_msg_preview(payload)}",
            ),
        )

    return run


def make_cross_cutting_fn(agent_id: CrossCuttingAgentId):
    def run(payload: Mapping[str, Any]) -> AgentResult:
        proj = payload.get("project")
        proj_s = proj if proj is not None else "null"
        if agent_id == CrossCuttingAgentId.KNOWLEDGE_RETRIEVAL:
            lines = (
                f"Loaded context for project={proj_s} (stub).",
                "Stakeholders and historical milestones would be retrieved here.",
            )
        else:
            lines = (
                f"{agent_id.value}: validation passed (stub).",
                "Tone and completeness checks would run here.",
            )
        return AgentResult(status="COMPLETED", lines=lines)

    return run
