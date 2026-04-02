"""Request/response models (Pydantic v2 via FastAPI)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SenderModel(BaseModel):
    name: str = "Unknown"
    role: str = "Unknown"


class OrchestrateRequest(BaseModel):
    """Assessment-style inbound message JSON."""

    message_id: str = Field(..., examples=["MSG-001"])
    source: str = "unknown"
    sender: SenderModel = Field(default_factory=SenderModel)
    content: str = ""
    project: str | None = None

    model_config = {"extra": "ignore"}


class OrchestrateResponse(BaseModel):
    """Plain-text orchestration map (exact format) plus echo metadata."""

    orchestration_map: str
    message_id: str
