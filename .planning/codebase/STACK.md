# Technology Stack

**Analysis Date:** 2026-03-31

## Languages

**Primary:**
- **Python 3.12** - All application code, agents, and services
  - Specified in `.python-version`
  - Requires Python >=3.12 per `pyproject.toml`

**Secondary:**
- **JavaScript** - SCORM API wrapper (`src/scorm_agents/scorm/` templates)
- **HTML/CSS** - Course templates and SCORM packaging

## Runtime

**Environment:**
- Python 3.12 (specified in `.python-version`)
- Docker support via multi-stage Dockerfile

**Package Manager:**
- **uv** (Astral) v0.10+ - Modern Python package manager
- Lockfile: `uv.lock` present
- Build backend: `uv_build>=0.10.0,<0.11.0`
- Commands:
  ```bash
  uv sync          # Sync dependencies
  uv run pytest    # Run tests
  ```

## Frameworks

**Agent Framework:**
- **LangGraph** 1.1.0 - Pipeline orchestration with Send API for parallel processing
- **LangChain** 1.2.11 - LLM abstractions and chain composition
- **LangChain-Core** 1.2.18 - Core abstractions

**CLI Framework:**
- **Typer** 0.21.2 - Command-line interface with type hints
  - Entry point: `scorm-agents = "scorm_agents.cli:app"`

**Bot Framework:**
- **aiogram** 3.26.0 - Async Telegram Bot API framework
  - Dependencies: aiofiles, aiohttp, magic-filter, pydantic

**Configuration:**
- **Pydantic Settings** 2.13.1 - Environment-based configuration management
  - Integrates with python-dotenv for `.env` file loading

**Template Engine:**
- **Jinja2** 3.1.6 - HTML template rendering for SCORM packages

**Testing:**
- **pytest** 9.0.2 - Test runner
- **pytest-asyncio** 1.3.0 - Async test support
  - Configured in `pyproject.toml` with custom markers (e2e, evaluation)

**Build/Dev:**
- **uv** - Dependency management and virtual environments
- **Docker** - Containerized deployment with multi-stage build

## Key Dependencies

**AI/ML Stack:**
| Package | Version | Purpose |
|---------|---------|---------|
| `langchain-openai` | 1.1.11 | OpenAI-compatible LLM client (used with vLLM) |
| `langgraph` | 1.1.0 | Graph-based agent orchestration |
| `chromadb` | 1.5.5 | Vector store for document embeddings |
| `docling` | 2.77.0 | Document parsing (PDF, DOCX, PPTX) |
| `langfuse` | 4.0.0 | LLM observability and tracing |

**Infrastructure:**
| Package | Version | Purpose |
|---------|---------|---------|
| `httpx` | 0.28.1 | Async HTTP client for external APIs |
| `aiosqlite` | 0.22.1 | Async SQLite for bot persistence |
| `pydantic` | 2.x | Data validation (via langchain/aiogram) |

**Data Processing:**
| Package | Version | Purpose |
|---------|---------|---------|
| `pyyaml` | 6.0.3 | YAML configuration parsing |
| `markdown` | 3.10.2 | Markdown processing |
| `jinja2` | 3.1.6 | Template rendering |

**Development:**
| Package | Version | Purpose |
|---------|---------|---------|
| `pytest` | 9.0.2 | Test framework |
| `pytest-asyncio` | 1.3.0 | Async test utilities |

## Configuration

**Environment:**
- All configuration via `.env` file
- Environment prefix: `SCORM_` for core, `SCORM_TELEGRAM_` for bot
- Pydantic Settings with validation

**Key Config Files:**
- `.env` - Runtime environment variables (not committed, gitignored)
- `.env.example` - Template with all options documented (75 lines)
- `pyproject.toml` - Project metadata and dependencies
- `docker-compose.yml` - Container orchestration
- `uv.lock` - Frozen dependency lockfile

**Required Environment Variables:**
- `SCORM_LLM_BASE_URL` - vLLM LLM endpoint
- `SCORM_LLM_MODEL` - Default: `Qwen3.5-122B-A10B-NVFP4`
- `SCORM_LLM_API_KEY` - Set to "EMPTY" for local vLLM
- `SCORM_EMBEDDING_BASE_URL` - vLLM embedding endpoint
- `SCORM_EMBEDDING_MODEL` - Default: `Qwen/Qwen3-Embedding-8B`
- `SCORM_RERANKER_BASE_URL` - vLLM reranker endpoint
- `SCORM_RERANKER_MODEL` - Default: `Qwen/Qwen3-Reranker-8B`
- `SCORM_TELEGRAM_BOT_TOKEN` - Telegram bot authentication

**Optional Environment Variables:**
- `SCORM_CHROMA_PERSIST_DIR` - Default: `./data/chroma`
- `SCORM_OUTPUT_DIR` - Default: `./output`
- `SCORM_TELEGRAM_DB_PATH` - Default: `./data/bot.db`
- `SCORM_TELEGRAM_ADMIN_IDS` - Comma-separated admin user IDs
- `SCORM_LANGFUSE_*` - Optional observability config
- `SCORM_COMPLETE_PRESERVATION_MODE` - Small doc handling: `auto|always|never`
- `SCORM_SMALL_DOC_PAGE_THRESHOLD` - Default: `20`
- `SCORM_SMALL_DOC_WORD_THRESHOLD` - Default: `10000`

## Platform Requirements

**Development:**
- Python 3.12+
- uv package manager
- Access to three vLLM instances (LLM, Embedding, Reranker)
- ~8GB+ RAM for document processing

**Production:**
- Docker with host networking mode
- GPU(s) with sufficient VRAM for Qwen models (122B LLM, 8B embedding/reranker)
- vLLM instances running on accessible network
- Persistent volume for `./data` and `./output`

**External Services Required:**
- vLLM (self-hosted) for LLM inference - Qwen3.5-122B-A10B-NVFP4
- vLLM for embeddings - Qwen3-Embedding-8B
- vLLM for reranking - Qwen3-Reranker-8B
- Langfuse (optional) for observability
- Telegram Bot API for bot functionality

**Package Entry Points:**
- CLI: `scorm-agents` command from `scorm_agents.cli:app`
- Bot: `python -m scorm_agents.bot.main`

---

*Stack analysis: 2026-03-31*
