# Golden Dataset for Retrieval Evaluation

This directory contains the golden dataset used to evaluate retrieval quality
(Precision@k, Recall@k) of the RAG pipeline.

## Files

| File | Description |
|------|-------------|
| `golden_dataset.json` | **Final** annotated query–chunk pairs (human-reviewed) |
| `golden_dataset_draft.json` | LLM-generated draft (before human review) |

## Schema

```json
{
  "version": "1.0",
  "created_at": "2026-03-19",
  "description": "...",
  "documents": ["digital_twin_book", "lets-go"],
  "queries": [
    {
      "query_id": "q001",
      "query": "Что такое цифровой двойник?",
      "relevant_chunk_ids": ["digital_twin_book_12", "digital_twin_book_15"],
      "doc_scope": "digital_twin_book",
      "difficulty": "easy",
      "category": "definition"
    }
  ]
}
```

### Query Fields

| Field | Type | Description |
|-------|------|-------------|
| `query_id` | string | Unique identifier (e.g. `q001`) |
| `query` | string | Natural-language search query |
| `relevant_chunk_ids` | string[] | Chunk IDs containing the answer |
| `doc_scope` | string | Document the query targets |
| `difficulty` | enum | `easy` / `medium` / `hard` |
| `category` | enum | `definition` / `procedure` / `comparison` / `factual` |

### Chunk ID Format

Chunk IDs follow the pattern `{doc_id}_{chunk_index}`, e.g. `digital_twin_book_42`.
They are deterministic and depend on the chunking pipeline output.

## Regenerating

```bash
# 1. Generate draft via LLM
uv run python scripts/generate_golden_queries.py \
  --chunks-per-doc 30 \
  --output tests/fixtures/golden_dataset_draft.json

# 2. Review draft, then copy to final
cp tests/fixtures/golden_dataset_draft.json tests/fixtures/golden_dataset.json

# 3. Validate
uv run python scripts/validate_golden_dataset.py
```
