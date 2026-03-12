# Plan 4h.1 Summary: HybridChunker Upgrade

## Changes
- `config.py`: Added `chunk_max_tokens=1024`, `chunk_merge_peers=True`
- `chunker.py`: Replaced `HierarchicalChunker` → `HybridChunker` with Qwen3-Embedding-8B tokenizer, `contextualize()` for heading metadata
- `pipeline.py`: Passes chunk settings from `Settings` to `chunk_document()`

## Verification
Re-ingested `lets-go.pdf` (7MB):
- **Before**: Hundreds of 1-sentence chunks (5-20 words each)
- **After**: 321 chunks, avg 216 words, median 165, max 659, avg 1427 chars
- Chunks include contextual headings (e.g. "Contents", "Introduction")

Commit: `519dc08`
