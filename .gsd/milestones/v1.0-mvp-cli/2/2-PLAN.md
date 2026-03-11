---
phase: 2
plan: 2
wave: 1
---

# Plan 2.2: Vector Store & Embedding Pipeline

## Objective
Build the ChromaDB vector store integration and batch embedding pipeline. Chunks from Plan 2.1 get embedded via Qwen3-Embedding-8B and stored in ChromaDB with metadata for retrieval by downstream agents.

## Context
- .gsd/SPEC.md — RAG strategy, embedding/vector store requirements
- .gsd/phases/2/RESEARCH.md — ChromaDB API patterns
- src/scorm_agents/config.py — `chroma_persist_dir`, embedding settings
- src/scorm_agents/clients/embeddings.py — Existing `create_embeddings()` returns `OpenAIEmbeddings`
- src/scorm_agents/ingestion/chunker.py — `DocumentChunk` dataclass (from Plan 2.1)

## Tasks

<task type="auto">
  <name>Add ChromaDB dependency and implement vector store module</name>
  <files>
    pyproject.toml
    src/scorm_agents/ingestion/store.py
  </files>
  <action>
    1. Add `chromadb` to dependencies in `pyproject.toml`
    2. Run `uv sync`
    
    3. Create `store.py` — ChromaDB wrapper:
    
    ```python
    import chromadb
    from scorm_agents.config import Settings
    
    COLLECTION_NAME = "document_chunks"
    
    class VectorStore:
        """ChromaDB persistent vector store for document chunks."""
        
        def __init__(self, settings: Settings) -> None:
            self.client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
            self.collection = self.client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},  # cosine similarity for Qwen3 embeddings
            )
        
        def add_chunks(
            self,
            ids: list[str],
            documents: list[str],
            embeddings: list[list[float]],
            metadatas: list[dict],
        ) -> None:
            """Add embedded chunks to the collection."""
            # ChromaDB has a batch size limit, process in batches of 500
            batch_size = 500
            for i in range(0, len(ids), batch_size):
                end = i + batch_size
                self.collection.add(
                    ids=ids[i:end],
                    documents=documents[i:end],
                    embeddings=embeddings[i:end],
                    metadatas=metadatas[i:end],
                )
        
        def query(
            self,
            query_embeddings: list[list[float]],
            n_results: int = 50,
            where: dict | None = None,
        ) -> dict:
            """Query the collection with embedding vectors."""
            kwargs = {
                "query_embeddings": query_embeddings,
                "n_results": n_results,
            }
            if where:
                kwargs["where"] = where
            return self.collection.query(**kwargs)
        
        def get_document_ids(self) -> list[str]:
            """Get list of unique document IDs in the store."""
            results = self.collection.get(include=["metadatas"])
            doc_ids = set()
            for meta in results["metadatas"]:
                if "doc_id" in meta:
                    doc_ids.add(meta["doc_id"])
            return sorted(doc_ids)
        
        def count(self) -> int:
            return self.collection.count()
        
        def reset(self) -> None:
            """Delete and recreate the collection."""
            self.client.delete_collection(COLLECTION_NAME)
            self.collection = self.client.get_or_create_collection(
                name=COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
    ```
    
    Key constraints:
    - Use `cosine` distance (standard for Qwen3-Embedding-8B)
    - Pre-compute embeddings externally, do NOT use ChromaDB's embedding functions
    - Batch inserts to avoid memory issues with large document sets
    - `get_document_ids()` is needed by Architect Agent tools (Phase 3)
  </action>
  <verify>uv run python -c "import chromadb; from scorm_agents.ingestion.store import VectorStore; print('VectorStore OK')"</verify>
  <done>chromadb installed, VectorStore class wraps PersistentClient with add/query/count/reset</done>
</task>

<task type="auto">
  <name>Implement batch embedding pipeline</name>
  <files>src/scorm_agents/ingestion/embedder.py</files>
  <action>
    Create `embedder.py` — batch embedding using the existing `OpenAIEmbeddings` client:
    
    ```python
    from langchain_openai import OpenAIEmbeddings
    from scorm_agents.ingestion.chunker import DocumentChunk
    
    async def embed_chunks(
        embeddings_client: OpenAIEmbeddings,
        chunks: list[DocumentChunk],
        batch_size: int = 100,
    ) -> list[list[float]]:
        """Embed chunk texts in batches using Qwen3-Embedding-8B.
        
        Args:
            embeddings_client: Configured OpenAIEmbeddings from create_embeddings()
            chunks: List of DocumentChunk objects
            batch_size: Number of texts to embed per API call
            
        Returns:
            List of embedding vectors, parallel to input chunks
        """
        texts = [chunk.text for chunk in chunks]
        all_embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            batch_embeddings = await embeddings_client.aembed_documents(batch)
            all_embeddings.extend(batch_embeddings)
        
        return all_embeddings
    
    async def embed_query(
        embeddings_client: OpenAIEmbeddings,
        query: str,
    ) -> list[float]:
        """Embed a single query for retrieval."""
        return await embeddings_client.aembed_query(query)
    ```
    
    Key constraints:
    - Use `aembed_documents` (async) — LangChain's OpenAIEmbeddings supports it
    - Batch size 100 is conservative; vLLM handles batching internally
    - Return flat list of embeddings parallel to input chunks
    - `embed_query` is a convenience for downstream agents
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.embedder import embed_chunks, embed_query; print('Embedder OK')"</verify>
  <done>embedder.py has async embed_chunks (batched) and embed_query functions</done>
</task>

## Success Criteria
- [ ] `chromadb` dependency installed and importable
- [ ] `VectorStore` wraps PersistentClient with cosine similarity
- [ ] `add_chunks()` stores documents with metadata in batches
- [ ] `query()` supports embedding-based retrieval with optional metadata filter
- [ ] `embed_chunks()` batches texts through OpenAIEmbeddings
- [ ] `embed_query()` embeds a single query string
