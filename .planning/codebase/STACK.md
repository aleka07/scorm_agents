# Technology Stack

**Analysis Date:** 2026-03-31

## Languages

**Primary:**
- **Python 3.12** - All application code, agents, and services

**Secondary:**
- **JavaScript** - SCORM API wrapper (`src/scorm_agents/scorm/` templates)
- **HTML/CSS** - Course templates and SCORM packaging

## Runtime

**Environment:**
- Python 3.12 (specified in `.python-version`)
- Docker support via multi-stage Dockerfile

**Package Manager:**
- **uv** (Astral) - Modern Python package manager
- Lockfile: `uv.lock` present
- Build backend: `uv_build`

## Frameworks

**Agent Framework:**
- **LangGraph** - Pipeline orchestration with Send API for parallel processing
- **LangChain** - LLM abstractions and chain composition

**CLI Framework:**
- **Typer** - Command-line interface with type hints

**Bot Framework:**
- **aiogram 3.x** - Async Telegram Bot API framework

**Configuration:**
- **Pydantic Settings** - Environment-based configuration management

**Template Engine:**
- **Jinja2** - HTML template rendering for SCORM packages

**Testing:**
- **pytest** - Test runner
- **pytest-asyncio** - Async test support

**Build/Dev:**
- **uv** - Dependency management and virtual environments
- **Docker** - Containerized deployment

## Key Dependencies

**Critical AI/ML:**
- `langchain-openai` - OpenAI-compatible LLM client (used with vLLM)
- `langgraph` - Graph-based agent orchestration
- `chromadb` - Vector store for document embeddings
- `docling` - Document parsing (PDF, DOCX, PPTX)

**Infrastructure:**
- `httpx` - Async HTTP client for external APIs
- `aiosqlite` - Async SQLite for bot persistence
- `langfuse` - LLM observability and tracing

**Data Processing:**
- `pyyaml` - YAML configuration parsing
- `markdown` - Markdown processing

## Configuration

**Environment:**
- All configuration via `.env` file
- Environment prefix: `SCORM_` for core, `SCORM_TELEGRAM_` for bot
- Pydantic Settings with validation

**Key Config Files:**
- `.env` - Runtime environment variables (not committed)
- `.env.example` - Template with all options documented
- `pyproject.toml` - Project metadata and dependencies
- `docker-compose.yml` - Container orchestration

**Required Environment Variables:**
- `SCORM_LLM_BASE_URL` - vLLM LLM endpoint
- `SCORM_EMBEDDING_BASE_URL` - vLLM embedding endpoint
- `SCORM_RERANKER_BASE_URL` - vLLM reranker endpoint
- `SCORM_TELEGRAM_BOT_TOKEN` - Telegram bot authentication

## Platform Requirements

**Development:**
- Python 3.12+
- uv package manager
- Access to three vLLM instances (LLM, Embedding, Reranker)

**Production:**
- Docker with host networking mode
- GPU(s) with sufficient VRAM for Qwen models
- vLLM instances running on accessible network

**External Services Required:**
- vLLM (self-hosted) for LLM inference
- vLLM for embeddings
- vLLM for reranking
- Langfuse (optional) for observability
- Telegram Bot API for bot functionality

---

*Stack analysis: 2026-03-31*
