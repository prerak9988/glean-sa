"""Deterministic, rules-first query router.

Resolution order (cheap -> expensive):
  1) Refusal rules (toxicity / out-of-scope) handled in guardrails, not here.
  2) Hard rules (regex / keywords) for obvious WEB or API intents.
  3) Hybrid hints when the query mixes enterprise + live-world signals.
  4) Default to GLEAN (the corpus we control) — covers ~80% of enterprise queries.

LLM classifier (optional, Phase 2):
  When ``RAG_ROUTER_LLM_FALLBACK=true`` the router will call a small LLM for
  any query that hits the default_glean bucket, attempting to reclassify it to
  WEB, API, or HYBRID with higher confidence.  This adds ~200 ms latency and
  ~$0.0005/query.  Off by default; enable once you have production traffic logs
  showing how many ``default_glean`` decisions are actually WEB/API intent.
"""
from __future__ import annotations

import re

from src.config import get_settings
from src.obs.tracing import get_logger

from .types import Route, RouterDecision

log = get_logger(__name__)

# Things that obviously imply public, fresh, non-confidential information.
_WEB_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\b(latest|today|breaking|current price|stock price|news about)\b", re.I),
    re.compile(r"\b(weather|forecast)\b", re.I),
    re.compile(r"\bwho is the (ceo|president|prime minister) of\b", re.I),
    re.compile(r"\b(released?|launched?|announced?)\s+this (week|month|year)\b", re.I),
]

# Markers of a structured lookup that an internal API would answer better than docs.
_API_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\b(status|state) of (ticket|incident|deploy|build)\b", re.I),
    re.compile(r"\b(ticket|incident|jira|inc)[-\s]?\d+\b", re.I),
    re.compile(r"\b(pr|pull request)\s*#?\d+\b", re.I),
    re.compile(r"\bopen (bugs?|issues?|tickets?)\b", re.I),
]

# Mixed intent: enterprise question + external comparison
_HYBRID_HINTS: list[re.Pattern[str]] = [
    re.compile(r"\bcompare .* (industry|market|competitor)\b", re.I),
    re.compile(r"\bour .*(vs|versus) (industry|market)\b", re.I),
    re.compile(r"\bhow do (we|our company) compare\b", re.I),
]


def _llm_fallback(question: str) -> RouterDecision | None:
    """Optional LLM-based classification for queries that didn't match any rule.

    Gated on ``RAG_ROUTER_LLM_FALLBACK=true``.  When enabled, calls a small
    model (configurable via ``RAG_ROUTER_LLM_MODEL``) to classify intent.
    Returns None if the flag is off or the call fails.
    """
    s = get_settings()
    if not getattr(s, "rag_router_llm_fallback", False):
        return None
    # Plug in your preferred small classifier here.
    # Example (pseudo-code):
    #   label = openai.chat("classify as one of: glean/web/api/hybrid", question)
    #   return RouterDecision(route=Route(label), confidence=0.6, reason="llm_classifier")
    log.debug("router.llm_fallback.not_configured")
    return None


def route(question: str) -> RouterDecision:
    q = (question or "").strip()
    if not q:
        return RouterDecision(route=Route.REFUSE, confidence=1.0, reason="empty_question")

    for p in _API_PATTERNS:
        if p.search(q):
            return RouterDecision(route=Route.API, confidence=0.85, reason=f"api_rule:{p.pattern}")

    for p in _HYBRID_HINTS:
        if p.search(q):
            return RouterDecision(route=Route.HYBRID, confidence=0.7, reason=f"hybrid_rule:{p.pattern}")

    for p in _WEB_PATTERNS:
        if p.search(q):
            return RouterDecision(route=Route.WEB, confidence=0.8, reason=f"web_rule:{p.pattern}")

    # LLM fallback for ambiguous queries (off by default)
    llm_decision = _llm_fallback(q)
    if llm_decision is not None:
        return llm_decision

    return RouterDecision(route=Route.GLEAN, confidence=0.6, reason="default_glean")
