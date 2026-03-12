---
phase: 4-hotfix
plan: 1
wave: 1
---

# Plan 4h.1: Upgrade Chunker to HybridChunker with Token-Aware Merging

## Objective
Replace the bare `HierarchicalChunker()` with Docling's `HybridChunker` configured with
`max_tokens=1024`, `merge_peers=True`, and a tokenizer aligned to Qwen3-Embedding-8B. Use
the built-in `chunker.contextualize(chunk)` method to prepend heading/section metadata into
each chunk's text before embedding. This single change fixes two of the three TODO items:
tiny chunks AND missing contextual metadata.

## Context
- `.gsd/SPEC.md` — RAG strategy (Level 2 chunk retrieval)
- `src/scorm_agents/ingestion/chunker.py` — Current chunker (55 lines, bare HierarchicalChunker)
- `src/scorm_agents/ingestion/embedder.py` — Embeds raw `chunk.text`
- `src/scorm_agents/ingestion/pipeline.py` — Orchestrates ingestion steps 1-8
- `src/scorm_agents/config.py` — Settings

## Tasks

<task type="auto">
  <name>Upgrade chunker.py to HybridChunker with contextualize()</name>
  <files>src/scorm_agents/ingestion/chunker.py, src/scorm_agents/config.py</files>
  <action>
    1. In `config.py`, add two new settings:
       - `chunk_max_tokens: int = 1024` (500–1500 range, 1024 is a good default)
       - `chunk_merge_peers: bool = True`

    2. In `chunker.py`:
       - Replace `from docling.chunking import HierarchicalChunker` with `from docling.chunking import HybridChunker`
       - Add `chunk_document()` parameter: `max_tokens: int = 1024, merge_peers: bool = True`
       - Create `HybridChunker(tokenizer=tokenizer, max_tokens=max_tokens, merge_peers=merge_peers)`
       - For tokenizer: use `"Qwen/Qwen3-Embedding-8B"` string (HybridChunker accepts HF model name strings)
       - Use `chunker.contextualize(chunk)` to get the text with heading metadata prepended
         instead of bare `chunk.text`. This prepends document section context automatically.
       - Keep the `DocumentChunk` dataclass as-is (its `text` field will now contain contextualized text)

    3. In `pipeline.py`:
       - Pass `settings.chunk_max_tokens` and `settings.chunk_merge_peers` to `chunk_document()`
  </action>
  <verify>
    ```bash
    cd /home/gx10-5/projects/scorm_agents
    uv run python -c "
from docling.chunking import HybridChunker
print('HybridChunker imported successfully')
chunker = HybridChunker(tokenizer='Qwen/Qwen3-Embedding-8B', max_tokens=1024, merge_peers=True)
print(f'Chunker created: {chunker}')
"
    ```
  </verify>
  <done>
    - `chunker.py` uses `HybridChunker` with `max_tokens=1024` and `merge_peers=True`
    - Each chunk's `.text` field contains contextualized text (heading + section prepended)
    - `config.py` has `chunk_max_tokens` and `chunk_merge_peers` settings
    - `pipeline.py` passes settings to `chunk_document()`
  </done>
</task>

<task type="auto">
  <name>Re-ingest test documents to populate ChromaDB with fat chunks</name>
  <files>data/chroma (ChromaDB), data/summaries</files>
  <action>
    After the code change, the old tiny chunks in ChromaDB are stale. We need to:
    1. Delete the existing ChromaDB data directory (`data/chroma`) and summaries (`data/summaries`)
       so smart-skip won't skip the re-ingestion
    2. Run a test pipeline with the `docs/` folder to re-ingest with the new chunker
    3. Verify chunk sizes in ChromaDB are now 500–1500 tokens (not 1 sentence)

    Do NOT delete any source documents — only the indexed data.
  </action>
  <verify>
    ```bash
    cd /home/gx10-5/projects/scorm_agents
    # Check average chunk length in the re-ingested ChromaDB
    uv run python -c "
import chromadb
client = chromadb.PersistentClient(path='./data/chroma')
coll = client.get_collection('document_chunks')
results = coll.get(limit=20, include=['documents', 'metadatas'])
for i, (doc, meta) in enumerate(zip(results['documents'], results['metadatas'])):
    print(f'Chunk {i}: {len(doc)} chars, {len(doc.split())} words | headings: {meta.get(\"headings\", \"?\")}')
    print(f'  Preview: {doc[:150]}...')
    print()
"
    ```
  </verify>
  <done>
    - ChromaDB chunks average 200–600 words (not 5–20 words)
    - Each chunk text starts with contextual heading metadata
    - Total chunk count is significantly lower than before (merged peers)
  </done>
</task>

## Success Criteria
- [ ] `HybridChunker` with `max_tokens=1024` and `merge_peers=True` is used
- [ ] Chunks contain contextualized text (headings prepended via `chunker.contextualize()`)
- [ ] ChromaDB chunks are 200–600 words on average (not 5–20 words like before)
- [ ] Settings are configurable via `SCORM_CHUNK_MAX_TOKENS` and `SCORM_CHUNK_MERGE_PEERS` envvars
