# Mortgage MCP Enterprise

Python **3.10+** (3.12 recommended): **FastAPI** REST APIs, **MCP** stdio server, **FAISS** RAG with **Google Gemini** embeddings and generation, configuration-driven **metadata**, **OpenTelemetry** hooks, **Prometheus** metrics, **OpenShift** manifests.

Optional **LangChain**-compatible extras: `pip install -e ".[langchain]"`.

## Quick start

```bash
cd d:\Study\MCP-Cursor
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
copy .env.example .env
# Set GEMINI_API_KEY for embeddings/RAG when using ingest or RAG endpoints.
mortgage-api   # http://127.0.0.1:8000/docs
```

MCP server (stdio, for Cursor / MCP Inspector with command + cwd):

```bash
mortgage-mcp
```

**Streamable HTTP MCP (URL)** — same tools as stdio, for clients that connect over HTTP:

- **On the API process** (default): with `MOUNT_MCP_HTTP_ON_API=true`, the MCP endpoint is at **`http://<API_HOST>:<API_PORT>/mcp`** (path overridden by `MCP_HTTP_MOUNT_PATH`). `GET /` includes `mcp_streamable_http` with the resolved URL.
- **Standalone:** `mortgage-mcp-http` listens on **`MCP_HTTP_HOST`:`MCP_HTTP_PORT`** (default **8001**); MCP URL is **`http://<host>:<port>/mcp`** (FastMCP default path).

REST JSON bridge (not the MCP wire protocol): `POST /api/v1/mcp/tools/{tool_name}/invoke`.

Build FAISS index from `policies/` and metadata-backed docs:

```bash
mortgage-ingest build --policies-dir policies --index-dir ./data/faiss
```

## Docker

```bash
docker build -t mortgage-mcp-enterprise:0.1.0 .
docker run --rm -p 8000:8000 -e GEMINI_API_KEY=... mortgage-mcp-enterprise:0.1.0
```

## Configuration

See `.env.example`. Rate sheets and rules load from `metadata/*.json` unless overridden by env paths.

## OpenShift

Apply manifests under `openshift/` (edit image and secrets for your environment).
