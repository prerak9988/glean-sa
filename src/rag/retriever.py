"""Retriever adapters. Glean (primary) + DuckDuckGo web (for WEB/HYBRID routes)."""
from __future__ import annotations

from typing import Any

from src.config import get_settings
from src.glean_client import SearchClient
from src.obs.tracing import get_logger

from .types import RetrievedChunk

log = get_logger(__name__)


def _snippet_from_result(item: dict[str, Any]) -> str:
    """Best-effort snippet extraction across Glean search result shapes."""
    parts: list[str] = []
    for s in item.get("snippets", []) or []:
        if isinstance(s, dict):
            t = s.get("snippet") or s.get("text") or ""
            if t:
                parts.append(t)
        elif isinstance(s, str):
            parts.append(s)
    # Some payloads use `clusteredResults[].snippets`
    if not parts:
        for cr in item.get("clusteredResults", []) or []:
            for s in cr.get("snippets", []) or []:
                t = s.get("snippet") if isinstance(s, dict) else s
                if t:
                    parts.append(t)
    return " … ".join(p.strip() for p in parts if p.strip())[:1200]


def _doc_meta(item: dict[str, Any]) -> tuple[str, str, str, int | None]:
    doc = item.get("document") or {}
    doc_id = doc.get("id") or item.get("trackingToken") or ""
    title = doc.get("title") or item.get("title") or "(untitled)"
    url = doc.get("url") or item.get("url") or ""
    meta = doc.get("metadata") or {}
    updated = meta.get("updatedAt") or meta.get("updateTime") or doc.get("updatedAt")
    try:
        updated_int = int(updated) if updated is not None else None
    except (TypeError, ValueError):
        updated_int = None
    return doc_id, title, url, updated_int


def retrieve_glean(query: str, *, top_k: int, act_as: str | None = None) -> list[RetrievedChunk]:
    s = get_settings()
    with SearchClient(act_as=act_as) as client:
        resp = client.search(query, page_size=top_k, datasources=[s.glean_datasource])
    results = resp.get("results", []) or []
    chunks: list[RetrievedChunk] = []
    for r in results:
        doc_id, title, url, updated = _doc_meta(r)
        chunks.append(
            RetrievedChunk(
                doc_id=doc_id,
                title=title,
                url=url,
                snippet=_snippet_from_result(r) or title,
                source="glean",
                updated_at_epoch=updated,
                score=float(r.get("score") or 0.0),
            )
        )
    log.info("retrieve.glean", query=query[:80], n=len(chunks))
    return chunks


def retrieve_web(query: str, *, top_k: int, act_as: str | None = None) -> list[RetrievedChunk]:  # noqa: ARG001
    """Live web search via DuckDuckGo (no API key required).

    Used for Route.WEB (fresh/public information) and the web leg of Route.HYBRID.
    Falls back gracefully if the package is not installed.
    """
    try:
        try:
            from ddgs import DDGS  # package renamed from duckduckgo_search to ddgs
        except ImportError:
            from duckduckgo_search import DDGS  # fallback for older installs
    except ImportError:
        log.warning("retrieve.web.ddgs_not_installed", hint="pip install duckduckgo-search")
        return []

    chunks: list[RetrievedChunk] = []
    try:
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=top_k):
                chunks.append(
                    RetrievedChunk(
                        doc_id=r.get("href", ""),
                        title=r.get("title", "(web result)"),
                        url=r.get("href", ""),
                        snippet=r.get("body", ""),
                        source="web",
                        score=0.0,
                    )
                )
    except Exception as exc:  # noqa: BLE001
        log.warning("retrieve.web.failed", error=str(exc)[:200])
    log.info("retrieve.web", query=query[:80], n=len(chunks))
    return chunks


def retrieve_api(query: str, *, top_k: int, act_as: str | None = None) -> list[RetrievedChunk]:  # noqa: ARG001
    """Stub for structured API lookups (e.g. JIRA ticket status).

    Production swap-in: call the internal ticketing / CMDB API here.
    The router directs here only when the query matches an API_PATTERN
    (e.g. "status of INC-1234") — so by the time we reach this function
    the query is always a structured lookup, not a conversational question.
    """
    log.warning("retrieve.api.stub", query=query[:80])
    return []
