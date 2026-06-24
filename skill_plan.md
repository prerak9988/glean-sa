# Skill Plan — Advanced RAG Enterprise Chatbot on Glean + MCP

> Source of truth for requirements: [requirements.md](requirements.md).
> This plan operationalizes the 11 advanced-RAG concerns called out by the user on top of the functional brief.

---

## 0. Framing & key assumption

Glean is **not** a vanilla vector DB. It is a managed enterprise search platform that already provides:

- Hybrid retrieval (BM25 lexical + dense semantic + learned ranker) out of the box via the **Search API**.
- Document-level **permissions/ACL** enforcement per user identity.
- A managed **Chat API** that does grounded generation with citations against the indexed corpus.
- An **Indexing API** that handles chunking, embedding, freshness, and dedup for us.

So the "advanced RAG" we are building is a **thin orchestration + governance layer** around Glean, not a re-implementation of retrieval. The 11 user requirements map cleanly to this layer:

| User requirement | Where it lives in this design |
| --- | --- |
| 1. Understand the data first | Phase 0 — data discovery via Search API |
| 2. Query routing | Phase 3 — router in front of MCP tools |
| 3. Hybrid (Vector / Web / API) | Phase 3 — router targets: Glean, Web, internal APIs |
| 4. BM25 + semantic + re-ranking | Phase 4 — Glean Search (native hybrid) + cross-encoder rerank |
| 5. Context compression | Phase 4 — extractive compressor before Chat call |
| 6. System instructions for grounded generation | Phase 5 — Chat API `messages` + tool params |
| 7. Guardrails (hallucination, PII, toxicity) | Phase 6 — pre + post filters |
| 8. 10s of thousands of docs, daily refresh | Phase 2 — incremental Indexing pipeline |
| 9. Observability | Phase 7 — LangSmith / OTel + structured logs |
| 10. "I don't know" + freshness | Phase 5 + Phase 6 groundedness check |
| 11. SOC 2 / audit / per-team permissions | Phase 8 — GCP controls + Glean ACLs |

---

## 1. High-level architecture

```mermaid
flowchart LR
    subgraph Client["MCP Client (Copilot / Claude / etc.)"]
        U[User question]
    end

    subgraph MCP["MCP Server (local, Python)"]
        T1[Tool: search]
        T2[Tool: chat]
    end

    subgraph Orchestrator["RAG Orchestrator (Python svc on Cloud Run)"]
        QR[Query Router]
        G[Guardrails: PII / Toxicity / Intent]
        RR[Re-ranker + Context Compressor]
        SYS[System-Prompt Builder]
        VAL[Groundedness Validator]
        OBS[Tracing / Metrics]
    end

    subgraph Sources["Routed Sources"]
        GS[Glean Search API]
        GC[Glean Chat API]
        WEB[Web Search Tool]
        API[Internal APIs]
    end

    subgraph Pipeline["Daily Ingest Pipeline (Cloud Run Job + Scheduler)"]
        SRC[Source connectors / GCS landing]
        TR[Normalize + ACL map]
        IDX[Glean Indexing API - bulk + incremental]
    end

    U --> T1 & T2
    T1 --> G --> QR
    T2 --> G --> QR
    QR -->|enterprise docs| GS
    QR -->|fresh public| WEB
    QR -->|structured| API
    GS --> RR --> SYS --> GC --> VAL --> OBS --> MCP
    WEB --> RR
    API --> RR
    Pipeline --> Glean[(Glean Index)]
    GS --- Glean
    GC --- Glean
```

---

## 2. Phase 0 — Data discovery (do this BEFORE coding)

Goal: understand what is already in the `interviewds` datasource so the routing + indexing design is grounded in reality, not guesses.

Concrete probes (Python script, throwaway):

1. **Datasource inventory** — call `GET /rest/api/v1/getdatasourceconfig` for `interviewds` to confirm schema, object types, permission model (`USERS` vs `GROUPS` vs `NONE`).
2. **Corpus size & shape** — `POST /rest/api/v1/search` with empty query + facet on `datasource` and `objecttype`; record doc count, top object types, avg snippet length.
3. **Sample retrievals** — run 10–15 representative queries (broad, narrow, acronym, multi-hop) and capture:
   - Result count, top-5 titles, snippet quality.
   - Whether `documentTracking` IDs are stable across re-runs (needed for incremental updates).
4. **Freshness probe** — re-index a single doc, then poll Search API to measure indexing latency. This sets the SLA contract for "daily refresh".
5. **Permissions probe** — index one doc with a restricted ACL, query as a different user/token, confirm it's filtered.

