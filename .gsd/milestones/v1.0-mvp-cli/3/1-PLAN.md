---
phase: 3
plan: 1
wave: 1
---

# Plan 3.1: Architect Agent Tools & Course Schema

## Objective
Create the retrieval tools that the Architect Agent will use to explore ingested documents, and define the course structure data model. These are the building blocks that Plan 3.2 (agent) and Plan 3.3 (CLI integration) depend on.

## Context
- .gsd/SPEC.md (REQ-09: retrieval tools, REQ-10: course structure)
- src/scorm_agents/ingestion/store.py (`VectorStore` with `query()`, `get_document_ids()`)
- src/scorm_agents/ingestion/embedder.py (`embed_query()`)
- src/scorm_agents/ingestion/summarizer.py (`DocumentSummary` dataclass)
- src/scorm_agents/config.py (`Settings`)
- data/summaries/*.json (persisted summaries from ingestion)

## Tasks

<task type="auto">
  <name>Course structure data model</name>
  <files>src/scorm_agents/architect/__init__.py, src/scorm_agents/architect/schema.py</files>
  <action>
    Create `src/scorm_agents/architect/` package with:

    **schema.py** — Course structure dataclasses:
    - `LearningObjective(text: str)`
    - `Lesson(title: str, objectives: list[LearningObjective], description: str)`
    - `Module(title: str, lessons: list[Lesson])`
    - `CourseStructure(title: str, description: str, modules: list[Module])`
    - All decorated with `@dataclass` and JSON-serializable via `dataclasses.asdict()`
    - Add `CourseStructure.to_json() -> str` and `CourseStructure.from_json(data: str) -> CourseStructure` convenience methods
    - Add `CourseStructure.from_yaml(path: Path) -> CourseStructure` for manual config override (SPEC REQ-11)

    **__init__.py** — export public API

    WHY dataclasses and not Pydantic: consistency with Phase 2 (`DocumentSummary`, `DocumentChunk`). Keep it simple.
  </action>
  <verify>python -c "from scorm_agents.architect.schema import CourseStructure, Module, Lesson, LearningObjective; print('OK')"</verify>
  <done>All four dataclasses importable; to_json/from_json round-trip works; from_yaml parses a sample YAML</done>
</task>

<task type="auto">
  <name>Architect retrieval tools</name>
  <files>src/scorm_agents/architect/tools.py</files>
  <action>
    Create `tools.py` with factory function `create_architect_tools(settings: Settings) -> list[Callable]` that returns LangChain-compatible tool functions:

    1. **list_documents()** — Reads `data/summaries/` directory, returns list of `{doc_id, doc_name}` dicts
       - Source: glob `Path(settings.chroma_persist_dir).parent / "summaries" / "*.json"`

    2. **get_document_summary(doc_id: str)** — Reads `data/summaries/{doc_id}.json`, returns the summary text
       - Source: JSON file from ingestion pipeline

    3. **get_document_toc(doc_id: str)** — Reads same JSON file, returns the TOC field
       - Source: same JSON file, `toc` field

    4. **search_documents(query: str, doc_id: str | None = None)** — Semantic search:
       - Embed query via `embed_query(embeddings_client, query)`
       - Query `VectorStore.query(query_embeddings=..., n_results=20, where={"doc_id": doc_id} if doc_id)`
       - Return top results as list of `{text, doc_name, headings}` dicts

    Each function must have clear docstrings (LangChain extracts these for the LLM).
    Use `@tool` decorator from `langchain_core.tools` for automatic LangChain tool conversion.
    Tools capture `settings`, `VectorStore`, and `embeddings_client` via closure inside the factory.

    AVOID: Don't use class-based tools. Plain functions with `@tool` are simpler and work with `create_react_agent`.
  </action>
  <verify>python -c "from scorm_agents.architect.tools import create_architect_tools; print('OK')"</verify>
  <done>All 4 tools importable; factory function returns list of 4 callable tools with proper docstrings</done>
</task>

## Success Criteria
- [ ] `CourseStructure` round-trips through JSON serialization
- [ ] `CourseStructure.from_yaml()` parses sample YAML config matching SPEC format
- [ ] All 4 retrieval tools are importable and have proper docstrings
- [ ] Tools use existing Phase 2 infrastructure (VectorStore, embed_query, summaries dir)
