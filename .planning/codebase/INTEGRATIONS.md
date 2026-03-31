# External Integrations

**Analysis Date:** 2026-03-31

## APIs & External Services

**LLM Services (vLLM-hosted):**
- **Qwen3.5-122B-A10B-NVFP4** - Primary LLM via OpenAI-compatible API
  - SDK: `langchain-openai.ChatOpenAI`
  - Auth: `SCORM_LLM_API_KEY` (use "EMPTY" for local vLLM)
  - Location: `src/scorm_agents/clients/llm.py`

- **Qwen/Qwen3-Embedding-8B** - Embedding model via vLLM
  - SDK: `langchain-openai.OpenAIEmbeddings`
  - Auth: `SCORM_EMBEDDING_API_KEY`
  - Location: `src/scorm_agents/clients/embeddings.py`

- **Qwen/Qwen3-Reranker-8B** - Reranking model via vLLM
  - SDK: Custom `httpx` client (`src/scorm_agents/clients/reranker.py`)
  - Auth: `SCORM_RERANKER_API_KEY`
  - Endpoint: `/v1/score` (vLLM-specific)

**Document Processing:**
- **Docling Serve** (optional GPU service) - PDF/DOCX/PPTX conversion
  - SDK: Custom async HTTP client
  - Config: `SCORM_DOCLING_SERVE_URL`
  - Location: `src/scorm_agents/ingestion/docling_client.py`
  - Fallback: Local docling package if URL not set

**Messaging:**
- **Telegram Bot API** - User interface and job queue
  - SDK: `aiogram>=3.14`
  - Auth: `SCORM_TELEGRAM_BOT_TOKEN` from @BotFather
  - Location: `src/scorm_agents/bot/`

## Data Storage

**Vector Database:**
- **ChromaDB** - Persistent vector store for document chunks
  - Type: Persistent client with cosine similarity
  - Location: `src/scorm_agents/ingestion/store.py`
  - Path: `SCORM_CHROMA_PERSIST_DIR` (default: `./data/chroma`)

**Relational Database:**
- **SQLite** - Bot user data, jobs, conversations
  - SDK: `aiosqlite` (async wrapper)
  - Location: `src/scorm_agents/bot/db.py`
  - Path: `SCORM_TELEGRAM_DB_PATH` (default: `./data/bot.db`)

**File Storage:**
- **Local filesystem** - SCORM package output, uploaded documents
  - Output: `SCORM_OUTPUT_DIR` (default: `./output`)
  - Uploads: `./data/uploads` (bot temporary storage)

**Caching:**
- None detected (ChromaDB serves as document cache)

## Authentication & Identity

**Auth Provider:**
- **Telegram Bot API** - User identity via Telegram user_id
  - Implementation: Registration flow in `src/scorm_agents/bot/handlers/registration.py`
  - Admin access: `SCORM_TELEGRAM_ADMIN_IDS` (comma-separated list)

**API Authentication:**
- vLLM services use API key (set to "EMPTY" for local instances)
- Telegram uses bot token from @BotFather

## Monitoring & Observability

**Tracing/Observability:**
- **Langfuse** - LLM observability and tracing
  - SDK: `langfuse.langchain.CallbackHandler`
  - Config: `SCORM_LANGFUSE_PUBLIC_KEY`, `SCORM_LANGFUSE_SECRET_KEY`, `SCORM_LANGFUSE_HOST`
  - Location: `src/scorm_agents/tracing.py`
  - Enabled by default (set `SCORM_LANGFUSE_ENABLED=false` to disable)

**Logging:**
- Python standard logging with structured format
- Log suppression for noisy libraries (docling, httpx, rapidocr)
- Location: `src/scorm_agents/cli.py`, `src/scorm_agents/bot/main.py`

## CI/CD & Deployment

**Hosting:**
- Docker container with host networking
- docker-compose.yml provided for bot service

**CI Pipeline:**
- Not detected (local/self-hosted deployment)

## Environment Configuration

**Required env vars:**
- `SCORM_LLM_BASE_URL` - LLM endpoint (e.g., `http://192.168.8.7:8000/v1`)
- `SCORM_LLM_MODEL` - Model name (default: `Qwen3.5-122B-A10B-NVFP4`)
- `SCORM_EMBEDDING_BASE_URL` - Embedding endpoint (e.g., `http://192.168.8.7:8001/v1`)
- `SCORM_RERANKER_BASE_URL` - Reranker endpoint (e.g., `http://192.168.8.7:8002/v1`)
- `SCORM_TELEGRAM_BOT_TOKEN` - Telegram bot authentication

**Optional env vars:**
- `SCORM_LANGFUSE_*` - Observability configuration
- `SCORM_DOCLING_SERVE_URL` - External Docling service
- `SCORM_TELEGRAM_ADMIN_IDS` - Admin user IDs

**Secrets location:**
- `.env` file (gitignored, loaded by pydantic-settings)
- Never committed (`.env.example` is the template)

## Webhooks & Callbacks

**Incoming:**
- **Telegram Bot Webhook** - Via aiogram long-polling
  - Location: `src/scorm_agents/bot/main.py`
  - Default: Long-polling mode (webhook mode not implemented)

**Outgoing:**
- None detected (no external webhooks for job completion)

## Network Architecture

**Services Access Pattern:**
```
┌─────────────────────────────────────────────────────────────┐
│                      scorm-agents                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ LLM Client   │  │ Embedding    │  │ Reranker     │      │
│  │ Port: 8000   │  │ Port: 8001   │  │ Port: 8002   │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
           │                    │                    │
     ┌─────┴─────┐        ┌────┴────┐         ┌────┴────┐
     │ vLLM:8000 │        │vLLM:8001│         │vLLM:8002│
     │  (LLM)    │        │(Embed)  │         │(Rerank) │
     └───────────┘        └─────────┘         └─────────┘
```

- All vLLM services accessed via HTTP/REST
- ChromaDB runs embedded (no separate service)
- SQLite runs embedded (file-based)

---

*Integration audit: 2026-03-31*
