"""Document ingestion pipeline — conversion, chunking, embedding, vector storage, and summarization."""

from scorm_agents.ingestion.chunker import DocumentChunk, chunk_document
from scorm_agents.ingestion.converter import (
    SUPPORTED_EXTENSIONS,
    convert_document,
    create_converter,
    discover_documents,
)
from scorm_agents.ingestion.docling_client import DoclingServeClient
from scorm_agents.ingestion.embedder import embed_chunks, embed_query
from scorm_agents.ingestion.pipeline import IngestionResult, ingest_documents
from scorm_agents.ingestion.store import VectorStore
from scorm_agents.ingestion.summarizer import DocumentSummary

__all__ = [
    "DoclingServeClient",
    "DocumentChunk",
    "DocumentSummary",
    "IngestionResult",
    "SUPPORTED_EXTENSIONS",
    "VectorStore",
    "chunk_document",
    "convert_document",
    "create_converter",
    "discover_documents",
    "embed_chunks",
    "embed_query",
    "ingest_documents",
]
