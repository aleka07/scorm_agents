# SCORM Agents

> AI-powered SCORM 1.2 course generator — transform corporate documents into interactive e-learning packages.

![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)

## Overview

SCORM Agents converts corporate documents (PDF, DOCX, PPTX) into complete SCORM 1.2 course packages using an AI-driven pipeline:

1. **Ingest** — Parse documents via Docling, chunk and embed into ChromaDB
2. **Design** — Interactive Architect Agent explores documents and proposes course structure
3. **Generate** — RAG-grounded Writer Agent creates lesson content with citation tracking
4. **Assess** — Assessment Agent generates MCQ, True/False, and Matching questions
5. **Package** — Premium HTML templates + SCORM API wrapper + ZIP packaging

**Key features:**
- Multi-query RAG with reranking for grounded content generation
- Interactive course structure approval with edit/regenerate
- Parallel lesson generation via LangGraph Send API
- Premium HTML/CSS templates with SCORM 1.2 API integration
- Chamilo LMS compatible

## Architecture

```
docs/                   scorm-agents create --docs ./docs/
  ├── report.pdf       ┌──────────────────────────────────────────┐
  ├── guide.docx   ──► │  Stage 1: Docling → Chunker → ChromaDB  │
  └── slides.pptx      │  Stage 2: Architect Agent (interactive)  │
                        │  Stage 3: Writer + Assessment (parallel) │
                        │  Stage 4: HTML Renderer → SCORM ZIP      │
                        └──────────────────────────────┬───────────┘
                                                       ▼
                                              output/course.zip
                                              (SCORM 1.2 package)
```

| Component | Technology |
|---|---|
| LLM | Qwen3.5-122B via vLLM (OpenAI-compatible) |
| Embeddings | Qwen3-Embedding-8B via vLLM |
| Reranker | Qwen3-Reranker-8B via vLLM |
| Vector Store | ChromaDB (persistent, cosine similarity) |
| Document Processing | Docling (PDF, DOCX, PPTX) |
| Agent Framework | LangGraph + LangChain |
| SCORM API | Custom JavaScript wrapper (SCORM 1.2) |
| CLI | Typer |

## Prerequisites

You need **three vLLM instances** running before using this tool:

| Service | Default Port | Model |
|---|---|---|
| LLM | `8000` | `Qwen3.5-122B-A10B-NVFP4` |
| Embedding | `8001` | `Qwen/Qwen3-Embedding-8B` |
| Reranker | `8002` | `Qwen/Qwen3-Reranker-8B` |

**System requirements:**
- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/) package manager
- GPU(s) with sufficient VRAM for the models above

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd scorm-agents

# Install dependencies
uv sync

# Copy environment template
cp .env.example .env

# Edit .env with your vLLM server addresses
```

## Configuration

All settings are configured via environment variables (`.env` file). Every variable uses the `SCORM_` prefix.

```bash
# ── LLM Service (vLLM) ──────────────────────────────────────────────
# Base URL for the OpenAI-compatible LLM endpoint
SCORM_LLM_BASE_URL=http://192.168.8.7:8000/v1
# Model name served by vLLM
SCORM_LLM_MODEL=Qwen3.5-122B-A10B-NVFP4
# API key (use "EMPTY" for local vLLM)
SCORM_LLM_API_KEY=EMPTY
# Generation temperature (0.0 = deterministic, 1.0 = creative)
SCORM_LLM_TEMPERATURE=0.7
# Maximum tokens per generation
SCORM_LLM_MAX_TOKENS=8192
# Enable thinking/reasoning mode (true/false)
SCORM_LLM_ENABLE_THINKING=false

# ── Embedding Service (vLLM) ────────────────────────────────────────
# Base URL for the embedding endpoint
SCORM_EMBEDDING_BASE_URL=http://192.168.8.7:8001/v1
# Embedding model name
SCORM_EMBEDDING_MODEL=Qwen/Qwen3-Embedding-8B
# API key (use "EMPTY" for local vLLM)
SCORM_EMBEDDING_API_KEY=EMPTY

# ── Reranker Service (vLLM) ─────────────────────────────────────────
# Base URL for the reranker endpoint
SCORM_RERANKER_BASE_URL=http://192.168.8.7:8002/v1
# Reranker model name
SCORM_RERANKER_MODEL=Qwen/Qwen3-Reranker-8B
# API key (use "EMPTY" for local vLLM)
SCORM_RERANKER_API_KEY=EMPTY
# Number of top results to return after reranking
SCORM_RERANKER_TOP_N=10

