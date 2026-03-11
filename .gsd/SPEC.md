# SPEC.md — Project Specification

> **Status**: `FINALIZED`

## Vision

An AI agent system that transforms corporate documents (PDF, DOCX, PPTX) into high-quality, interactive SCORM 1.2 courses ready for deployment in Chamilo LMS. The system uses a multi-agent RAG pipeline to ensure all course content is grounded in the source documents with minimal hallucination. Companies upload their internal documentation and receive a polished, assessment-ready e-learning course their employees can take for onboarding, qualification verification, or training.

## Goals

1. **Document-to-Course Pipeline** — Accept a folder of documents (PDF, DOCX, PPTX, etc.), process them via Docling, and produce a complete SCORM 1.2 ZIP package
2. **RAG-Grounded Content** — All course material must be derived from the source documents using a two-stage retrieval pipeline (Qwen3-Embedding-8B → Qwen3-Reranker-8B), not hallucinated by the LLM
3. **Interactive Course Design** — An Architect Agent explores the documents using retrieval tools and proposes a course structure; the user reviews and approves before content generation begins
4. **High-Quality Assessments** — Auto-generate MCQ, True/False, and Matching questions directly from document content with verifiable answers
5. **Premium SCORM Output** — Produce visually polished HTML/CSS/JS lesson pages (SCOs) with a distinctive corporate aesthetic, SCORM API integration, and proper `imsmanifest.xml` for Chamilo LMS

## Non-Goals (Out of Scope)

- Web UI (future enhancement, CLI-only for MVP)
- OCR / scanned document support (standard text-based processing only)
- SCORM 2004 or xAPI support
- Real-time course editing / WYSIWYG editor
- Multi-tenant / multi-user support
- Web search / external knowledge sourcing (documents only)
- Course review/edit loop before packaging (one-shot for MVP)

## Users

**Primary**: L&D (Learning & Development) teams and HR departments at companies who need to convert internal documentation into structured training courses.

**Scenarios**:
- Onboarding: Create introductory courses from company handbooks, policies, procedures
- Qualification: Build assessment courses to verify employee knowledge of specific protocols
- Compliance: Generate training from regulatory documents and safety manuals

## System Architecture

### Pipeline Overview

```
Documents (folder) → Ingestion → Architect Agent (interactive) → Writer Agent → Assessment Agent → SCORM Packager → ZIP
```

### Component Breakdown

| Component | Description |
|-----------|-------------|
| **Ingestion Pipeline** | Docling `DocumentConverter` + `HierarchicalChunker` → Qwen3-Embedding-8B → ChromaDB vector store. Map-reduce summarization for documents exceeding LLM context window. Generates per-document summaries + TOC |
| **Architect Agent** | LangGraph ReAct agent with tools: `list_documents()`, `get_document_summary()`, `get_document_toc()`, `search_documents()`. Explores the corpus, designs course structure (modules → lessons → learning objectives), presents to user for interactive approval |
| **Writer Agent** | Per-lesson RAG: multi-query retrieval → Qwen3-Reranker-8B re-ranking → grounded content generation. Runs in parallel via LangGraph `Send` API |
| **Assessment Agent** | Generates MCQ, True/False, Matching questions from lesson content + source document chunks. Validates that correct answers exist in the source material |
| **SCORM Packager** | Jinja2 HTML templates (designed with frontend-design skill for premium aesthetics), `scorm_api.js` wrapper, `imsmanifest.xml` generation, ZIP packaging |

### Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.12+ |
| Package Manager | `uv` (with venv) |
| Agent Framework | LangGraph + LangChain |
| Document Processing | Docling (`DocumentConverter`, `HierarchicalChunker`) |
| Vector Store | ChromaDB (local, persistent) |
| Embeddings | Qwen3-Embedding-8B via vLLM (`/v1/embeddings`) |
| Reranker | Qwen3-Reranker-8B via vLLM (`/v1/score`) |
| LLM | Qwen3.5-122B-A10B-NVFP4 via vLLM (`/v1/chat/completions`) |
| SCORM Templating | Jinja2 |
| SCORM Packaging | Python `zipfile` + `xml.etree` |
| CLI | `click` or `typer` |

### Infrastructure

| Service | Model | Endpoint |
|---------|-------|----------|
| LLM | Qwen3.5-122B-A10B-NVFP4 | `http://192.168.8.7:8000/v1` |
| Embeddings | Qwen/Qwen3-Embedding-8B | User-hosted vLLM (separate instance) |
| Reranker | Qwen/Qwen3-Reranker-8B | User-hosted vLLM (separate instance) |

### RAG Strategy

**Two-Level Retrieval**:

1. **Level 1 — Document Exploration** (Architect Agent): Per-document summaries + TOC generated during ingestion via map-reduce summarization. Architect uses retrieval tools to explore the corpus
2. **Level 2 — Chunk Retrieval** (Writer Agent): Per-lesson multi-query retrieval (3-5 query variations), Qwen3-Embedding-8B vector search (top-50), Qwen3-Reranker-8B re-ranking (top-10), hybrid keyword+semantic search

