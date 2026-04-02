"""Inbound message and L1 plan task types (L2 / cross-cutting targets only)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from nion.enums import CrossCuttingAgentId, L2Domain


@dataclass(frozen=True)
class InboundMessage:
    """Normalized input matching the assessment JSON shape."""

    message_id: str
    source: str
    sender_name: str
    sender_role: str
    content: str
    project: str | None


def inbound_message_from_mapping(data: Mapping[str, Any]) -> InboundMessage:
    """Parse orchestration input JSON into an `InboundMessage`."""
    sender = data.get("sender")
    name, role = "Unknown", "Unknown"
    if isinstance(sender, Mapping):
        name = str(sender.get("name") or "Unknown")
        role = str(sender.get("role") or "Unknown")
    project = data.get("project")
    if project is not None:
        project = str(project)
    return InboundMessage(
        message_id=str(data.get("message_id") or "unknown"),
        source=str(data.get("source") or "unknown"),
        sender_name=name,
        sender_role=role,
        content=str(data.get("content") or ""),
        project=project,
    )


@dataclass(frozen=True)
class L1PlanTask:
    """
    A single L1 plan step targeting an L2 domain or a cross-cutting agent.

    Domain L3 agents are never referenced here (visibility).
    """

    task_id: str
    target: L2Domain | CrossCuttingAgentId
    purpose: str
    depends_on: tuple[str, ...] = field(default_factory=tuple)


def resolve_plan_target(raw: str) -> L2Domain | CrossCuttingAgentId | None:
    """Map LLM or config string to `L2Domain` or `CrossCuttingAgentId`."""
    s = (raw or "").strip()
    if not s:
        return None
    for d in L2Domain:
        if s == d.value or s == d.name:
            return d
    for c in CrossCuttingAgentId:
        if s == c.value or s == c.name:
            return c
    return None
