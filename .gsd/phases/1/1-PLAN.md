---
phase: 1
plan: 1
wave: 1
---

# Plan 1.1: Golden Dataset Generation Script & Infrastructure

## Objective
Create the tooling and data structures needed to generate a golden dataset of `(query, relevant_chunk_ids)` pairs. This plan delivers the generation script, the `tests/fixtures/` directory, and a helper utility to inspect ChromaDB chunks for manual annotation.

## Context
- .gsd/SPEC.md
- .gsd/phases/1/RESEARCH.md
- src/scorm_agents/ingestion/store.py — VectorStore.query()
- src/scorm_agents/ingestion/embedder.py — embed_query()
- src/scorm_agents/config.py — Settings (chroma_persist_dir, retrieval params)
- src/scorm_agents/clients/embeddings.py — create_embeddings()

## Tasks

<task type="auto">
  <name>Create tests/fixtures/ directory and golden dataset JSON schema</name>
  <files>
    tests/fixtures/golden_dataset.json
    tests/fixtures/README.md
  </files>
  <action>
    1. Create `tests/fixtures/` directory
    2. Create `tests/fixtures/golden_dataset.json` with the schema from RESEARCH.md — start with an empty `queries: []` array and the version/metadata header
    3. Create `tests/fixtures/README.md` documenting the golden dataset format, fields, and how to regenerate
    
    Do NOT populate the queries yet — that's Plan 1.2.
  </action>
  <verify>python -c "import json; d = json.load(open('tests/fixtures/golden_dataset.json')); assert d['version'] == '1.0'; assert 'queries' in d; print('Schema OK')"</verify>
  <done>golden_dataset.json exists with valid schema, 0 queries, parseable by Python</done>
</task>

<task type="auto">
  <name>Create chunk inspection helper script</name>
  <files>
    scripts/inspect_chunks.py
  </files>
  <action>
    1. Create `scripts/inspect_chunks.py` — a CLI tool that:
       - Accepts `--doc-id` to filter by document
       - Accepts `--sample N` to show N random chunks (default: 20)
       - Accepts `--heading-filter TEXT` to filter chunks by heading substring
       - Prints each chunk's ID, heading context, and first 200 chars of text
       - Uses existing `VectorStore` and `Settings` from the codebase
    2. This script is essential for the human reviewer in Plan 1.2 to browse chunks and identify relevant ones for annotation
    
    Do NOT add new dependencies — use only existing packages (chromadb, click/argparse).
    Use `uv run python scripts/inspect_chunks.py` as the entry point.
  </action>
  <verify>uv run python scripts/inspect_chunks.py --doc-id digital_twin_book --sample 5</verify>
  <done>Script prints 5 chunk IDs with heading context and text previews from digital_twin_book</done>
</task>

<task type="auto">
  <name>Create LLM-assisted query generation script</name>
  <files>
    scripts/generate_golden_queries.py
  </files>
  <action>
    1. Create `scripts/generate_golden_queries.py` that:
       - Reads N sampled chunks from ChromaDB (stratified by document and heading)
       - For each chunk, calls the LLM (Qwen3.5-122B via existing `create_llm()`) to generate 1-2 natural-language search queries that this chunk would answer
       - Outputs a draft JSON file with generated query-chunk pairs
       - Uses chunk IDs in `{doc_id}_{chunk_index}` format
       - Tags queries with difficulty (easy/medium/hard) and category (definition/procedure/comparison/factual)
    2. Accepts CLI args:
       - `--chunks-per-doc N` (default: 30) — number of chunks to sample per document
       - `--output PATH` (default: `tests/fixtures/golden_dataset_draft.json`)
       - `--doc-id DOC_ID` (optional filter)
    3. LLM prompt should:
       - Generate queries in the LANGUAGE of the chunk text (Russian for digital_twin_book, English for lets-go)
       - Avoid trivial queries (document title, obvious keywords)
       - Generate queries a real user would ask
    4. Use `asyncio` for LLM calls (batch concurrent calls, max 5 parallel)
    
    Do NOT use RAGAS — keep it simple with our existing LLM.
    Do NOT write final golden_dataset.json — output is a draft for human review.
  </action>
  <verify>uv run python scripts/generate_golden_queries.py --chunks-per-doc 3 --output /tmp/test_golden_draft.json && python -c "import json; d = json.load(open('/tmp/test_golden_draft.json')); print(f'Generated {len(d[\"queries\"])} queries'); assert len(d['queries']) > 0"</verify>
  <done>Script generates draft golden dataset JSON with LLM-generated queries for sampled chunks</done>
</task>

## Success Criteria
- [ ] `tests/fixtures/golden_dataset.json` exists with valid schema
- [ ] `scripts/inspect_chunks.py` runs and shows chunk previews from ChromaDB
- [ ] `scripts/generate_golden_queries.py` generates draft queries via LLM
- [ ] No new dependencies added to pyproject.toml