**Adaptive Summarization**:
- **Small docs** (≤ ~50 pages / ~130K tokens): Single-shot summarization — entire doc fits in Qwen3.5-122B context window
- **Large docs** (> ~50 pages): Map-reduce — Docling splits into sections, each section summarized in parallel, section summaries merged into final document summary + TOC
- The threshold is configurable; the system auto-detects based on token count after Docling extraction

### Course Structure

Auto-generated by Architect Agent, or manually specified via YAML config:

```yaml
title: "Инструкция по охране труда"
mastery_score: 70
lessons:
  - "Основные понятия охраны труда"
  - "Нормативные документы"
  - "Требования перед началом работы"
  - "Требования во время работы"
```

When auto-generating, the system groups lessons into modules based on topic clustering from document analysis.

### SCORM 1.2 Output

```
course_scorm.zip
├── imsmanifest.xml          ← Course manifest for Chamilo
├── scorm_api.js             ← SCORM 1.2 JS API wrapper
├── style.css                ← Premium corporate CSS
├── m1_l1.html               ← SCO: Module 1, Lesson 1
├── m1_l2.html               ← SCO: Module 1, Lesson 2
├── ...
└── assets/                  ← Any images/resources
```

Each SCO (lesson HTML) includes:
- Lesson title + learning objectives
- Lecture content (markdown → HTML, RAG-grounded)
- Interactive assessment (MCQ, T/F, Matching with client-side checking)
- Score reporting to LMS via `cmi.core.score.raw`, `cmi.interactions.n.*`
- Navigation between lessons
- Premium corporate visual design

### CLI Interface

```bash
# Auto-structure from documents
scorm-agents create --docs ./company_docs/ --output ./output/

# Manual structure with config
scorm-agents create --docs ./company_docs/ --config course_config.yaml --output ./output/

# Custom mastery score
scorm-agents create --docs ./company_docs/ --mastery-score 80 --output ./output/
```

## Parallelism Strategy

vLLM handles concurrent requests efficiently via continuous batching. **Within a single pipeline run**, stages maximize parallelism. **Across users/requests**, a task queue enforces sequential execution to prevent resource collapse.

### Intra-Pipeline Parallelism (within one course generation)

| Stage | Strategy | Sequential? |
|-------|----------|-------------|
| **Document Processing** | All documents processed by Docling concurrently (I/O bound) | Parallel |
| **Embedding** | Batch embed all chunks via vLLM `/v1/embeddings` (native batching) | Parallel |
| **Map-Reduce Summaries** | All section summaries fire concurrently to vLLM | Parallel |
| **Architect Agent** | Interactive with user — must be sequential | **Sequential** |
| **Writer Agent** | All lessons generated in parallel via LangGraph `Send` API | Parallel |
| **Assessment Agent** | All lesson assessments generated in parallel | Parallel |
| **HTML Rendering** | All Jinja2 templates rendered concurrently | Parallel |
| **SCORM Packaging** | ZIP assembly (fast, single-threaded) | Sequential |

Python `asyncio` with `aiohttp` for LLM calls; `asyncio.gather()` / `asyncio.TaskGroup` for fan-out. LangGraph's `Send` API for parallel lesson processing.

### Inter-Request Queue (across users)

| Concern | Strategy |
|---------|----------|
| **Queue type** | `asyncio.Queue` — FIFO, in-process |
| **Concurrency** | 1 worker (sequential) by default; configurable via `SCORM_QUEUE_WORKERS` |
| **Why not parallel** | A single pipeline run already saturates vLLM (parallel writer + assessment). Running 2+ pipelines simultaneously causes OOM / extreme latency |
| **Queue position** | Users see their position in the queue and estimated wait time |
| **Failure isolation** | Failed jobs don't block the queue; errors reported to the requesting user, next job starts |
| **Persistence** | Job metadata in SQLite (`jobs` table: id, user_id, status, queue_position, created_at, started_at, completed_at) |

## Constraints

- **Local-only infrastructure** — All processing runs on local hardware, no cloud APIs
- **Qwen3.5-122B context window** — 131,072 tokens max; map-reduce for larger documents
- **SCORM 1.2 only** — Chamilo does not support SCORM 2004
- **Language** — Output matches input document language; primarily Russian for now
- **Document scale** — Must handle 20+ documents totaling 4000+ pages
- **Reranker input limit** — ≤8000 tokens per candidate to maintain accuracy

## Success Criteria

- [ ] Ingest a folder of 5+ PDF/DOCX documents (100+ pages total) via CLI
- [ ] Architect Agent proposes a sensible course structure based on document analysis
- [ ] User can interactively approve/modify the proposed structure
- [ ] Generated course content is verifiably grounded in source documents (no hallucination)
- [ ] Assessments (MCQ, T/F, Matching) have correct answers traceable to source text
- [ ] SCORM ZIP uploads and runs successfully in Chamilo LMS
- [ ] Lesson completion and scores are tracked correctly by Chamilo
- [ ] Course HTML pages have premium, distinctive visual design (not generic)
- [ ] Full pipeline completes in reasonable time (~30-60 min for a 10-lesson course)
