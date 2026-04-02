"""ChromaDB persistent vector store for document chunks."""

import chromadb

from scorm_agents.config import Settings

COLLECTION_NAME = "document_chunks"


class VectorStore:
    """ChromaDB persistent vector store for document chunks.

    Uses cosine similarity for Qwen3-Embedding-8B vectors.
    Embeddings are pre-computed externally (not by ChromaDB).
    """

    def __init__(self, settings: Settings) -> None:
        self.client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(
        self,
        ids: list[str],
        documents: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict],
    ) -> None:
        """Add embedded chunks to the collection in batches.

        Args:
            ids: Unique chunk identifiers.
            documents: Chunk text content.
            embeddings: Pre-computed embedding vectors.
            metadatas: Chunk metadata dicts (doc_id, doc_name, etc.).
        """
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
        include: list[str] | None = None,
    ) -> dict:
        """Query the collection with embedding vectors.

        Args:
            query_embeddings: Query embedding vectors.
            n_results: Maximum number of results to return.
            where: Optional metadata filter dict.
            include: Optional list of ChromaDB include fields
                (e.g. ["documents", "metadatas", "distances"]).

        Returns:
            ChromaDB query results dict.
        """
        kwargs = {
            "query_embeddings": query_embeddings,
            "n_results": n_results,
        }
        if where:
            kwargs["where"] = where
        if include:
            kwargs["include"] = include
        return self.collection.query(**kwargs)

    def has_document(self, doc_id: str) -> bool:
        """Check if a document is already indexed (by doc_id metadata)."""
        results = self.collection.get(
            where={"doc_id": doc_id},
            limit=1,
            include=[],
        )
        return len(results["ids"]) > 0

    def get_document_ids(self) -> list[str]:
        """Get sorted list of unique document IDs in the store."""
        results = self.collection.get(include=["metadatas"])
        doc_ids = set()
        for meta in results["metadatas"]:
            if "doc_id" in meta:
                doc_ids.add(meta["doc_id"])
        return sorted(doc_ids)

    def get_all_chunks(
        self, doc_ids: list[str] | None = None
    ) -> list[tuple[str, dict]]:
        """Get all chunks (text + metadata) for given doc_ids.

        Returns list of (document_text, metadata_dict) tuples, sorted by chunk_index.
        If doc_ids is None, returns all chunks in the store.
        """
        kwargs: dict = {"include": ["documents", "metadatas"]}
        if doc_ids:
            if len(doc_ids) == 1:
                kwargs["where"] = {"doc_id": doc_ids[0]}
            else:
                kwargs["where"] = {"doc_id": {"$in": doc_ids}}
        results = self.collection.get(**kwargs)
        # Zip and sort by chunk_index
        pairs = list(zip(results["documents"], results["metadatas"]))
        pairs.sort(key=lambda p: p[1].get("chunk_index", 0))
        return pairs

    def count(self) -> int:
        """Return the number of chunks in the collection."""
        return self.collection.count()

    def reset(self) -> None:
        """Delete and recreate the collection."""
        self.client.delete_collection(COLLECTION_NAME)
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
