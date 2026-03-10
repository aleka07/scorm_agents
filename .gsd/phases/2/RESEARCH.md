# Phase 2 Research: Document Ingestion & RAG Pipeline

> **Discovery Level**: 2 — Standard Research
> **Date**: 2026-03-10

## Key Findings

### 1. Docling API

**DocumentConverter** — main entry point for document processing:
```python
from docling.document_converter import DocumentConverter, PdfFormatOption, WordFormatOption, PowerpointFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions

converter = DocumentConverter(
    allowed_formats=[InputFormat.PDF, InputFormat.DOCX, InputFormat.PPTX],
    format_options={
        InputFormat.PDF: PdfFormatOption(pipeline_options=PdfPipelineOptions()),
        InputFormat.DOCX: WordFormatOption(),
        InputFormat.PPTX: PowerpointFormatOption(),
    }
)

result = converter.convert("./document.pdf")
# result.document → DoclingDocument
# result.document.tables → list
# result.document.pictures → list
```

**HierarchicalChunker** — preserves document structure:
```python
from docling.chunking import HierarchicalChunker
# Alternative import: from docling_core.transforms.chunker import HierarchicalChunker

chunker = HierarchicalChunker()
doc_chunks = list(chunker.chunk(result.document))
# Each chunk has: chunk.text, chunk metadata with headers/captions
```

Key notes:
- HierarchicalChunker creates one chunk per detected element, merging list items by default
- Attaches headers and captions as metadata to each chunk
- Document title can be concatenated to chunks for better retrieval context

### 2. ChromaDB API

**PersistentClient** — local persistent storage:
```python
import chromadb

client = chromadb.PersistentClient(path="./data/chroma")
collection = client.get_or_create_collection("documents")

# Add with pre-computed embeddings
collection.add(
    ids=["chunk_0", "chunk_1"],
    documents=["text 1", "text 2"],
    metadatas=[{"doc_id": "doc1", "source": "file.pdf"}, ...],
    embeddings=[[0.1, 0.2, ...], [0.3, 0.4, ...]],
)

# Query with embedding
results = collection.query(
    query_embeddings=[[0.1, 0.2, ...]],
    n_results=50,
    where={"doc_id": "doc1"},  # metadata filter
)
```

Key notes:
- Use `get_or_create_collection` for idempotency
- Store pre-computed embeddings from Qwen3-Embedding-8B (don't use ChromaDB's built-in embedding functions)
- Metadata filtering supports `$eq`, `$ne`, `$gt`, `$gte`, `$lt`, `$lte`, `$in`, `$nin`, `$and`, `$or`
- `where_document` supports `$contains` for keyword search

### 3. Adaptive Summarization Strategy

From SPEC.md:
- **Small docs** (≤~50 pages / ~130K tokens): Single-shot summarization
- **Large docs** (>~50 pages): Map-reduce — sections summarized in parallel, then merged

Implementation plan:
- Token counting via `tiktoken` or simple character-based estimation
- Map: summarize each Docling section independently (parallel LLM calls)
- Reduce: merge section summaries into final document summary + TOC
- Store summaries in ChromaDB metadata or separate collection

### 4. Dependencies to Add

| Package | Purpose |
|---------|---------|
| `docling` | Document processing (PDF, DOCX, PPTX) |
| `chromadb` | Vector store |
| `docling-core` | HierarchicalChunker (comes with docling) |

### 5. Module Structure Design

```
src/scorm_agents/
├── ingestion/
│   ├── __init__.py
│   ├── converter.py      # Docling DocumentConverter wrapper
│   ├── chunker.py         # HierarchicalChunker wrapper  
│   ├── store.py           # ChromaDB vector store operations
│   ├── embedder.py        # Batch embedding pipeline
│   ├── summarizer.py      # Adaptive summarization (single-shot / map-reduce)
│   └── pipeline.py        # Orchestrator: folder → indexed store + summaries
```
