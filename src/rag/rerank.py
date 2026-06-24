"""Re-ranking.

Default: pass-through (Glean's native learned ranker is already high quality).
Optional: cross-encoder when `RAG_RERANK_ENABLED=true` and sentence-transformers is installed.
"""
from __future__ import annotations

from src.config import get_settings
from src.obs.tracing import get_logger

from .types import RetrievedChunk

log = get_logger(__name__)

_MODEL = None  # lazy


def _load_model():
    global _MODEL
    if _MODEL is not None:
        return _MODEL
    try:
        from sentence_transformers import CrossEncoder  # type: ignore[import-untyped]
    except ImportError:
        log.warning("rerank.disabled", reason="sentence-transformers not installed")
        return None
    _MODEL = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
    return _MODEL


def rerank(query: str, chunks: list[RetrievedChunk], *, top_k: int) -> list[RetrievedChunk]:
    if not get_settings().rag_rerank_enabled or not chunks:
        return chunks[:top_k]
    model = _load_model()
    if model is None:
        return chunks[:top_k]
    pairs = [(query, c.snippet or c.title) for c in chunks]
    scores = model.predict(pairs)
    for c, s in zip(chunks, scores, strict=False):
        c.score = float(s)
    ranked = sorted(chunks, key=lambda c: c.score, reverse=True)[:top_k]
    log.info("rerank.done", in_=len(chunks), out=len(ranked))
    return ranked
