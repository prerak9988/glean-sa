"""Glean Indexing API client.

Endpoints used:
- POST /api/index/v1/indexdocument        (single)
- POST /api/index/v1/indexdocuments       (bulk small)
- POST /api/index/v1/deletedocument
- POST /api/index/v1/getdatasourceconfig
"""
from __future__ import annotations

from typing import Any, Iterable

from src.config import get_settings

from .base import BaseGleanClient


class IndexingClient(BaseGleanClient):
    def __init__(self) -> None:
        s = get_settings()
        super().__init__(s.indexing_base_url, s.glean_indexing_token)
        self._datasource = s.glean_datasource

    # --- single doc ---
    def index_document(self, document: dict[str, Any]) -> dict[str, Any]:
        return self._post("/indexdocument", {"document": document})

    # --- bulk (small batches; for huge corpora use bulkindexdocuments paging) ---
    def index_documents(self, documents: Iterable[dict[str, Any]]) -> dict[str, Any]:
        return self._post("/indexdocuments", {"documents": list(documents)})

    def delete_document(self, doc_id: str) -> dict[str, Any]:
        return self._post(
            "/deletedocument",
            {"datasource": self._datasource, "id": doc_id},
        )

    def index_group(self, group_name: str) -> dict[str, Any]:
        """Create or upsert a group on the datasource. Must be called before any
        document references the group in its ACL."""
        return self._post(
            "/indexgroup",
            {"datasource": self._datasource, "group": {"name": group_name}},
        )

    def get_datasource_config(self) -> dict[str, Any]:
        return self._post("/getdatasourceconfig", {"datasource": self._datasource})

    # --- helpers ---
    def build_document(
        self,
        *,
        doc_id: str,
        title: str,
        body_text: str,
        view_url: str,
        updated_at_epoch: int,
        object_type: str = "Article",
        author_email: str | None = None,
        allow_anonymous: bool = True,
        allowed_users: list[str] | None = None,
        allowed_groups: list[str] | None = None,
    ) -> dict[str, Any]:
        """Build a Glean document payload consistent with the Indexing API schema."""
        permissions: dict[str, Any] = {"allowAnonymousAccess": allow_anonymous}
        if allowed_users:
            permissions["allowedUsers"] = [{"email": u, "datasourceUserId": u} for u in allowed_users]
            permissions["allowAnonymousAccess"] = False
        if allowed_groups:
            # Glean accepts allowedGroups as a plain string array (group names
            # already declared on the datasource via /indexgroup).
            permissions["allowedGroups"] = list(allowed_groups)
            permissions["allowAnonymousAccess"] = False

        doc: dict[str, Any] = {
            "id": doc_id,
            "datasource": self._datasource,
            "objectType": object_type,
            "title": title,
            "viewURL": view_url,
            "updatedAt": updated_at_epoch,
            "body": {"mimeType": "text/plain", "textContent": body_text},
            "permissions": permissions,
        }
        if author_email:
            doc["author"] = {"email": author_email}
        return doc
