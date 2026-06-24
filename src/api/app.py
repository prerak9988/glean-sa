"""FastAPI app: serves the chat frontend and the /api endpoints."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from src.config import get_settings
from src.obs.tracing import get_logger
from src.rag import orchestrator
from src.rag.types import ChatResult, Source

log = get_logger(__name__)

ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = ROOT / "frontend"

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Glean SA — Advanced RAG Chatbot", version="0.2.0")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    chat_id: str | None = None
    # The authenticated end-user's email.  When supplied, forwarded to Glean as
    # X-Glean-ActAs so that Glean enforces per-user ACLs rather than running
    # every request as the service account.  Required for multi-team deployments.
    user_email: str | None = Field(default=None, description="End-user email for per-user ACL enforcement")


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_n: int = Field(default=10, ge=1, le=25)
    user_email: str | None = Field(default=None, description="End-user email for per-user ACL enforcement")


class SearchResponse(BaseModel):
    query: str
    count: int
    results: list[Source]


@app.get("/healthz")
def healthz() -> dict[str, str]:
    s = get_settings()
    return {
        "status": "ok",
        "instance": s.glean_instance,
        "datasource": s.glean_datasource,
        "indexing_token_set": "yes" if s.glean_indexing_token else "no",
        "client_token_set": "yes" if s.glean_client_token else "no",
    }


@app.post("/api/chat", response_model=ChatResult)
@limiter.limit("30/minute")
def api_chat(request: Request, req: ChatRequest) -> ChatResult:
    try:
        return orchestrator.chat(req.question, chat_id=req.chat_id, user_email=req.user_email)
    except Exception as e:  # noqa: BLE001
        log.error("api.chat.failed", error=str(e))
        raise HTTPException(status_code=502, detail=f"chat failed: {e}") from e


@app.post("/api/search", response_model=SearchResponse)
@limiter.limit("60/minute")
def api_search(request: Request, req: SearchRequest) -> SearchResponse:
    try:
        sources = orchestrator.search(req.query, top_n=req.top_n, user_email=req.user_email)
        return SearchResponse(query=req.query, count=len(sources), results=sources)
    except Exception as e:  # noqa: BLE001
        log.error("api.search.failed", error=str(e))
        raise HTTPException(status_code=502, detail=f"search failed: {e}") from e


# --- Frontend ---
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(FRONTEND_DIR / "index.html")


def main() -> None:
    import uvicorn

    s = get_settings()
    uvicorn.run("src.api.app:app", host=s.api_host, port=s.api_port, reload=False)


if __name__ == "__main__":
    main()
