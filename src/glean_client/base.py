"""Shared HTTP helpers for Glean REST clients."""
from __future__ import annotations

from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from src.obs.tracing import get_logger

log = get_logger(__name__)


class GleanAPIError(RuntimeError):
    def __init__(self, status: int, body: str, url: str) -> None:
        super().__init__(f"Glean API {status} on {url}: {body[:500]}")
        self.status = status
        self.body = body
        self.url = url


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, httpx.TransportError):
        return True
    if isinstance(exc, GleanAPIError) and exc.status in (408, 425, 429, 500, 502, 503, 504):
        return True
    return False


class BaseGleanClient:
    """Thin wrapper around httpx with auth + retries + structured logging."""

    def __init__(self, base_url: str, token: str, *, act_as: str | None = None, timeout: float = 30.0) -> None:
        if not token:
            raise ValueError("Glean token is required")
        self._base_url = base_url.rstrip("/")
        self._client = httpx.Client(
            base_url=self._base_url,
            timeout=timeout,
            headers=self._default_headers(token, act_as),
        )

    @staticmethod
    def _default_headers(token: str, act_as: str | None) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if act_as:
            # Glean's act-as header for impersonating an end user (ACL enforcement)
            headers["X-Glean-ActAs"] = act_as
        return headers

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "BaseGleanClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    @retry(
        retry=retry_if_exception_type((httpx.TransportError, GleanAPIError)),
        wait=wait_exponential_jitter(initial=0.5, max=8.0),
        stop=stop_after_attempt(4),
        reraise=True,
    )
    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        url = path if path.startswith("http") else path
        log.debug("glean.request", path=path)
        resp = self._client.post(url, json=payload)
        if resp.status_code >= 400:
            # User tokens don't support X-Glean-ActAs — strip and retry once.
            if resp.status_code == 400 and "Header not allowed for user tokens" in resp.text:
                log.warning("glean.act_as_not_supported", note="Retrying without X-Glean-ActAs")
                self._client.headers.pop("X-Glean-ActAs", None)
                resp = self._client.post(url, json=payload)
                if resp.status_code < 400:
                    if not resp.content:
                        return {}
                    return resp.json()
            err = GleanAPIError(resp.status_code, resp.text, str(resp.request.url))
            if _is_retryable(err):
                log.warning("glean.retryable_error", status=resp.status_code, path=path)
                raise err
            raise err
        if not resp.content:
            return {}
        return resp.json()
