"""Post-LLM groundedness validator.

Heuristic by design: we measure how much of the answer is supported by the
retrieved snippets via token overlap. This is a cheap "smoke" check, not a true
NLI model. It catches the common failure modes (entirely fabricated answers,
answers that ignore the retrieved context) without adding a model dependency.

Replace `score_groundedness` with an NLI model (e.g. vectara HHEM) when
`RAG_GROUNDEDNESS_ENABLED=true` and the dependency is acceptable.
"""
from __future__ import annotations

import re
from collections import Counter

from src.config import get_settings
from src.obs.tracing import get_logger

from .types import RetrievedChunk

log = get_logger(__name__)

_STOP = {
    "the", "a", "an", "and", "or", "but", "if", "of", "to", "in", "on", "for", "with",
    "is", "are", "was", "were", "be", "been", "being", "this", "that", "these", "those",
    "it", "its", "as", "at", "by", "from", "we", "you", "they", "i", "me", "our", "your",
    "their", "do", "does", "did", "has", "have", "had", "can", "may", "will", "would",
    "should", "must", "not", "no", "so", "than", "then", "there", "here", "into", "over",
    "under", "about", "per", "via", "any", "all", "some",
}

_WORD = re.compile(r"[a-zA-Z][a-zA-Z0-9'-]+")
_SENT = re.compile(r"(?<=[.!?])\s+")

# Phrases that legitimately admit ignorance — never penalize these.
_REFUSAL_MARKERS = (
    "i don't have enough information",
    "i do not have enough information",
    "insufficient information",
    "i couldn't find",
    "i could not find",
)


def _tokens(text: str) -> Counter[str]:
    return Counter(w.lower() for w in _WORD.findall(text) if w.lower() not in _STOP and len(w) > 2)


def score_groundedness(answer: str, chunks: list[RetrievedChunk]) -> float:
    """Return a score in [0, 1] reflecting how grounded the answer is in the chunks."""
    a = (answer or "").strip()
    if not a:
        return 0.0
    if any(m in a.lower() for m in _REFUSAL_MARKERS):
        return 1.0  # refusal is always grounded
    if not chunks:
        return 0.0

    corpus_tokens: Counter[str] = Counter()
    for c in chunks:
        corpus_tokens.update(_tokens(c.snippet))
        corpus_tokens.update(_tokens(c.title))

    sentences = [s for s in _SENT.split(a) if s.strip()]
    if not sentences:
        return 0.0

    supported = 0
    for sent in sentences:
        st = _tokens(sent)
        if not st:
            supported += 1  # nothing to support
            continue
        overlap = sum(min(st[k], corpus_tokens[k]) for k in st)
        coverage = overlap / sum(st.values())
        if coverage >= 0.4:
            supported += 1
    return supported / len(sentences)


def validate(answer: str, chunks: list[RetrievedChunk]) -> tuple[float, bool]:
    """Returns (score, passes).

    The threshold is configurable via ``RAG_GROUNDEDNESS_THRESHOLD`` (default 0.5).
    Raise it toward 0.7 for stricter anti-hallucination; lower it toward 0.3 if
    too many legitimate answers are being refused.
    """
    s = get_settings()
    if not s.rag_groundedness_enabled:
        return 1.0, True
    score = score_groundedness(answer, chunks)
    passes = score >= s.rag_groundedness_threshold
    log.info("validator.groundedness", score=round(score, 3), passes=passes,
             threshold=s.rag_groundedness_threshold)
    return score, passes


INSUFFICIENT_INFO_REPLY = (
    "I don't have enough information in the indexed documents to answer that confidently. "
    "Here are the closest documents I found — please verify or rephrase your question."
)