# ── ChromaDB ────────────────────────────────────────────────────────
# Path for persistent ChromaDB storage
SCORM_CHROMA_PERSIST_DIR=./data/chroma

# ── Output ──────────────────────────────────────────────────────────
# Directory for generated SCORM packages
SCORM_OUTPUT_DIR=./output

# ── Course Defaults ─────────────────────────────────────────────────
# Default passing score for assessments (0-100)
SCORM_DEFAULT_MASTERY_SCORE=70
```

## Usage

### Check Service Connectivity

```bash
scorm-agents health
```

Verifies that all three vLLM services (LLM, Embedding, Reranker) are reachable and reports the loaded model names.

### Generate a SCORM Course

```bash
# Full pipeline — AI designs the course structure interactively
scorm-agents create --docs ./docs/ --output ./output/

# With custom mastery score
scorm-agents create --docs ./docs/ --output ./output/ --mastery-score 80

# With a manual course structure (skip Architect Agent)
scorm-agents create --config course.yaml --docs ./docs/ --output ./output/

# Enable debug logging
scorm-agents create --docs ./docs/ --verbose
```

The `create` command runs the full pipeline:
1. Ingests all documents from `--docs`
2. Runs the Architect Agent (interactive — you approve/edit the course structure)
3. Generates lesson content and assessments in parallel
4. Packages everything into a SCORM 1.2 ZIP

### Repackage from Saved JSON

```bash
scorm-agents package \
  --content ./output/course_content.json \
  --assessment ./output/course_assessment.json \
  --structure ./output/course_structure.json \
  --output ./output/
```

Useful for re-packaging with different templates or mastery scores without re-running the AI pipeline.

## SCORM Output

The generated ZIP contains:

```
course.zip/
├── imsmanifest.xml        # SCORM 1.2 manifest
├── scorm_api.js           # SCORM RTE wrapper
├── style.css              # Premium course styles
├── lesson_1_1.html        # Module 1, Lesson 1
├── lesson_1_2.html        # Module 1, Lesson 2
├── assessment_1_1.html    # Assessment for Lesson 1.1
└── ...
```

### Uploading to Chamilo LMS

1. Go to **Learning Paths** → **Import**
2. Upload the ZIP file
3. The course appears in your learning path list
4. Students can navigate lessons and complete assessments
5. Scores are tracked via SCORM 1.2 API (`cmi.core.score.raw`)

## Development

```bash
# Install dev dependencies
uv sync --group dev

# Run tests
uv run pytest

# Run packaging smoke test
uv run pytest tests/test_scorm_packaging.py -v

# Run E2E test (requires live infrastructure)
uv run pytest tests/test_e2e_pipeline.py -v -m e2e
```

### Project Structure

```
src/scorm_agents/
├── cli.py                 # Typer CLI interface
├── config.py              # Pydantic-settings configuration
├── errors.py              # Error hierarchy & retry utilities
├── pipeline.py            # LangGraph pipeline (parallel lessons)
├── architect/             # Course structure design agent
│   ├── agent.py           # ReAct agent with document tools
│   ├── schema.py          # CourseStructure schema
│   └── tools.py           # Document retrieval tools
├── assessment/            # Assessment generation
│   ├── agent.py           # MCQ/TF/Matching generator
│   └── schema.py          # Assessment schemas
├── clients/               # API client wrappers
│   ├── embeddings.py      # Embedding client
│   ├── llm.py             # LLM client
│   └── reranker.py        # Reranker client
├── ingestion/             # Document processing pipeline
│   ├── pipeline.py        # Orchestration
│   ├── converter.py       # Docling conversion
│   ├── chunker.py         # Hierarchical chunking
│   ├── store.py           # ChromaDB vector store
│   └── summarizer.py      # Adaptive summarization
├── scorm/                 # SCORM packaging
│   ├── packager.py        # ZIP packaging
│   ├── renderer.py        # HTML template rendering
│   └── templates/         # Jinja2 templates
└── writer/                # Content generation
    ├── agent.py           # Multi-query RAG writer
    └── schema.py          # Content schemas
```


cd /home/gx10-5/projects/scorm_agents && uv run python -m scorm_agents.bot.main