"""Central settings, loaded from environment / .env."""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Glean tenant
    glean_instance: str = Field(default="sasandbox")
    glean_datasource: str = Field(default="interviewds")
    glean_indexing_token: str = Field(default="")
    glean_client_token: str = Field(default="")
    glean_act_as_email: str | None = None

    # Orchestrator
    rag_rerank_enabled: bool = False
    rag_groundedness_enabled: bool = True
    # Fraction of answer sentences that must be supported by retrieved chunks.
    # Increase toward 0.7 for stricter anti-hallucination; decrease toward 0.3
    # if you are seeing too many unnecessary "I don't know" refusals.
    rag_groundedness_threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    rag_pii_enabled: bool = True
    rag_max_sources: int = 5
    rag_top_k_retrieve: int = 15
    rag_top_k_after_rerank: int = 8

    # API server
    api_host: str = "127.0.0.1"
    api_port: int = 8000

    # Tracing
    langsmith_api_key: str | None = None
    langsmith_project: str | None = None

    @property
    def glean_base_url(self) -> str:
        return f"https://{self.glean_instance}-be.glean.com"

    @property
    def indexing_base_url(self) -> str:
        return f"{self.glean_base_url}/api/index/v1"

    @property
    def client_base_url(self) -> str:
        return f"{self.glean_base_url}/rest/api/v1"


@lru_cache
def get_settings() -> Settings:
    return Settings()
