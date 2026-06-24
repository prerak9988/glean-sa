"""Glean Chat API client (POST /rest/api/v1/chat)."""
from __future__ import annotations

from typing import Any

from src.config import get_settings

from .base import BaseGleanClient


class ChatClient(BaseGleanClient):
    def __init__(self, *, act_as: str | None = None) -> None:
        s = get_settings()
        # Per-request user identity takes precedence over the static fallback in settings.
        # Pass the authenticated end-user's email so Glean enforces ACLs correctly.
        resolved_act_as = act_as or s.glean_act_as_email
        super().__init__(s.client_base_url, s.glean_client_token, act_as=resolved_act_as)
        self._datasource = s.glean_datasource

    def chat(
        self,
        question: str,
        *,
        chat_id: str | None = None,
        system_instruction: str | None = None,
        restrict_to_datasource: bool = True,
    ) -> dict[str, Any]:
        fragments: list[dict[str, Any]] = []
        if system_instruction:
            fragments.append({"text": f"[SYSTEM]\n{system_instruction}\n[/SYSTEM]\n\n"})
        fragments.append({"text": question})

        payload: dict[str, Any] = {
            "messages": [{"author": "USER", "fragments": fragments}],
            "agentConfig": {"agent": "DEFAULT", "mode": "DEFAULT"},
        }
        if chat_id:
            payload["chatId"] = chat_id
        if restrict_to_datasource:
            payload["inclusions"] = {"datasources": [self._datasource]}
        return self._post("/chat", payload)

    @staticmethod
    def extract_answer(response: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
        """Parse a Glean Chat response into (answer_text, citations[])."""
        text_parts: list[str] = []
        citations: list[dict[str, Any]] = []
        for msg in response.get("messages", []):
            if msg.get("author") != "GLEAN_AI":
                continue
            for frag in msg.get("fragments", []):
                if "text" in frag:
                    text_parts.append(frag["text"])
                if "citation" in frag:
                    citations.append(frag["citation"])
            # some payloads place citations at message level
            for c in msg.get("citations", []) or []:
                citations.append(c)
        return ("".join(text_parts).strip(), citations)
