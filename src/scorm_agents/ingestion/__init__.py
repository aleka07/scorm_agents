"""Document ingestion pipeline — conversion, chunking, embedding, and vector storage."""

from scorm_agents.ingestion.chunker import DocumentChunk, chunk_document
from scorm_agents.ingestion.converter import (
    SUPPORTED_EXTENSIONS,
    convert_document,
    create_converter,
    discover_documents,
)
from scorm_agents.ingestion.embedder import embed_chunks, embed_query
from scorm_agents.ingestion.store import VectorStore

__all__ = [
    "SUPPORTED_EXTENSIONS",
    "DocumentChunk",
    "VectorStore",
    "chunk_document",
    "convert_document",
    "create_converter",
    "discover_documents",
    "embed_chunks",
    "embed_query",
]
