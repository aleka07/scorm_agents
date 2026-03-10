# REQUIREMENTS.md

## Format
| ID | Requirement | Source | Status |
|----|-------------|--------|--------|
| REQ-01 | Project structure with `uv` venv, `pyproject.toml`, `src/scorm_agents/` layout | SPEC: Goals | Pending |
| REQ-02 | Configuration system for LLM, embedding, reranker endpoints and ChromaDB path | SPEC: Tech Stack | Pending |
| REQ-03 | OpenAI-compatible client wrappers for all three model services | SPEC: Infrastructure | Pending |
| REQ-04 | Docling `DocumentConverter` processes PDF, DOCX, PPTX files | SPEC: Goal 1 | Pending |
| REQ-05 | `HierarchicalChunker` splits documents preserving structure and metadata | SPEC: Architecture | Pending |
| REQ-06 | Qwen3-Embedding-8B batch embedding via vLLM `/v1/embeddings` | SPEC: Tech Stack | Pending |
| REQ-07 | ChromaDB persistent vector store with metadata filtering | SPEC: Tech Stack | Pending |
| REQ-08 | Adaptive summarization: single-shot (≤50 pages) or map-reduce (>50 pages) | SPEC: RAG Strategy | Pending |
| REQ-09 | Architect Agent retrieval tools: `list_documents`, `get_document_summary`, `get_document_toc`, `search_documents` | SPEC: Architecture | Pending |
| REQ-10 | Course structure generation: modules → lessons → learning objectives | SPEC: Goal 3 | Pending |
| REQ-11 | Interactive CLI approval loop for course structure | SPEC: Goal 3 | Pending |
| REQ-12 | Writer Agent generates RAG-grounded lesson content per lesson | SPEC: Goal 2 | Pending |
| REQ-13 | Multi-query retrieval (3-5 query variations per topic) | SPEC: RAG Strategy | Pending |
| REQ-14 | Qwen3-Reranker-8B re-ranking (top-50 → top-10) | SPEC: RAG Strategy | Pending |
| REQ-15 | Assessment Agent generates MCQ, T/F, Matching with source-verified answers | SPEC: Goal 4 | Pending |
| REQ-16 | Parallel lesson generation via LangGraph `Send` API + asyncio | SPEC: Parallelism | Pending |
| REQ-17 | Premium HTML/CSS SCORM lesson templates (frontend-design skill) | SPEC: Goal 5 | Pending |
| REQ-18 | `scorm_api.js` SCORM 1.2 JavaScript wrapper | SPEC: Architecture | Pending |
| REQ-19 | `imsmanifest.xml` generation with proper organization/resources | SPEC: Architecture | Pending |
| REQ-20 | ZIP packaging with correct SCORM 1.2 structure | SPEC: Goal 5 | Pending |
| REQ-21 | Chamilo LMS upload and playback compatibility | SPEC: Goal 5 | Pending |
