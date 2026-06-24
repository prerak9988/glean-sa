"""Shared data types for the RAG pipeline."""
from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Route(str, Enum):
    GLEAN = "glean"
    WEB = "web"
    API = "api"
    HYBRID = "hybrid"
    REFUSE = "refuse"


class RouterDecision(BaseModel):
    route: Route
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str


class RetrievedChunk(BaseModel):
    doc_id: str
    title: str
    url: str
    snippet: str
    source: str  # "glean" | "web" | "api"
    updated_at_epoch: int | None = None
    score: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)


class Source(BaseModel):
    title: str
    url: str
    snippet: str
    updated_at_epoch: int | None = None
    score: float = 0.0


class ChatResult(BaseModel):
    answer: str
    sources: list[Source] = Field(default_factory=list)
    route: Route
    groundedness_score: float | None = None
    blocked_by_guardrail: str | None = None
    trace_id: str
