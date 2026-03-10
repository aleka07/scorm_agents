# ROADMAP.md

> **Current Phase**: Not started
> **Milestone**: v1.0 — MVP CLI

## Must-Haves (from SPEC)
- [ ] Document ingestion via Docling (PDF, DOCX, PPTX)
- [ ] RAG pipeline (Qwen3-Embedding-8B + ChromaDB + Qwen3-Reranker-8B)
- [ ] Adaptive summarization (single-shot / map-reduce)
- [ ] Interactive Architect Agent with document retrieval tools
- [ ] RAG-grounded Writer Agent (parallel per lesson)
- [ ] Assessment Agent (MCQ, T/F, Matching)
- [ ] Premium SCORM 1.2 HTML templates
- [ ] SCORM packaging (imsmanifest.xml + scorm_api.js + ZIP)
- [ ] CLI interface
- [ ] Chamilo LMS compatibility

## Phases

### Phase 1: Project Foundation & Infrastructure
**Status**: ⬜ Not Started
**Objective**: Set up project scaffold, configuration, LLM/embedding client wrappers, and basic CLI skeleton
**Requirements**: REQ-01 (project structure), REQ-02 (config management), REQ-03 (LLM clients)

**Deliverables**:
- `uv` project with `pyproject.toml`
- Configuration system (LLM endpoints, embedding endpoints, reranker endpoints, ChromaDB path)
- OpenAI-compatible client wrappers for LLM, embeddings, and reranker
- CLI skeleton with `click`/`typer`
- Basic project structure (`src/scorm_agents/`)

---

### Phase 2: Document Ingestion & RAG Pipeline
**Status**: ⬜ Not Started
**Objective**: Build the complete document processing pipeline — from raw files to indexed vector store with summaries
**Requirements**: REQ-04 (Docling processing), REQ-05 (chunking), REQ-06 (embedding), REQ-07 (vector store), REQ-08 (summarization)

**Deliverables**:
- Docling `DocumentConverter` integration for PDF/DOCX/PPTX
- `HierarchicalChunker` with metadata preservation
- Qwen3-Embedding-8B batch embedding pipeline
- ChromaDB persistent vector store with metadata filtering
- Adaptive summarization (single-shot / map-reduce)
- Per-document TOC extraction from Docling structure
- Parallel document processing with `asyncio`

---

### Phase 3: Architect Agent (Interactive Course Design)
**Status**: ⬜ Not Started
**Objective**: Build the interactive Architect Agent that explores documents and designs course structure with user approval
**Requirements**: REQ-09 (retrieval tools), REQ-10 (course structure), REQ-11 (interactive approval)

**Deliverables**:
- LangGraph ReAct agent with tools: `list_documents()`, `get_document_summary()`, `get_document_toc()`, `search_documents()`
- Course structure generation (modules → lessons → learning objectives)
- Interactive CLI loop for user review/modification
- YAML config support for manual structure override
- Course structure JSON schema

---

### Phase 4: Writer & Assessment Agents
**Status**: ⬜ Not Started
**Objective**: Build the content generation agents that produce grounded lesson content and assessments
**Requirements**: REQ-12 (writer), REQ-13 (multi-query RAG), REQ-14 (reranker), REQ-15 (assessments), REQ-16 (parallelism)

**Deliverables**:
- Writer Agent with multi-query retrieval + Qwen3-Reranker-8B re-ranking
- Grounded content generation with citation tracking
- Assessment Agent generating MCQ, T/F, Matching from source chunks
- Answer validation against source material
- Parallel lesson generation via LangGraph `Send` API
- Full LangGraph pipeline connecting Architect → Writer → Assessment

---

### Phase 5: SCORM Packaging & HTML Templates
**Status**: ⬜ Not Started
**Objective**: Create premium SCORM 1.2 HTML templates and the full packaging pipeline
**Requirements**: REQ-17 (HTML design), REQ-18 (SCORM API), REQ-19 (manifest), REQ-20 (ZIP), REQ-21 (Chamilo)

**Deliverables**:
- Premium HTML/CSS lesson template (frontend-design skill, corporate aesthetic)
- Interactive assessment UI (MCQ, T/F, Matching with client-side scoring)
- `scorm_api.js` — SCORM 1.2 JavaScript wrapper (LMSInitialize, LMSSetValue, etc.)
- `imsmanifest.xml` generation via Jinja2
- ZIP packaging with proper structure
- Configurable mastery score
- Lesson navigation (prev/next)

---

### Phase 6: Integration, CLI & End-to-End Testing
**Status**: ⬜ Not Started
**Objective**: Wire everything together, polish the CLI, and validate the full pipeline including Chamilo upload
**Requirements**: All

**Deliverables**:
- Full end-to-end pipeline: `docs/ → SCORM ZIP`
- CLI with all flags (`--docs`, `--config`, `--output`, `--mastery-score`)
- Error handling and progress reporting
- README with setup instructions (vLLM, uv, infrastructure)
- Chamilo upload verification
- Performance optimization (parallelism tuning)
