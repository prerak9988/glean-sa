"""RAG orchestrator: guardrails -> router -> retrieve -> rerank -> compress -> chat -> validate."""
from __future__ import annotations

import uuid

from src.config import get_settings
from src.glean_client import ChatClient
from src.obs.tracing import get_logger, span

from . import compress as compress_mod
from . import guardrails, rerank, retriever, router, validator
from .prompts import SYSTEM_INSTRUCTION
from .types import ChatResult, RetrievedChunk, Route, Source

log = get_logger(__name__)


def _to_sources(chunks: list[RetrievedChunk], limit: int) -> list[Source]:
    return [
        Source(
            title=c.title,
            url=c.url,
            snippet=c.snippet,
            updated_at_epoch=c.updated_at_epoch,
            score=c.score,
        )
        for c in chunks[:limit]
    ]


def _retrieve_for_route(route_: Route, query: str, top_k: int, act_as: str | None = None) -> list[RetrievedChunk]:
    if route_ == Route.GLEAN:
        return retriever.retrieve_glean(query, top_k=top_k, act_as=act_as)
    if route_ == Route.WEB:
        return retriever.retrieve_web(query, top_k=top_k)
    if route_ == Route.API:
        return retriever.retrieve_api(query, top_k=top_k)
    if route_ == Route.HYBRID:
        a = retriever.retrieve_glean(query, top_k=top_k, act_as=act_as)
        b = retriever.retrieve_web(query, top_k=top_k)
        return a + b
    return []


def search(query: str, *, top_n: int = 10, user_email: str | None = None) -> list[Source]:
    """Direct search endpoint (no LLM). Used by the MCP `search` tool."""
    verdict = guardrails.check_input(query)
    if not verdict.allowed:
        return []
    chunks = retriever.retrieve_glean(query, top_k=top_n, act_as=user_email)
    return _to_sources(chunks, top_n)


def chat(question: str, *, chat_id: str | None = None, user_email: str | None = None) -> ChatResult:
    """Full RAG pipeline. Used by the MCP `chat` tool and the FastAPI endpoint.

    user_email — the authenticated end-user's email address.  When provided it is
    forwarded to Glean as ``X-Glean-ActAs`` so that Glean enforces per-user ACLs
    (group memberships declared at index time) rather than running as the service
    account.  This is the correct multi-tenant pattern per developers.glean.com.
    """
    s = get_settings()
    trace_id = uuid.uuid4().hex[:12]
    log.info("orchestrator.start", trace_id=trace_id, q_len=len(question or ""))

    # 1) Pre-LLM guardrails
    with span("guardrails.input", trace_id=trace_id):
        verdict = guardrails.check_input(question)
    if not verdict.allowed:
        return ChatResult(
            answer="Your request was blocked by safety guardrails.",
            sources=[],
            route=Route.REFUSE,
            blocked_by_guardrail=verdict.blocked_by,
            trace_id=trace_id,
        )

    # 2) Route
    with span("router.decide", trace_id=trace_id) as bag:
        decision = router.route(question)
        bag["route"] = decision.route.value
        bag["confidence"] = decision.confidence
    log.info("orchestrator.route", trace_id=trace_id, route=decision.route.value, reason=decision.reason)

    # 3) Retrieve (oversample)
    with span("retriever.run", trace_id=trace_id, route=decision.route.value) as bag:
        raw_chunks = _retrieve_for_route(decision.route, question, s.rag_top_k_retrieve, act_as=user_email)
        bag["n_raw"] = len(raw_chunks)

    if not raw_chunks:
        return ChatResult(
            answer=validator.INSUFFICIENT_INFO_REPLY,
            sources=[],
            route=decision.route,
            groundedness_score=1.0,
            trace_id=trace_id,
        )

    # 4) Rerank
    with span("rerank", trace_id=trace_id) as bag:
        reranked = rerank.rerank(question, raw_chunks, top_k=s.rag_top_k_after_rerank)
        bag["n_after"] = len(reranked)

    # 5) Scrub indirect prompt-injection from retrieved snippets, then compress
    cleaned_snips = guardrails.screen_retrieved_chunks([c.snippet for c in reranked])
    for c, snip in zip(reranked, cleaned_snips, strict=False):
        c.snippet = snip

    with span("compress", trace_id=trace_id) as bag:
        compressed = compress_mod.compress(reranked)
        bag["n_after"] = len(compressed)

    # 6) Generate via Glean Chat API (which itself retrieves from Glean — we pass
    #    the same question + system instructions; Glean's grounded chat will return
    #    citations alongside).
    with span("chat.glean", trace_id=trace_id):
        with ChatClient(act_as=user_email) as chat_client:
            resp = chat_client.chat(
                question,
                chat_id=chat_id,
                system_instruction=SYSTEM_INSTRUCTION,
                restrict_to_datasource=True,
            )
            answer, _ = ChatClient.extract_answer(resp)

    # 7) Validate groundedness against our (independently retrieved) compressed context.
    with span("validator.groundedness", trace_id=trace_id) as bag:
        score, passes = validator.validate(answer, compressed)
        bag["score"] = round(score, 3)
        bag["passes"] = passes

    if not passes or not answer:
        log.warning("orchestrator.groundedness_fail", trace_id=trace_id, score=score)
        return ChatResult(
            answer=validator.INSUFFICIENT_INFO_REPLY,
            sources=_to_sources(compressed, s.rag_max_sources),
            route=decision.route,
            groundedness_score=score,
            trace_id=trace_id,
        )

    return ChatResult(
        answer=answer,
        sources=_to_sources(compressed, s.rag_max_sources),
        route=decision.route,
        groundedness_score=score,
        trace_id=trace_id,
    )
