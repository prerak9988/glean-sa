"""Glean Search API client (POST /rest/api/v1/search)."""
from __future__ import annotations

from typing import Any

from src.config import get_settings

from .base import BaseGleanClient


class SearchClient(BaseGleanClient):
    def __init__(self, *, act_as: str | None = None) -> None:
        s = get_settings()
        # Per-request user identity takes precedence over the static fallback in settings.
        # Pass the authenticated end-user's email so Glean enforces ACLs correctly.
        resolved_act_as = act_as or s.glean_act_as_email
        super().__init__(s.client_base_url, s.glean_client_token, act_as=resolved_act_as)
        self._datasource = s.glean_datasource

    def search(
        self,
        query: str,
        *,
        page_size: int = 10,
        datasources: list[str] | None = None,
        facet_filters: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "query": query,
            "pageSize": page_size,
            "requestOptions": {
                "datasourcesFilter": datasources or [self._datasource],
            },
        }
        if facet_filters:
            payload["requestOptions"]["facetFilters"] = facet_filters
        return self._post("/search", payload)
