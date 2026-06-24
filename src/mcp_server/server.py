"""Local MCP server exposing two tools: search, chat.

Run:
    python -m src.mcp_server.server

Then point an MCP-compatible client (Copilot, Claude Desktop, etc.) at this
process over stdio.
"""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from src.config import get_settings
from src.obs.tracing import get_logger
from src.rag import orchestrator

log = get_logger(__name__)

mcp = FastMCP(
    name="glean-sa",
    instructions=(
        "Tools for grounded enterprise search and chat over the Glean 'interviewds' "
        "datasource. Use `search` to discover relevant documents and `chat` for a "
        "grounded, cited answer. Never paraphrase chat answers as your own — always "
        "preserve the citations."
    ),
)


@mcp.tool()
def search(query: str, top_n: int = 10) -> dict[str, Any]:
    """Search the Glean index and return the top documents with metadata.

    Args:
        query: free-text search query.
        top_n: maximum number of documents to return (1-25).
    """
    top_n = max(1, min(int(top_n or 10), 25))
    sources = orchestrator.search(query, top_n=top_n)
    return {
        "query": query,
        "datasource": get_settings().glean_datasource,
        "count": len(sources),
        "results": [s.model_dump() for s in sources],
    }


@mcp.tool()
def chat(question: str, chat_id: str | None = None) -> dict[str, Any]:
    """Answer a natural-language question grounded in the Glean corpus.

    Args:
        question: user's natural-language question.
        chat_id: optional Glean conversation id to continue a multi-turn chat.
    """
    result = orchestrator.chat(question, chat_id=chat_id)
    return result.model_dump()


def main() -> None:
    log.info("mcp.server.start", instance=get_settings().glean_instance)
    mcp.run()


if __name__ == "__main__":
    main()
