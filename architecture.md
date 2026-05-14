# Mortgage MCP Enterprise — Architecture

**Design reference:** Session / parent design id `09dedd14-139e-4a36-b852-c6f1da882dd4` (enterprise mortgage MCP design brief). This file describes the **as-built** repository layout and runtime behavior.

---

## 1. Purpose

Deliver a **banking-style mortgage assist** stack: deterministic eligibility, DTI/LTV, EMI, amortization, escrow, refinance, and risk heuristics **driven by versioned JSON metadata**, plus **RAG** (FAISS + Google Gemini) for policy search and grounded Q&A. Expose the same capabilities over **REST (FastAPI)** and **MCP** (stdio and Streamable HTTP via FastMCP) for AI clients and integrators.

---

## 2. High-level architecture

```text
                    ┌─────────────────────┐
                    │  Clients / Agents │
                    └──────────┬──────────┘
           REST /api/v1       │   MCP stdio + Streamable HTTP (/mcp)
                               ▼
┌──────────────────────────────────────────────────────────────┐
│  mortgage_platform.main:app (FastAPI)                        │
│  • DomainError → 422 JSON                                    │
│  • OTEL hooks (optional OTLP) • Prometheus /metrics          │
└───────────────┬──────────────────────────────┬──────────────┘
                │                              │
        ┌───────▼────────┐              ┌──────▼───────┐
        │  API routers   │              │ MCP server │
        │  v1/*          │              │ mcp/server │
        └───────┬────────┘              └──────┬─────┘
                │                                │
                └────────────┬───────────────────┘
                             ▼
        ┌────────────────────────────────────────────┐
        │  domain/services (pure rules + math)       │
        │  infra/metadata_service (JSON metadata)    │
        │  rag/* (Gemini + FAISS)                    │
        └────────────────────────────────────────────┘
```

**Principle:** Numeric and pass/fail outcomes come from **code + metadata**, not from unconstrained LLM text. LLM use is limited to **narrative** (underwriting summary) and **RAG Q&A** with retrieval context.

---

## 3. Repository layout

| Area | Path | Role |
|------|------|------|
| Application entry | `src/mortgage_platform/main.py` | FastAPI app, lifespan, v1 router mount, health/metrics |
| CLI | `src/mortgage_platform/cli.py` | `mortgage-api` → Uvicorn |
| Config | `src/mortgage_platform/core/config.py` | Pydantic `Settings` / env |
| DI / settings | `api/deps.py` | `SettingsDep` (`Annotated[Settings, Depends(get_settings)]`) for routes that inject settings |
| Domain models | `src/mortgage_platform/domain/models/` | Request/response Pydantic models |
| Domain services | `src/mortgage_platform/domain/services/` | Calculator, validation, eligibility, risk, refinance, escrow, rates, underwriting |
| Metadata | `src/mortgage_platform/infra/metadata_service.py` | Load `metadata/*.json` |
| RAG | `src/mortgage_platform/rag/` | Gemini client, FAISS store, `RagService`, `ingest_cli` |
| MCP | `src/mortgage_platform/mcp/server.py`, `mcp/invoke.py` | FastMCP tools + shared dispatch for HTTP bridge |
| API v1 | `src/mortgage_platform/api/v1/` | Routers per bounded context |
| Policies corpus | `policies/*.md` | Ingested into FAISS for RAG |
| Rate/rules data | `metadata/*.json` | Versioned thresholds and rate sheet |
| Deploy | `Dockerfile`, `openshift/` | Container + OpenShift manifests |
| Tests | `tests/` | Unit tests for calculator and DTI |

---

## 4. API surface (`/api/v1`)

| Router | Prefix | Notes |
|--------|--------|--------|
| `mortgage` | `/mortgage` | Calculate, EMI, amortization, refinance, escrow, **GET rates** |
| `customers` | `/customers` | Mock customer list from metadata |
| `loans` | `/loans` | DTI/LTV validation, eligibility |
| `underwriting` | `/underwriting` | Risk assessment, async underwriting summary |
| `rag` | `/rag` | Semantic search and Q&A |
| `mcp_bridge` | `/mcp` (under `/api/v1`) | `POST .../mcp/tools/{tool_name}/invoke` → same handlers as MCP (JSON REST, not MCP transport) |
| `admin` | `/admin` | Metadata file listing (`GET /metadata`) |

**Unversioned:** `/health/live`, `/health/ready`, `/metrics` (see `api/v1/health.py`).

---

## 5. MCP design

