# External Integrations

**Analysis Date:** 2026-03-31

## APIs & External Services

### LLM Services (vLLM-hosted)

**Qwen3.5-122B-A10B-NVFP4 - Primary LLM**
- Provider: Self-hosted vLLM
- API: OpenAI-compatible REST API (`/v1/chat/completions`)
- SDK: `langchain-openai.ChatOpenAI`
- Auth: `SCORM_LLM_API_KEY` (use "EMPTY" for local vLLM)
- Base URL: `SCORM_LLM_BASE_URL` (e.g., `http://192.168.8.7:8000/v1`)
- Location: `src/scorm_agents/clients/llm.py`
- Usage: Architect Agent, Writer Agent, Assessment Agent
- Temperature: 0.7 (configurable via `SCORM_LLM_TEMPERATURE`)
- Max tokens: 8192 (configurable via `SCORM_LLM_MAX_TOKENS`)
- Thinking mode: Disabled by default (`SCORM_LLM_ENABLE_THINKING=false`)

**Qwen/Qwen3-Embedding-8B - Embedding Model**
- Provider: Self-hosted vLLM
- API: OpenAI-compatible embeddings API (`/v1/embeddings`)
- SDK: `langchain-openai.OpenAIEmbeddings`
- Auth: `SCORM_EMBEDDING_API_KEY`
- Base URL: `SCORM_EMBEDDING_BASE_URL` (e.g., `http://192.168.8.7:8001/v1`)
- Location: `src/scorm_agents/clients/embeddings.py`
- Usage: Document chunking, RAG retrieval, vector storage
- Chunk size: Configurable (100-1000 tokens based on document size)

**Qwen/Qwen3-Reranker-8B - Reranking Model**
- Provider: Self-hosted vLLM
- API: vLLM-specific scoring endpoint (`/v1/score`)
- SDK: Custom `httpx` client
- Auth: `SCORM_RERANKER_API_KEY`
- Base URL: `SCORM_RERANKER_BASE_URL` (e.g., `http://192.168.8.7:8002/v1`)
- Location: `src/scorm_agents/clients/reranker.py`
- Usage: RAG result reranking for improved retrieval quality
- Top-N: Configurable via `SCORM_RERANKER_TOP_N` (default: 10)

### Document Processing

**Docling Serve (Optional GPU Service)**
- Purpose: PDF/DOCX/PPTX conversion to structured text
- SDK: Custom async HTTP client
- Config: `SCORM_DOCLING_SERVE_URL` (optional)
- Location: `src/scorm_agents/ingestion/docling_client.py`
- Fallback: Local `docling` package if URL not set
- Supports: PDF, DOCX, PPTX, HTML, and more

### Messaging

**Telegram Bot API**
- Purpose: User interface and job queue management
- SDK: `aiogram` 3.26.0 (async Telegram Bot API framework)
- Auth: `SCORM_TELEGRAM_BOT_TOKEN` from @BotFather
- Location: `src/scorm_agents/bot/`
- Features:
  - Long-polling mode for updates
  - FSM (Finite State Machine) for conversation flows
  - Job queue for async pipeline execution
  - Registration flow for user onboarding

## Data Storage

### Vector Database

**ChromaDB 1.5.5**
- Type: Persistent vector store with cosine similarity
- Library: `chromadb` Python client
- Location: `src/scorm_agents/ingestion/store.py`
- Path: `SCORM_CHROMA_PERSIST_DIR` (default: `./data/chroma`)
- Collection: `scorm_docs` (single collection for all documents)
- Features:
  - Metadata filtering by document ID
  - Query with top-k results
  - Automatic embedding via ChromaDB's embedding function

### Relational Database

**SQLite**
- Purpose: Bot user data, jobs, conversations, registrations
- Library: `aiosqlite` 0.22.1 (async wrapper)
- Location: `src/scorm_agents/bot/db.py`
- Path: `SCORM_TELEGRAM_DB_PATH` (default: `./data/bot.db`)
- Schema managed via: `src/scorm_agents/bot/migrations.py`
- Tables:
  - `users` - User profiles and metadata
  - `jobs` - Pipeline job tracking
  - `conversations` - Chat state for FSM

