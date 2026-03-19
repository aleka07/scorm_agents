# Golden Dataset

## Format

```json
{
  "version": "1.0",
  "created_at": "2026-03-19",
  "description": "...",
  "documents": ["doc_id_1", "doc_id_2"],
  "queries": [
    {
      "query_id": "q001",
      "query": "Natural language search query",
      "relevant_chunk_ids": ["doc_id_1_42"],
      "doc_scope": "doc_id_1",
      "difficulty": "easy|medium|hard",
      "category": "definition|procedure|comparison|factual"
    }
  ]
}
```

## Fields

| Field | Required | Description |
|-------|----------|-------------|
| `query_id` | ✅ | Unique query identifier |
| `query` | ✅ | Natural language search query |
| `relevant_chunk_ids` | ✅ | List of ChromaDB chunk IDs that answer this query |
| `doc_scope` | ❌ | Document ID for scoped evaluation (legacy) |
| `difficulty` | ❌ | easy / medium / hard |
| `category` | ❌ | definition / procedure / comparison / factual |

## Commands

```bash
# Validate dataset against ChromaDB
uv run python -m scorm_agents.evaluation.golden validate

# Generate new queries
uv run python -m scorm_agents.evaluation.golden generate --chunks-per-doc 50
```
