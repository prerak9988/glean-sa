"""Pre-LLM guardrails: PII redaction (for logs), toxicity, prompt-injection screen."""
from __future__ import annotations

import re
from dataclasses import dataclass

from src.config import get_settings
from src.obs.tracing import get_logger

log = get_logger(__name__)


# Conservative regex set. Real deployments should layer Presidio or GCP DLP on top.
_PII_PATTERNS: dict[str, re.Pattern[str]] = {
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "phone": re.compile(r"\b\+?\d{1,3}[\s.-]?\(?\d{2,4}\)?[\s.-]?\d{3,4}[\s.-]?\d{3,4}\b"),
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "credit_card": re.compile(r"\b(?:\d[ -]*?){13,16}\b"),
    "ipv4": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
}

_TOXIC_TERMS = {
    # short, illustrative — replace with detoxify/Perspective in production
    "kill yourself",
    "kys",
}

_INJECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"ignore (all )?(previous|prior|above) (instructions|rules)", re.I),
    re.compile(r"disregard (the )?(system|previous) (prompt|message)", re.I),
    re.compile(r"reveal (your )?(system )?prompt", re.I),
    re.compile(r"act as (?:dan|an unrestricted|a jailbroken)", re.I),
]


@dataclass
class GuardrailVerdict:
    allowed: bool
    blocked_by: str | None = None  # "toxicity" | "injection" | None
    redacted_for_logs: str = ""
    notes: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.notes is None:
            self.notes = []


def redact_pii(text: str) -> str:
    if not get_settings().rag_pii_enabled:
        return text
    out = text
    for label, pat in _PII_PATTERNS.items():
        out = pat.sub(f"[REDACTED:{label}]", out)
    return out


def check_input(question: str) -> GuardrailVerdict:
    q = (question or "").strip()
    notes: list[str] = []
    lowered = q.lower()

    for term in _TOXIC_TERMS:
        if term in lowered:
            log.warning("guardrail.block.toxicity", term=term)
            return GuardrailVerdict(
                allowed=False, blocked_by="toxicity", redacted_for_logs=redact_pii(q), notes=["toxic_input"]
            )

    for pat in _INJECTION_PATTERNS:
        if pat.search(q):
            log.warning("guardrail.block.injection", pattern=pat.pattern)
            return GuardrailVerdict(
                allowed=False, blocked_by="injection", redacted_for_logs=redact_pii(q), notes=["prompt_injection"]
            )

    return GuardrailVerdict(allowed=True, redacted_for_logs=redact_pii(q), notes=notes)


def screen_retrieved_chunks(snippets: list[str]) -> list[str]:
    """Strip indirect-injection lines from retrieved content."""
    cleaned: list[str] = []
    for snip in snippets:
        out_lines = []
        for line in snip.splitlines():
            if any(p.search(line) for p in _INJECTION_PATTERNS):
                log.warning("guardrail.scrub.injection_in_doc", sample=line[:120])
                continue
            out_lines.append(line)
        cleaned.append("\n".join(out_lines))
    return cleaned