- **Transport — stdio:** `mortgage-mcp` → `FastMCP.run()` (see `mcp/cli.py`).
- **Transport — Streamable HTTP (URL):** `FastMCP` with `json_response=True`, `stateless_http=True`. **Co-mounted on FastAPI** when `MOUNT_MCP_HTTP_ON_API=true`: ASGI sub-app from `mcp/http_app.py` at `MCP_HTTP_MOUNT_PATH` (default `/mcp`), with `streamable_http_path="/"` so the public MCP URL is `…/mcp`. **Standalone:** `mortgage-mcp-http` → `mcp.run(transport="streamable-http")` on `MCP_HTTP_HOST`:`MCP_HTTP_PORT` (default `/mcp` on that server). FastAPI lifespan runs `session_manager.run()` so the mounted transport works (mounted Starlette lifespan is not invoked by the parent app).
- **Tool implementations:** `mcp/server.py` delegates to `mcp/invoke.py` so HTTP bridge stays aligned.
- **Tools (as implemented):** `calculate_mortgage`, `calculate_emi`, `get_interest_rates`, `validate_dti`, `validate_ltv`, `generate_amortization`, `mortgage_policy_search`, `mortgage_document_qa`, `refinance_analysis`, `underwriting_summary`, `risk_assessment`, `eligibility_check`, `escrow_estimation`.
- **Envelope:** handlers return `success`, `data`, `warnings`, `metadata_versions`, `correlation_id`, optional `error` with `code` / `message` / `details`.

---

## 6. RAG architecture

1. **Ingest:** `mortgage-ingest build` chunks markdown under `policies/`, calls Gemini embeddings, L2-normalizes vectors, builds `faiss.IndexFlatIP`, writes `index.faiss`, `chunks.json`, `manifest.json` under `FAISS_INDEX_DIR`.
2. **Query:** `RagService` loads FAISS on first use; embeds query; inner-product search; optional metadata filters; min score from `RAG_MIN_SCORE`.
3. **Generation:** `GeminiClient.generate_qa` / `generate_underwriting_narrative` when `GEMINI_API_KEY` is set; otherwise safe fallback strings.

---

## 7. Metadata and configuration

- **Sources:** `metadata/mortgage_calculator_metadata.json`, `interest_rate_metadata.json`, `underwriting_metadata.json`, `customer_profile_metadata.json`.
- **Runtime:** `MetadataService` reads active version per file; API responses echo `metadata_versions` where applicable.
- **Environment:** `.env.example` documents `METADATA_DIR`, `FAISS_INDEX_DIR`, Gemini, RAG thresholds, OTLP.

---

## 8. Security model (current)

There is **no API authentication** in this codebase: all `/api/v1/*` routes, the REST MCP bridge, and the **Streamable HTTP MCP** endpoint (when mounted) are **open** on the network where the service is exposed.

**Production hardening (out of scope here but required for real banks):** place an **API gateway** or **service mesh** in front (OAuth2/OIDC, mTLS, mutual TLS, JWT validation), **network policies**, **secrets management** (e.g. External Secrets for `GEMINI_API_KEY`), **rate limiting**, **audit logging**, and **PII** handling. Never expose this build directly to the public internet without those controls.

---

## 9. Deployment

- **Docker:** `Dockerfile` (Python 3.12-slim), non-root user, healthcheck against `/health/live`, `uvicorn mortgage_platform.main:app`.
- **OpenShift:** `openshift/` — Kustomization, Deployment, Service, Route, HPA, PVC for FAISS, ConfigMap/Secret placeholders, NetworkPolicy (tune per cluster ingress labels).

---

## 10. Observability

- **Logging:** Structlog JSON in non-development (`core/logging.py`).
- **Tracing:** Optional OTLP exporter when `OTEL_EXPORTER_OTLP_ENDPOINT` is set (`core/telemetry.py` + FastAPI instrumentation).
- **Metrics:** Prometheus client on `GET /metrics`.

---

## 11. Testing and quality

- **Pytest:** `tests/test_calculator.py`, `tests/test_validation.py`.
- **Lint:** Ruff (`pyproject.toml`), including per-file ignore for Typer `Option` defaults in `ingest_cli.py`.

---

## 12. Known limitations and extensions

- LTV for `rate_term_refinance` uses purchase max as placeholder (see `validation.py` message).
- LangChain packages are **optional** (`pip install -e ".[langchain]"`); core RAG does not require them.
- Customer and rate data are **mock JSON** until wired to bank systems.

---

## 13. Revision history

| Version | Date | Notes |
|---------|------|--------|
| 1.0 | 2026-05-14 | Initial `architecture.md` aligned to codebase; ties to design id `09dedd14-139e-4a36-b852-c6f1da882dd4`. |
| 1.1 | 2026-05-14 | Removed JWT/OAuth/RBAC from app; documented open API and gateway expectations. |