Output: `docs/data_profile.md` with the above. **No further design decision is made without this profile.**

---

## 3. Phase 1 — Repo & environment scaffold

```
glean-sa/
├── requirements.md
├── skill_plan.md                # this file
├── pyproject.toml               # uv / poetry, pinned versions
├── .env.example                 # GLEAN_* tokens, no secrets committed
├── src/
│   ├── glean_client/            # thin typed wrapper over Indexing/Search/Chat
│   ├── ingest/                  # daily pipeline, connectors, ACL mapping
│   ├── rag/
│   │   ├── router.py            # query routing
│   │   ├── retrievers/          # glean, web, api
│   │   ├── rerank.py            # cross-encoder
│   │   ├── compress.py          # context compression
│   │   ├── guardrails.py        # PII, toxicity, intent
│   │   ├── validator.py         # groundedness / citation check
│   │   └── prompts.py           # system instructions
│   ├── mcp_server/              # search + chat tools
│   └── obs/                     # tracing, metrics, audit log
├── scripts/
│   └── data_discovery.py        # Phase 0 probes
├── infra/
│   ├── terraform/               # Cloud Run, Scheduler, Secret Manager, VPC-SC
│   └── cloudbuild.yaml
└── tests/
    ├── unit/
    ├── eval/                    # ragas / promptfoo eval sets
    └── e2e/
```

Choices:
- **Python 3.11**, `uv` for deps, `pydantic` v2 for all I/O models, `httpx` for Glean calls, `tenacity` for retries.
- **Official MCP SDK** (`mcp` Python package) — single server, two tools.
- Secrets via **GCP Secret Manager** only; `.env` for local dev only.

---

## 4. Phase 2 — Indexing pipeline (10s of thousands, daily)

Requirements covered: #8 (scale), #10 (freshness), #11 (per-team ACLs).

Design:

- **Landing zone**: GCS bucket `gs://<proj>-rag-landing/` partitioned by `source/date=YYYY-MM-DD/`.
- **Connectors**: pluggable per source (Confluence, GDrive, SharePoint, custom). v1 ships with a "filesystem + GCS" connector to satisfy the sandbox brief.
- **Normalize step**: produce a canonical `Document` (id, title, body, url, updatedAt, owners, permissions, contentHash).
- **Change detection**: keep a small Firestore/SQLite manifest of `(docId → contentHash, lastIndexedAt)`. Only push docs whose hash changed → 10k docs/day is comfortable for the Indexing API's bulk endpoints.
- **API usage**:
  - Bulk first run: `/rest/api/v1/bulkindexdocuments` (paged, ~50 docs/batch, parallel with bounded concurrency).
  - Daily delta: `/rest/api/v1/indexdocuments` for changed docs + `/deletedocument` for tombstones.
  - Schedule via **Cloud Run Job + Cloud Scheduler** (cron, idempotent).
- **ACLs**: map each source's groups → Glean `permissions.allowedUsers` / `allowedGroups`. This is what gives us requirement #11 (multi-team) without any code in the chat path — Glean enforces it at query time using the end-user identity passed in the Search/Chat call.
- **Backpressure**: 429-aware retry with exponential backoff + jitter; dead-letter to GCS for manual replay.
- **Observability**: per-run summary doc (docs in / changed / indexed / failed / latency p50/p95) emitted to BigQuery for trend dashboards.

Acceptance: re-index of full corpus completes within the daily window with < 0.1% failure rate, and a changed doc is searchable within the SLA measured in Phase 0.

---

## 5. Phase 3 — Query routing (requirements #2, #3)

A small, deterministic router runs before any retrieval:

```python
class Route(StrEnum):
    GLEAN = "glean"      # enterprise docs (default)
    WEB   = "web"        # public, fresh, non-confidential
    API   = "api"        # structured lookups (status, tickets, metrics)
    HYBRID = "hybrid"    # fan-out + merge
```

Routing signal stack (cheap → expensive):

1. **Rule layer** — regex / keyword (`"current price of"`, `"status of ticket"`, `"latest news"`).
2. **Schema layer** — if the query names a known API entity (ticket id, SKU), force `API`.
3. **LLM classifier** — single small-model call (e.g. `gemini-1.5-flash`) that returns one of the enum values + confidence. Only invoked when rules don't fire.
4. **Fallback** — `HYBRID` (fan-out Glean + Web, merge by reranker score).

The router output, confidence, and chosen retrievers are logged on every call (feeds Phase 7).

---

## 6. Phase 4 — Retrieval, re-ranking, compression (requirements #4, #5)

