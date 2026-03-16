"""Document ingestion pipeline — conversion, chunking, embedding, vector storage, and summarization."""

from scorm_agents.ingestion.chapter_extractor import Chapter, TocEntry
from scorm_agents.ingestion.chunker import DocumentChunk, chunk_document
from scorm_agents.ingestion.converter import (
    SUPPORTED_EXTENSIONS,
    convert_document,
    create_converter,
    discover_documents,
)
from scorm_agents.ingestion.docling_client import ConversionResult, DoclingServeClient
from scorm_agents.ingestion.embedder import embed_chunks, embed_query
from scorm_agents.ingestion.pipeline import IngestionResult, ingest_documents
from scorm_agents.ingestion.store import VectorStore
from scorm_agents.ingestion.summarizer import EducationalProfile

__all__ = [
    "Chapter",
    "ConversionResult",
    "DoclingServeClient",
    "DocumentChunk",
    "EducationalProfile",
    "IngestionResult",
    "SUPPORTED_EXTENSIONS",
    "TocEntry",
    "VectorStore",
    "chunk_document",
    "convert_document",
    "create_converter",
    "discover_documents",
    "embed_chunks",
    "embed_query",
    "ingest_documents",
]
