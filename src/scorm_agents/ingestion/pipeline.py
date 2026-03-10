"""Ingestion pipeline orchestrator — folder of documents to indexed vector store + summaries."""

import asyncio
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from scorm_agents.clients import create_embeddings, create_llm
from scorm_agents.config import Settings
from scorm_agents.ingestion.chunker import DocumentChunk, chunk_document
from scorm_agents.ingestion.converter import (
    convert_document,
    create_converter,
    discover_documents,
)
from scorm_agents.ingestion.embedder import embed_chunks
from scorm_agents.ingestion.store import VectorStore
from scorm_agents.ingestion.summarizer import DocumentSummary, summarize_document


@dataclass
class IngestionResult:
    """Result of ingesting a document folder."""

    total_documents: int
    total_chunks: int
    summaries: list[DocumentSummary]


async def ingest_documents(
    docs_dir: Path,
    settings: Settings,
    on_progress: Callable[[str], None] | None = None,
) -> IngestionResult:
    """Full ingestion pipeline: folder → indexed vector store + summaries.

    Steps:
    1. Discover documents in docs_dir
    2. Convert each document via Docling
    3. Chunk each converted document
    4. Embed all chunks via Qwen3-Embedding-8B
    5. Insert into ChromaDB
    6. Summarize each document (adaptive)
    7. Store summaries to disk for Architect Agent
    """

    def log(msg: str) -> None:
        if on_progress:
            on_progress(msg)

    # 1. Discover
    files = discover_documents(docs_dir)
    if not files:
        raise ValueError(f"No supported documents found in {docs_dir}")
    log(f"Found {len(files)} documents")

    # 2. Convert (CPU-bound, sequential — Docling is not async)
    converter = create_converter()
    all_chunks: list[DocumentChunk] = []
    doc_texts: dict[str, tuple[str, str]] = {}  # doc_id -> (doc_name, full_text)

    for file_path in files:
        doc_id = file_path.stem
        doc_name = file_path.name
        log(f"Converting: {doc_name}")

        result = convert_document(converter, file_path)

        # 3. Chunk
        chunks = chunk_document(result.document, doc_id, doc_name)
        all_chunks.extend(chunks)
        log(f"  → {len(chunks)} chunks")

        # Save full text for summarization
        full_text = "\n\n".join(c.text for c in chunks)
        doc_texts[doc_id] = (doc_name, full_text)

    log(f"Total: {len(all_chunks)} chunks from {len(files)} documents")

    # 4. Embed
    log("Embedding chunks...")
    embeddings_client = create_embeddings(settings)
    embeddings = await embed_chunks(embeddings_client, all_chunks)

    # 5. Store in ChromaDB
    log("Indexing in ChromaDB...")
    store = VectorStore(settings)
    store.add_chunks(
        ids=[f"{c.doc_id}_{c.chunk_index}" for c in all_chunks],
        documents=[c.text for c in all_chunks],
        embeddings=embeddings,
        metadatas=[
            {
                "doc_id": c.doc_id,
                "doc_name": c.doc_name,
                "chunk_index": c.chunk_index,
                "headings": json.dumps(c.headings, ensure_ascii=False),
            }
            for c in all_chunks
        ],
    )
    log(f"Indexed {store.count()} chunks")

    # 6. Summarize (all docs in parallel)
    log("Generating summaries...")
    llm = create_llm(settings)
    summary_tasks = [
        summarize_document(llm, doc_id, doc_name, full_text)
        for doc_id, (doc_name, full_text) in doc_texts.items()
    ]
    summaries = await asyncio.gather(*summary_tasks)

    # 7. Save summaries to disk
    summaries_dir = Path(settings.chroma_persist_dir).parent / "summaries"
    summaries_dir.mkdir(parents=True, exist_ok=True)
    for summary in summaries:
        from dataclasses import asdict

        summary_path = summaries_dir / f"{summary.doc_id}.json"
        summary_path.write_text(
            json.dumps(asdict(summary), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    log(f"Saved {len(summaries)} summaries")

    return IngestionResult(
        total_documents=len(files),
        total_chunks=len(all_chunks),
        summaries=list(summaries),
    )
