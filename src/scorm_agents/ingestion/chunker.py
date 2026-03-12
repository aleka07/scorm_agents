"""Hybrid chunking of Docling documents with token-aware merging and contextual metadata."""

from dataclasses import dataclass, field

from docling.chunking import HybridChunker


@dataclass
class DocumentChunk:
    """A chunk of text with metadata from a processed document."""

    text: str
    doc_id: str  # unique document identifier (filename stem)
    doc_name: str  # original filename
    chunk_index: int  # position in document
    headings: list[str] = field(default_factory=list)  # hierarchical headings


def chunk_document(
    docling_document,
    doc_id: str,
    doc_name: str,
    max_tokens: int = 1024,
    merge_peers: bool = True,
) -> list[DocumentChunk]:
    """Chunk a DoclingDocument using HybridChunker with token-aware merging.

    Uses Docling's HybridChunker which:
    - Splits oversized chunks to respect max_tokens limit
    - Merges undersized adjacent chunks under the same heading (merge_peers)
    - Provides contextualize() to prepend heading/section metadata into chunk text

    Args:
        docling_document: A Docling Document object (result.document).
        doc_id: Unique identifier for this document (typically filename stem).
        doc_name: Original filename.
        max_tokens: Maximum tokens per chunk (default 1024, ~500-1500 token range).
        merge_peers: Whether to merge undersized adjacent chunks (default True).

    Returns:
        List of DocumentChunk with contextualized text and metadata.
    """
    chunker = HybridChunker(
        tokenizer="Qwen/Qwen3-Embedding-8B",
        max_tokens=max_tokens,
        merge_peers=merge_peers,
    )
    raw_chunks = list(chunker.chunk(docling_document))

    chunks = []
    for idx, chunk in enumerate(raw_chunks):
        # Extract heading hierarchy from chunk metadata
        headings: list[str] = []
        if hasattr(chunk, "meta") and hasattr(chunk.meta, "headings"):
            headings = chunk.meta.headings or []

        # Use contextualize() to prepend heading/section metadata into chunk text.
        # This ensures embeddings capture the document structure context.
        contextualized_text = chunker.contextualize(chunk)

        chunks.append(
            DocumentChunk(
                text=contextualized_text,
                doc_id=doc_id,
                doc_name=doc_name,
                chunk_index=idx,
                headings=list(headings),
            )
        )

    return chunks
