"""Structured logging + tracing setup.

Console-pretty in dev, JSON in prod. LangSmith hook is opt-in via env.
"""
from __future__ import annotations

import logging
import os
import sys
import time
import uuid
from contextlib import contextmanager
from typing import Any, Iterator

import structlog


def _configure() -> None:
    timestamper = structlog.processors.TimeStamper(fmt="iso", utc=True)
    shared = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        timestamper,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    if sys.stderr.isatty():
        renderer: Any = structlog.dev.ConsoleRenderer(colors=True)
    else:
        renderer = structlog.processors.JSONRenderer()

    structlog.configure(
        processors=[*shared, renderer],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, os.environ.get("LOG_LEVEL", "INFO").upper(), logging.INFO)
        ),
        cache_logger_on_first_use=True,
    )


_configure()


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)


@contextmanager
def span(name: str, **attrs: Any) -> Iterator[dict[str, Any]]:
    """Tiny in-process span. Logs start/end with duration.

    Returns a mutable dict so caller can attach attrs during execution.
    """
    log = get_logger("trace")
    sid = uuid.uuid4().hex[:8]
    bag: dict[str, Any] = dict(attrs)
    start = time.perf_counter()
    log.debug("span.start", span=name, sid=sid, **bag)
    try:
        yield bag
    except Exception as e:
        dur_ms = int((time.perf_counter() - start) * 1000)
        log.error("span.error", span=name, sid=sid, dur_ms=dur_ms, error=str(e), **bag)
        raise
    else:
        dur_ms = int((time.perf_counter() - start) * 1000)
        log.info("span.end", span=name, sid=sid, dur_ms=dur_ms, **bag)