### File Storage

**Local Filesystem**
- Purpose: SCORM package output, uploaded documents
- Output directory: `SCORM_OUTPUT_DIR` (default: `./output`)
- Uploads: `./data/uploads` (bot temporary storage)
- ChromaDB: `./data/chroma` (vector storage)
- SQLite: `./data/bot.db` (bot data)

### Caching

- None detected (ChromaDB serves as document cache)
- Vector embeddings cached in ChromaDB persistent storage

## Authentication & Identity

### Telegram Bot Authentication

**Provider:** Telegram Bot API
- User identity via Telegram `user_id` (int64)
- Bot token from @BotFather: `SCORM_TELEGRAM_BOT_TOKEN`
- Registration flow: `src/scorm_agents/bot/handlers/registration.py`
- Admin access: `SCORM_TELEGRAM_ADMIN_IDS` (comma-separated list)
- Free runs per user: `SCORM_TELEGRAM_MAX_FREE_RUNS` (default: 1)

### vLLM API Authentication

**Provider:** Self-hosted vLLM instances
- Auth method: API key in request headers
- Default key: "EMPTY" for local instances (no auth)
- Separate keys for each service (LLM, Embedding, Reranker)
- Keys configured via:
  - `SCORM_LLM_API_KEY`
  - `SCORM_EMBEDDING_API_KEY`
  - `SCORM_RERANKER_API_KEY`

## Monitoring & Observability

### LLM Observability

**Langfuse 4.0.0**
- Purpose: LLM observability, tracing, and analytics
- SDK: `langfuse.langchain.CallbackHandler`
- Config variables:
  - `SCORM_LANGFUSE_PUBLIC_KEY`
  - `SCORM_LANGFUSE_SECRET_KEY`
  - `SCORM_LANGFUSE_HOST`
  - `SCORM_LANGFUSE_ENABLED` (default: true)
- Location: `src/scorm_agents/tracing.py`
- Features:
  - Per-lesson tracing to avoid OpenTelemetry context issues
  - Cost tracking, latency monitoring
  - Prompt/response logging

### Logging

**Python Standard Library**
- Module-level loggers: `logging.getLogger(__name__)`
- Log level suppression for noisy libraries:
  - `docling` -> ERROR
  - `httpx` -> ERROR
  - `rapidocr` -> ERROR
- Locations:
  - CLI: `src/scorm_agents/cli.py`
  - Bot: `src/scorm_agents/bot/main.py`
  - Agents: Individual agent modules

## CI/CD & Deployment

### Container Deployment

**Docker**
- Multi-stage build (builder + runtime)
- Base image: `python:3.12-slim`
- Non-root user: `botuser`
- Network mode: `host` (for vLLM access)
- Volumes:
  - `./data:/app/data` - Persistent data
- Entry point: `python -m scorm_agents.bot.main`

**Docker Compose**
- Service name: `bot`
- Build context: Current directory
- Network mode: host
- Environment: Loaded from `.env`
- Restart policy: `unless-stopped`

### CI Pipeline

- Not detected (local/self-hosted deployment model)
- No GitHub Actions, GitLab CI, or Jenkins configuration found

## Environment Configuration

### Required Environment Variables

```bash
# LLM Service
SCORM_LLM_BASE_URL=http://192.168.8.7:8000/v1
SCORM_LLM_MODEL=Qwen3.5-122B-A10B-NVFP4
SCORM_LLM_API_KEY=EMPTY

# Embedding Service
SCORM_EMBEDDING_BASE_URL=http://192.168.8.7:8001/v1
SCORM_EMBEDDING_MODEL=Qwen/Qwen3-Embedding-8B
SCORM_EMBEDDING_API_KEY=EMPTY

# Reranker Service
SCORM_RERANKER_BASE_URL=http://192.168.8.7:8002/v1
SCORM_RERANKER_MODEL=Qwen/Qwen3-Reranker-8B
SCORM_RERANKER_API_KEY=EMPTY

# Telegram Bot
SCORM_TELEGRAM_BOT_TOKEN=<from @BotFather>
```

