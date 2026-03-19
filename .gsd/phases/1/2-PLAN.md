---
phase: 1
plan: 2
wave: 2
---

# Plan 1.2: Golden Dataset Population & Validation

## Objective
Use the generation script from Plan 1.1 to produce the full draft dataset, then validate and finalize `tests/fixtures/golden_dataset.json` with 50-60 annotated query-chunk pairs. Create a validation script to ensure dataset integrity.

## Context
- .gsd/SPEC.md
- .gsd/phases/1/RESEARCH.md
- tests/fixtures/golden_dataset.json — schema from Plan 1.1
- scripts/generate_golden_queries.py — generation script from Plan 1.1
- scripts/inspect_chunks.py — chunk inspector from Plan 1.1
- src/scorm_agents/ingestion/store.py — VectorStore

## Tasks

<task type="auto">
  <name>Generate full draft golden dataset</name>
  <files>
    tests/fixtures/golden_dataset_draft.json
  </files>
  <action>
    1. Run `scripts/generate_golden_queries.py --chunks-per-doc 30 --output tests/fixtures/golden_dataset_draft.json`
    2. This produces ~60 draft query-chunk pairs (30 per document)
    3. The output is a draft that needs human review before becoming the final dataset
    
    This is an LLM-intensive step — requires embedding service + LLM service running.
  </action>
  <verify>python -c "import json; d = json.load(open('tests/fixtures/golden_dataset_draft.json')); print(f'Draft: {len(d[\"queries\"])} queries'); assert len(d['queries']) >= 40"</verify>
  <done>Draft golden dataset with 50-60 LLM-generated query-chunk pairs exists</done>
</task>

<task type="checkpoint:human-verify">
  <name>Human review of draft golden dataset</name>
  <files>
    tests/fixtures/golden_dataset_draft.json
    tests/fixtures/golden_dataset.json
  </files>
  <action>
    After draft generation, present the draft to the user for review:
    1. User reviews query quality — remove trivial/nonsensical queries
    2. User adds additional `relevant_chunk_ids` where applicable (one query → multiple relevant chunks)
    3. User adjusts difficulty/category tags as needed
    4. Use `scripts/inspect_chunks.py` to look up chunk content when uncertain
    5. Copy reviewed dataset to `tests/fixtures/golden_dataset.json`
    
    Target: 50-60 high-quality pairs after review.
  </action>
  <verify>python -c "import json; d = json.load(open('tests/fixtures/golden_dataset.json')); print(f'Final: {len(d[\"queries\"])} queries'); assert len(d['queries']) >= 30"</verify>
  <done>golden_dataset.json contains 30+ reviewed, human-validated query-chunk pairs</done>
</task>

<task type="auto">
  <name>Create golden dataset validation script</name>
  <files>
    scripts/validate_golden_dataset.py
  </files>
  <action>
    1. Create `scripts/validate_golden_dataset.py` that:
       - Loads `tests/fixtures/golden_dataset.json`
       - Validates that all `relevant_chunk_ids` actually exist in ChromaDB
       - Checks for duplicate query IDs
       - Validates required fields per query (query_id, query, relevant_chunk_ids)
       - Reports statistics: total queries, queries per doc, difficulty distribution, avg relevant chunks per query
    2. Exit code 0 on success, 1 on validation errors
    3. Use existing `VectorStore` to verify chunk ID existence
  </action>
  <verify>uv run python scripts/validate_golden_dataset.py</verify>
  <done>Validation script passes on the final golden_dataset.json, confirming all chunk IDs exist in ChromaDB</done>
</task>

## Success Criteria
- [ ] `tests/fixtures/golden_dataset.json` contains ≥30 validated query-chunk pairs
- [ ] All `relevant_chunk_ids` verified to exist in ChromaDB
- [ ] Dataset covers both documents (digital_twin_book, lets-go)
- [ ] Mix of difficulty levels: easy, medium, hard
- [ ] Mix of categories: definition, procedure, comparison, factual
- [ ] Validation script passes with exit code 0