- **Glean retriever**: `POST /rest/api/v1/search` with `pageSize=25`, `requestOptions.facetFilters` propagated from the router (e.g. datasource, objecttype), and the end-user identity for ACL enforcement. Glean's native hybrid (BM25 + semantic + learned ranker) satisfies the "precision + recall" intent of requirement #4 — **we do not reimplement BM25**.
- **Web retriever**: pluggable (Tavily / Bing / Google CSE). Tag results with `source=web`.
- **API retriever**: typed Python functions per integration; results coerced to the same `RetrievedChunk` schema.
- **Cross-encoder rerank**: `bge-reranker-base` (or Vertex AI ranker) over the union of retrieved chunks, keep top-K (K from config, default 8). This is the layer that justifies pulling more candidates upfront.
- **Context compression**: two-stage:
  1. **Extractive** — sentence-level relevance scoring against the query (keep sentences above threshold).
  2. **Deduplication** — MinHash / SimHash to drop near-duplicate paragraphs from the same source family (requirement #5).
- **Freshness preference** (requirement #10): when two chunks are near-tied on rerank score, prefer higher `updatedAt`. Stale-content guard: drop chunks whose `updatedAt` is older than a configurable TTL when the question contains time-sensitive markers ("current", "latest", "today").

---

## 7. Phase 5 — Grounded generation (requirements #6, #10)

- Call **Glean Chat API** (`/rest/api/v1/chat`) with:
  - The compressed context attached via `inclusions` / `messages` (whichever the API surface accepts for our token's permissions — verify in Phase 0).
  - A strict **system instruction** that requires:
    - Answer only from provided sources.
    - Cite every claim with `[n]` markers mapping to sources.
    - If sources are insufficient → respond with a fixed "I don't have enough information…" template and surface the closest related docs as suggestions.
    - No speculation, no general-knowledge filler.
  - `temperature ≤ 0.2` for factual mode; expose an override only for explicitly creative tools.
- For non-Glean routes (Web, API), call the same Chat API but with the retrieved context injected as user-supplied documents — keeps the generation surface uniform.

---

## 8. Phase 6 — Guardrails & validation (requirements #7, #10)

Two checkpoints:

**Pre-LLM (on user input)**
- **PII masking** — Microsoft Presidio (or GCP DLP) to redact obvious PII before logging/tracing. The original prompt still goes to Glean (needed for accurate retrieval) but never to logs.
- **Toxicity / abuse** — lightweight classifier (Perspective API or `detoxify`); block + return policy message above threshold.
- **Prompt-injection screen** — heuristic + small-model check for "ignore previous instructions" patterns in user input *and* in retrieved chunks (retrieved-doc injection is a real risk).

**Post-LLM (on model output)**
- **Groundedness check** — NLI model (e.g. `vectara/hallucination_evaluation_model` or a Gemini eval call) computes entailment between each cited sentence and its source chunk. If score < threshold → either (a) regenerate with stricter instructions, or (b) downgrade to the "insufficient information" response. This is the hard gate against requirement #10's "never hallucinate".
- **Citation completeness** — every non-trivial sentence must carry a `[n]`; otherwise rewrite.
- **PII in output** — second DLP pass on the answer before returning.

All guardrail decisions are emitted as structured events (Phase 7) for audit.

---

## 9. Phase 7 — MCP server

Single local server, two tools (per brief), but built on the orchestrator above so the tools are thin.

```python
@mcp.tool()
def search(query: str, top_n: int = 10, filters: dict | None = None) -> SearchResponse:
    """Glean Search with router + ACL pass-through. Returns docs + metadata."""

@mcp.tool()
def chat(question: str, conversation_id: str | None = None,
         route_hint: Route | None = None, max_sources: int = 5) -> ChatResponse:
    """Grounded answer with citations. Runs full guardrail + validation pipeline."""
```

- Transport: **stdio** for local Copilot / Claude Desktop use; **streamable-http** option exposed for hosted use.
- The MCP server **does not** hold Glean tokens directly in prod — it calls the orchestrator (Cloud Run) which holds tokens in Secret Manager. For the local demo it can read tokens from env.
- Returns shape includes `route`, `sources[]` (title, url, updatedAt, snippet, score), `groundedness_score`, `trace_id` — so the calling agent and human reviewer can see *why* the answer came out.

---

## 10. Phase 8 — Observability (requirement #9)

- **Tracing**: LangSmith (preferred — purpose-built for LLM apps) with OpenTelemetry export as a fallback. Every request gets one trace spanning: guardrails → router → retrievers → rerank → compress → chat → validator. Span attributes include token counts, latencies, route, model, doc IDs (hashed if sensitive).
- **Metrics** (Prometheus / Cloud Monitoring):
  - p50/p95/p99 latency per phase.
  - Retrieval recall@k vs an eval set.
  - Groundedness pass rate, "insufficient info" rate, guardrail block rate.
  - Indexing pipeline: docs/min, failure %, freshness lag.
  - $ per query (token cost + reranker cost).
- **Logs**: structured JSON to Cloud Logging; PII-redacted; 30-day hot / 1-year cold per SOC 2.
- **Alerting**: SLO-based — e.g. groundedness pass rate < 95% for 15m, or freshness lag > 26h, pages on-call.
- **Eval harness in CI**: `ragas` (faithfulness, answer relevancy, context precision/recall) + `promptfoo` for regression on a golden set. Blocks deploy on regressions.

---

## 11. Phase 9 — GCP deployment & SOC 2 (requirement #11)

- **Compute**: Cloud Run (orchestrator) + Cloud Run Job (indexer) + Cloud Scheduler. Min instances tuned for warm starts; concurrency-based autoscaling.
- **Network**: VPC-SC perimeter around Glean egress + Secret Manager + GCS + BigQuery. Private Google Access only.
- **Identity**: Workload Identity Federation; no JSON keys.
- **Secrets**: Secret Manager, rotated; CSI driver mounts at runtime.
- **Data**: GCS with CMEK, uniform bucket-level access, object versioning + lifecycle (cold after 30d, delete after 1y unless legal-hold).
- **Audit**: Cloud Audit Logs on all admin/data ops; per-query audit row to BigQuery (`user, route, doc_ids, groundedness, blocked_by_guardrail`).
- **Access**: IAM groups mapped to Glean groups; least privilege; break-glass account with 2-person approval.
- **SOC 2 controls checklist** (excerpt): change management via PR + required reviews; vulnerability scanning in CI (Trivy, `pip-audit`); annual access review; documented IR runbook; backup + restore drill of the indexing manifest.
- **Data residency**: pick a single GCP region matching the customer's Glean tenant region.

---

## 12. Phase 10 — Cost optimization

- Push as much retrieval work as possible into Glean (already paid for) instead of re-embedding.
- Cache (Redis / Memorystore) for: router classifications by normalized query, rerank scores for `(query_hash, doc_id)`, and final answers for FAQ-shaped queries (TTL keyed to source `updatedAt`).
- Use a small model for routing/classification, a larger one only for final generation.
- Batch indexing requests; use the Indexing API's bulk endpoints; only ship changed docs (hash-based).
- Budget alerts in GCP per environment.

---

## 13. Phase 11 — Testing / UAT

- **Unit**: each module mocked against recorded Glean responses (VCR.py).
- **Eval set**: 50–100 question/answer/expected-source triples derived from the Phase 0 corpus. Reported metrics: faithfulness, answer relevancy, context precision/recall, citation accuracy.
- **Adversarial set**: prompt-injection prompts, PII-leak prompts, out-of-corpus questions (must trigger "insufficient info"), stale-info questions (must prefer fresh doc).
- **Load**: k6 against the MCP HTTP transport at 2× expected peak; verify autoscaling + p95 budget.
- **Permission test**: two test users with disjoint ACLs; verify each one's chat answers cite only their permitted docs.

---

## 14. Open questions / risks (resolve early)

1. Does the supplied Client API Token permit attaching arbitrary inclusion docs to the Chat API, or only Glean-indexed ones? → answered in Phase 0.
2. Indexing latency SLA from the Indexing API under load — measured in Phase 0; if > a few hours we need a "recent docs" side-cache.
3. Glean's native reranker may make the cross-encoder redundant — A/B in Phase 4; drop it if no lift, for cost reasons.
4. Per-team permissions: confirm whether end-user identity is passed through the MCP client to the orchestrator (OIDC) or whether we must use a service-account model with explicit `actAs`.
5. Web-search vendor choice has compliance implications (data leaving the tenant) — flag for customer security review.

---

## 15. Deliverables

1. `scripts/data_discovery.py` + `docs/data_profile.md` (Phase 0 artifacts).
2. Working MCP server with `search` + `chat` tools, runnable locally against the sandbox tenant.
3. Indexing pipeline (Cloud Run Job) with a demo dataset of ≥ 50 docs covering at least 2 permission groups.
4. Orchestrator service with router, rerank, compression, guardrails, groundedness validator.
5. Terraform for the GCP footprint.
6. LangSmith dashboard + Cloud Monitoring SLOs.
7. Eval report (ragas + adversarial) on the golden set.
8. Short write-up: tradeoffs, assumptions, failure modes (maps directly to the brief's UAT section).