### Optional Environment Variables

```bash
# ChromaDB
SCORM_CHROMA_PERSIST_DIR=./data/chroma

# Output
SCORM_OUTPUT_DIR=./output

# Course Defaults
SCORM_DEFAULT_MASTERY_SCORE=70

# Telegram Bot
SCORM_TELEGRAM_DB_PATH=./data/bot.db
SCORM_TELEGRAM_ADMIN_IDS=123456789,987654321
SCORM_TELEGRAM_MAX_FREE_RUNS=1

# Langfuse (Optional)
SCORM_LANGFUSE_PUBLIC_KEY=
SCORM_LANGFUSE_SECRET_KEY=
SCORM_LANGFUSE_HOST=https://cloud.langfuse.com
SCORM_LANGFUSE_ENABLED=true

# Small Document Handling
SCORM_COMPLETE_PRESERVATION_MODE=auto  # auto | always | never
SCORM_SMALL_DOC_PAGE_THRESHOLD=20
SCORM_SMALL_DOC_WORD_THRESHOLD=10000
SCORM_SMALL_DOC_CHUNK_TOKENS=1000

# User Guidance
SCORM_MAX_GUIDANCE_LENGTH=2000
SCORM_MAX_STRUCTURE_ITERATIONS=3
SCORM_STRUCTURE_TIMEOUT=60
```

### Secrets Management

- **Location:** `.env` file in project root
- **Git handling:** `.env` is gitignored (never committed)
- **Template:** `.env.example` provides documentation and defaults
- **Loading:** `pydantic-settings` with `python-dotenv` integration

## Webhooks & Callbacks

### Incoming

**Telegram Bot Updates**
- Method: Long-polling (default)
- Location: `src/scorm_agents/bot/main.py`
- Handler: aiogram Dispatcher
- Webhook mode: Not implemented

### Outgoing

- None detected (no external webhooks for job completion)
- Job status updates sent via Telegram messages (push to user)

## Network Architecture

### Service Access Pattern

```
┌─────────────────────────────────────────────────────────────────┐
│                      scorm-agents Docker Container              │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                     Application Code                       │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐       │  │
│  │  │ LLM Client  │  │ Embedding   │  │ Reranker    │       │  │
│  │  │ (OpenAI     │  │ Client      │  │ Client      │       │  │
│  │  │  compat)    │  │ (OpenAI     │  │ (custom     │       │  │
│  │  │             │  │  compat)    │  │  httpx)     │       │  │
│  │  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘       │  │
│  │         │                │                │                │  │
│  │  ┌──────┴──────┐  ┌──────┴──────┐  ┌──────┴──────┐       │  │
│  │  │  ChromaDB   │  │   SQLite    │  │   Files     │       │  │
│  │  │ (embedded)  │  │ (embedded)  │  │  (local)    │       │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘       │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
         │                   │                   │
         │                   │                   │
    ┌────┴────┐        ┌────┴────┐        ┌────┴────┐
    │vLLM:8000│        │vLLM:8001│        │vLLM:8002│
    │  (LLM)  │        │(Embed)  │        │(Rerank) │
    └─────────┘        └─────────┘        └─────────┘
```

### Network Configuration

- **Container network mode:** `host` (required for vLLM access)
- **vLLM services:** HTTP/REST on ports 8000, 8001, 8002
- **ChromaDB:** Embedded (no separate service)
- **SQLite:** File-based (no network)
- **Telegram:** Outbound HTTPS to `api.telegram.org`

### External Service Dependencies

| Service | Protocol | Port | Auth | Required |
|---------|----------|------|------|----------|
| vLLM (LLM) | HTTP/REST | 8000 | API Key | Yes |
| vLLM (Embedding) | HTTP/REST | 8001 | API Key | Yes |
| vLLM (Reranker) | HTTP/REST | 8002 | API Key | Yes |
| Telegram API | HTTPS | 443 | Bot Token | Yes (for bot) |
| Langfuse | HTTPS | 443 | API Keys | Optional |

---

*Integration audit: 2026-03-31*
