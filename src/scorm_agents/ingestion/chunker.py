"""Hierarchical chunking of Docling documents with metadata preservation."""

from dataclasses import dataclass, field

from docling.chunking import HierarchicalChunker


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
) -> list[DocumentChunk]:
    """Chunk a DoclingDocument using HierarchicalChunker.

    Args:
        docling_document: A Docling Document object (result.document).
        doc_id: Unique identifier for this document (typically filename stem).
        doc_name: Original filename.

    Returns:
        List of DocumentChunk with text and metadata.
    """
    chunker = HierarchicalChunker()
    raw_chunks = list(chunker.chunk(docling_document))

    chunks = []
    for idx, chunk in enumerate(raw_chunks):
        # Extract heading hierarchy from chunk metadata
        headings: list[str] = []
        if hasattr(chunk, "meta") and hasattr(chunk.meta, "headings"):
            headings = chunk.meta.headings or []

        chunks.append(
            DocumentChunk(
                text=chunk.text,
                doc_id=doc_id,
                doc_name=doc_name,
                chunk_index=idx,
                headings=list(headings),
            )
        )

    return chunks
