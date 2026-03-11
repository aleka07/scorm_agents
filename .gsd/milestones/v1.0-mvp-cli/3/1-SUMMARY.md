---
phase: 3
plan: 1
wave: 1
---

# Summary: Architect Agent Tools & Course Schema

## What was done

### Task 1: Course structure data model
- Created `src/scorm_agents/architect/schema.py` with 4 dataclasses:
  - `LearningObjective`, `Lesson`, `Module`, `CourseStructure`
- `CourseStructure.to_json()` / `from_json()` for serialization round-trip
- `CourseStructure.from_yaml()` supports both simple SPEC format (flat lesson list) and full nested format
- Added `pyyaml` dependency

### Task 2: Architect retrieval tools
- Created `src/scorm_agents/architect/tools.py` with `create_architect_tools(settings)` factory
- 4 tools via `@tool` decorator closures:
  1. `list_documents()` — lists all ingested docs from summaries dir
  2. `get_document_summary(doc_id)` — returns summary text
  3. `get_document_toc(doc_id)` — returns TOC
  4. `search_documents(query, doc_id?)` — async semantic search via VectorStore + embed_query

## Verification
- All dataclasses importable ✓
- JSON round-trip verified ✓
- YAML simple format parsing verified ✓
- All 4 tools importable via factory ✓
