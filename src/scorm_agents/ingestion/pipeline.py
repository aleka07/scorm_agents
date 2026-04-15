"""Ingestion pipeline orchestrator — folder of documents to indexed vector store + summaries."""

import asyncio
import json
from collections import OrderedDict
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from scorm_agents.clients import create_embeddings, create_llm
from scorm_agents.config import Settings
from scorm_agents.ingestion.chapter_extractor import (
    Chapter,
    TocEntry,
    export_markdown_from_docling_doc,
    extract_native_toc,
    split_markdown_by_chapters,
)
from scorm_agents.ingestion.chunker import DocumentChunk, chunk_document
from scorm_agents.ingestion.converter import (
    build_doc_id,
    convert_document,
    create_converter,
    discover_documents,
)
from scorm_agents.ingestion.docling_client import DoclingServeClient
from scorm_agents.ingestion.embedder import embed_chunks
from scorm_agents.ingestion.store import VectorStore
from scorm_agents.ingestion.summarizer import (
    SKIP_HEADINGS,
    EducationalProfile,
    summarize_document,
)
from scorm_agents.progress import ProgressCallback, StageType, create_stage_tracker

logger = logging.getLogger(__name__)


class HeadingClassification(BaseModel):
    """LLM classification of non-educational headings."""

    skip_headings: list[str] = Field(
        default_factory=list,
        description="Headings that do NOT contain educational content",
    )


def detect_document_size(
    result,
    extracted_text: str,
    settings: Settings,
) -> tuple[bool, Literal["page_count", "word_count", "none"], dict]:
    """Detect if document is small using hybrid approach.

    Returns:
        Tuple of (is_small, detection_method, metadata_dict)
    """
    # Method 1: Page count from Docling metadata (for PDFs)
    pages = None
    if hasattr(result, "input") and hasattr(result.input, "page_count"):
        pages = result.input.page_count
    elif hasattr(result, "document") and hasattr(result.document, "pages"):
        pages = len(result.document.pages)

    # Method 2: Word count from extracted text (universal fallback)
    words = len(extracted_text.split())

    # Detection logic: OR condition (D-05)
    is_small = False
    method: Literal["page_count", "word_count", "none"] = "none"

    if pages is not None and pages < settings.small_doc_page_threshold:
        is_small = True
        method = "page_count"
    elif words < settings.small_doc_word_threshold:
        is_small = True
        method = "word_count"

    metadata = {
        "pages": pages,
        "words": words,
        "page_threshold": settings.small_doc_page_threshold,
        "word_threshold": settings.small_doc_word_threshold,
    }

    return is_small, method, metadata


def select_chunking_strategy(
    settings: Settings,
    is_small: bool,
) -> tuple[int, bool, bool]:
    """Select chunking parameters based on preservation mode.

    Returns:
        Tuple of (max_tokens, merge_peers, use_heading_filter)
    """
    mode = settings.complete_preservation_mode

    if mode == "always":
        use_preservation = True
    elif mode == "never":
        use_preservation = False
    else:  # auto
        use_preservation = is_small

    if use_preservation:
        return (
            settings.small_doc_chunk_tokens,  # 1000
            False,  # merge_peers
            False,  # use_heading_filter
        )
    else:
        return (
            settings.chunk_max_tokens,  # 512
            settings.chunk_merge_peers,  # True
            True,  # use_heading_filter
        )


@dataclass
class IngestionResult:
    """Result of ingesting a document folder."""

    total_documents: int
    total_chunks: int
    summaries: list[EducationalProfile]
    small_doc_detection: dict = field(default_factory=dict)
    # Format: {doc_id: {"detected_as_small": bool, "method": str, "pages": int|None, "words": int, "strategy": str}}


def _convert_and_chunk_sync(
    converter,
    file_path: Path,
    max_tokens: int,
    merge_peers: bool,
    doc_id_strategy: str,
) -> tuple:
    """CPU-bound: convert + chunk a single document (runs in thread)."""
    result = convert_document(converter, file_path)
    doc_id = build_doc_id(file_path, strategy=doc_id_strategy)
    chunks = chunk_document(
        result.document,
        doc_id,
        file_path.name,
        max_tokens=max_tokens,
        merge_peers=merge_peers,
    )
    return result, chunks


def _chapters_from_chunks(chunks: list[DocumentChunk]) -> list[Chapter]:
    """Build chapters from chunk heading metadata (BUG-2 fix).

    Groups chunks by their first heading (headings[0]).
    Falls back to split_markdown_by_chapters() if no chunks have headings.
    """
    grouped: OrderedDict[str, list[str]] = OrderedDict()
    for chunk in chunks:
        heading = chunk.headings[0] if chunk.headings else None
        if heading:
            grouped.setdefault(heading, []).append(chunk.text)

    if not grouped:
        # No chunks have headings — fallback to old method
        full_text = "\n\n".join(c.text for c in chunks)
        return split_markdown_by_chapters(full_text)

    return [
        Chapter(title=heading, content="\n\n".join(texts))
        for heading, texts in grouped.items()
    ]


def _save_chunks(chunks: list[DocumentChunk], doc_id: str, chunks_dir: Path) -> None:
    """Save chunks as JSON for inspection (5.2d)."""
    chunks_dir.mkdir(parents=True, exist_ok=True)
    chunks_file = chunks_dir / f"{doc_id}_chunks.json"
    serialized = [
        {"text": c.text, "headings": c.headings, "chunk_index": c.chunk_index}
        for c in chunks
    ]
    with open(chunks_file, "w", encoding="utf-8") as f:
        json.dump(serialized, f, ensure_ascii=False, indent=2)
    logger.info("Saved %d chunks to %s", len(serialized), chunks_file)


async def _classify_headings(
    llm: ChatOpenAI,
    chunks: list[DocumentChunk],
    callbacks: list | None = None,
) -> set[str]:
    """Classify document headings via LLM to identify non-educational ones.

    Makes a single LLM call with all unique headings from the document.
    Returns a merged set of LLM-identified + hardcoded SKIP_HEADINGS.
    Falls back to hardcoded SKIP_HEADINGS only on any error.
    """
    # Extract unique top-level headings
    unique_headings = sorted({c.headings[0] for c in chunks if c.headings})
    if not unique_headings:
        return set(SKIP_HEADINGS)

    config = {"callbacks": callbacks} if callbacks else {}
    headings_list = "\n".join(f"- {h}" for h in unique_headings)

    prompt = (
        "You are given a list of section headings from an academic/educational document.\n"
        "Identify which headings do NOT contain educational content "
        "(e.g. References, Bibliography, Acknowledgements, Author Bio, Index, "
        "Table of Contents, Appendix with only citations).\n\n"
        f"Headings:\n{headings_list}\n\n"
        "Return ONLY the non-educational headings. If all headings are educational, "
        "return an empty list."
    )

    try:
        structured_llm = llm.with_structured_output(
            HeadingClassification, method="json_schema"
        )
        result = await structured_llm.ainvoke(
            [HumanMessage(content=prompt)], config=config
        )
        llm_skip = set(result.skip_headings) if result.skip_headings else set()
    except Exception as exc:
        logger.warning(
            "Structured heading classification failed (%s), using hardcoded only", exc
        )
        llm_skip = set()

    # Merge with hardcoded SKIP_HEADINGS (case-sensitive from LLM, lowercase from hardcoded)
    merged = llm_skip | set(SKIP_HEADINGS)
    logger.info(
        "Heading classifier: skip %d headings (LLM: %d, hardcoded: %d)",
        len(merged),
        len(llm_skip),
        len(SKIP_HEADINGS),
    )
    return merged


async def ingest_documents(
    docs_dir: Path,
    settings: Settings,
    on_progress: ProgressCallback | None = None,
    callbacks: list | None = None,
    doc_id_strategy: str = "stem",
) -> IngestionResult:
    """Full ingestion pipeline: folder → indexed vector store + summaries.

    Steps:
    1. Discover documents in docs_dir
    2. Check which documents are already ingested (smart skip)
    3. Convert new documents via Docling
    4. Chunk each converted document
    5. Extract TOC and split chapters (ADR-025, ADR-026)
    6. Embed all new chunks via Qwen3-Embedding-8B
    7. Insert into ChromaDB
    8. Summarize new documents (Hybrid B+C educational profile)
    9. Store summaries to disk for Architect Agent
    """
    tracker = create_stage_tracker(StageType.INGESTION, on_progress)
    tracker.start("Beginning document ingestion")

    # 1. Discover
    files = discover_documents(docs_dir)
    if not files:
        raise ValueError(f"No supported documents found in {docs_dir}")
    tracker.update(f"Found {len(files)} documents")

    # Prepare store + summaries dir early for skip checks
    store = VectorStore(settings)
    summaries_dir = Path(settings.chroma_persist_dir).parent / "summaries"
    summaries_dir.mkdir(parents=True, exist_ok=True)

    # 2. Smart skip — check which docs are already ingested
    new_files: list[Path] = []
    skipped = 0
    for file_path in files:
        doc_id = build_doc_id(file_path, strategy=doc_id_strategy)
        summary_exists = (summaries_dir / f"{doc_id}.json").exists()
        chunks_exist = store.has_document(doc_id)
        if summary_exists and chunks_exist:
            tracker.update(f"⏭ Skipping (already ingested): {file_path.name}")
            skipped += 1
        else:
            new_files.append(file_path)

    if skipped:
        tracker.update(f"Skipped {skipped} already-ingested documents")
    if not new_files:
        tracker.complete(
            "All documents already ingested — nothing to do",
            detail={"total_docs": len(files), "total_chunks": store.count()},
        )
        # Load existing summaries for return value
        existing_summaries = _load_existing_summaries(summaries_dir, files)
        return IngestionResult(
            total_documents=len(files),
            total_chunks=store.count(),
            summaries=existing_summaries,
            small_doc_detection={},  # No new documents processed
        )

    # 3. Convert new documents + extract chapter data
    all_chunks: list[DocumentChunk] = []
    # Track chunking strategy per document for metadata
    doc_chunking_strategies: dict[
        str, str
    ] = {}  # doc_id -> "standard" | "complete_preservation"
    doc_detection_results: dict[
        str, tuple[bool, str, dict]
    ] = {}  # doc_id -> (is_small, method, metadata)
    # doc_id -> (doc_name, toc_entries, chapters, per_doc_chunks, is_small, use_heading_filter)
    doc_extractions: dict[
        str, tuple[str, list[TocEntry], list[Chapter], list[DocumentChunk], bool, bool]
    ] = {}

    # Decide: remote (GPU) or local (CPU) conversion
    use_remote = False
    if settings.docling_serve_url:
        try:
            async with DoclingServeClient(
                settings.docling_serve_url,
                max_retries=settings.docling_max_retries,
                retry_delay=settings.docling_retry_delay,
            ) as client:
                healthy = await client.health_check()
            if healthy:
                use_remote = True
                tracker.update("🚀 Using GPU-accelerated Docling Serve")
                logger.info(
                    "Docling Serve healthy at %s — using remote conversion",
                    settings.docling_serve_url,
                )
            else:
                tracker.update("⚠️ Docling Serve unhealthy — falling back to local")
                logger.warning(
                    "Docling Serve at %s not healthy, falling back to local",
                    settings.docling_serve_url,
                )
        except Exception as exc:
            tracker.update("⚠️ Docling Serve unreachable — falling back to local")
            logger.warning(
                "Docling Serve check failed: %s — falling back to local", exc
            )

    if use_remote:
        # GPU-accelerated path (natively async, no to_thread needed)
        async with DoclingServeClient(
            settings.docling_serve_url,
            max_retries=settings.docling_max_retries,
            retry_delay=settings.docling_retry_delay,
        ) as client:
            for file_path in new_files:
                doc_name = file_path.name
                doc_id = build_doc_id(file_path, strategy=doc_id_strategy)
                tracker.update(
                    f"📄 Converting (GPU): {doc_name}", detail={"doc_name": doc_name}
                )
                result = await client.convert_and_chunk(
                    file_path,
                    max_tokens=settings.chunk_max_tokens,
                    merge_peers=settings.chunk_merge_peers,
                    doc_id=doc_id,  # Pass computed doc_id so chunks use path_hash, not stem
                )

                # Detection and potential re-chunking for small documents
                chunks_text = "\n\n".join(c.text for c in result.chunks)
                is_small, detection_method, detection_metadata = detect_document_size(
                    result, chunks_text, settings
                )
                max_tokens, merge_peers, use_heading_filter = select_chunking_strategy(
                    settings, is_small
                )

                # Re-chunk with preservation strategy if needed
                if is_small and (
                    max_tokens != settings.chunk_max_tokens
                    or merge_peers != settings.chunk_merge_peers
                ):
                    if result.docling_document:
                        result.chunks = chunk_document(
                            result.docling_document,
                            doc_id,
                            doc_name,
                            max_tokens=max_tokens,
                            merge_peers=merge_peers,
                        )

                # Log detection decision
                if is_small:
                    logger.info(
                        "Document %s: %s pages / %s words → detected as small, using complete preservation mode",
                        doc_name,
                        detection_metadata.get("pages", "N/A"),
                        detection_metadata["words"],
                    )

                # Store for metadata and filtering decisions
                doc_detection_results[doc_id] = (
                    is_small,
                    detection_method,
                    detection_metadata,
                )
                doc_chunking_strategies[doc_id] = (
                    "complete_preservation"
                    if (is_small or settings.complete_preservation_mode == "always")
                    else "standard"
                )

                all_chunks.extend(result.chunks)
                _save_chunks(
                    result.chunks,
                    doc_id,
                    Path(settings.output_dir).parent / "data" / "chunks",
                )
                tracker.update(
                    f"  → {len(result.chunks)} chunks",
                    detail={"doc_name": doc_name, "chunks": len(result.chunks)},
                )

                # Extract TOC and chapters from DoclingDocument (ADR-025, ADR-026)
                if result.docling_document:
                    markdown = export_markdown_from_docling_doc(result.docling_document)
                    toc_entries = extract_native_toc(
                        result.docling_document, chunks=result.chunks
                    )
                    chapters = _chapters_from_chunks(result.chunks)
                else:
                    # Fallback: no DoclingDocument, use chunk text
                    toc_entries = extract_native_toc(None, chunks=result.chunks)
                    full_text = "\n\n".join(c.text for c in result.chunks)
                    chapters = _chapters_from_chunks(result.chunks)

                doc_extractions[doc_id] = (
                    doc_name,
                    toc_entries,
                    chapters,
                    result.chunks,
                    is_small,
                    use_heading_filter,
                )

            # Clear GPU cache to prevent OOM (ADR-043)
            await client.clear_converters()
    else:
        # Local CPU path
        converter = create_converter()
        for file_path in new_files:
            doc_name = file_path.name
            doc_id = build_doc_id(file_path, strategy=doc_id_strategy)
            tracker.update(f"📄 Converting: {doc_name}", detail={"doc_name": doc_name})
            result, chunks = await asyncio.to_thread(
                _convert_and_chunk_sync,
                converter,
                file_path,
                settings.chunk_max_tokens,
                settings.chunk_merge_peers,
                doc_id_strategy,
            )

            # Detection and potential re-chunking for small documents
            chunks_text = "\n\n".join(c.text for c in chunks)
            is_small, detection_method, detection_metadata = detect_document_size(
                result, chunks_text, settings
            )
            max_tokens, merge_peers, use_heading_filter = select_chunking_strategy(
                settings, is_small
            )

            # Re-chunk with preservation strategy if needed
            if is_small and (
                max_tokens != settings.chunk_max_tokens
                or merge_peers != settings.chunk_merge_peers
            ):
                chunks = chunk_document(
                    result.document,
                    doc_id,
                    doc_name,
                    max_tokens=max_tokens,
                    merge_peers=merge_peers,
                )

            # Log detection decision
            if is_small:
                logger.info(
                    "Document %s: %s pages / %s words → detected as small, using complete preservation mode",
                    doc_name,
                    detection_metadata.get("pages", "N/A"),
                    detection_metadata["words"],
                )

            # Store for metadata and filtering decisions
            doc_detection_results[doc_id] = (
                is_small,
                detection_method,
                detection_metadata,
            )
            doc_chunking_strategies[doc_id] = (
                "complete_preservation"
                if (is_small or settings.complete_preservation_mode == "always")
                else "standard"
            )

            all_chunks.extend(chunks)
            _save_chunks(
                chunks,
                doc_id,
                Path(settings.output_dir).parent / "data" / "chunks",
            )
            tracker.update(
                f"  → {len(chunks)} chunks",
                detail={"doc_name": doc_name, "chunks": len(chunks)},
            )

            # Extract TOC and chapters from local DoclingDocument
            try:
                markdown = result.document.export_to_markdown()
            except Exception:
                markdown = "\n\n".join(c.text for c in chunks)

            # Extract TOC from local DoclingDocument object
            try:
                toc_entries = extract_native_toc(
                    result.document.model_dump(), chunks=chunks
                )
            except Exception as exc:
                logger.warning("Failed to extract TOC from local doc: %s", exc)
                toc_entries = extract_native_toc(None, chunks=chunks)
            chapters = _chapters_from_chunks(chunks)
            doc_extractions[doc_id] = (
                doc_name,
                toc_entries,
                chapters,
                chunks,
                is_small,
                use_heading_filter,
            )

    tracker.update(f"New: {len(all_chunks)} chunks from {len(new_files)} documents")

    # 4b. Filter non-educational chunks via LLM heading classifier
    llm = create_llm(settings, callbacks=callbacks)
    tracker.update("🔍 Classifying headings to filter non-educational chunks...")
    doc_skip_headings: dict[str, set[str]] = {}
    for doc_id, (
        doc_name,
        toc_entries,
        chapters,
        doc_chunks,
        is_small,
        use_heading_filter,
    ) in doc_extractions.items():
        if not use_heading_filter:
            # Skip classification for complete preservation mode
            logger.debug(
                "Skipping heading classification for %s (complete preservation mode)",
                doc_name,
            )
            continue

        skip = await _classify_headings(llm, doc_chunks, callbacks)
        doc_skip_headings[doc_id] = skip
        if skip:
            before = len(doc_chunks)
            doc_chunks = [
                c
                for c in doc_chunks
                if not (
                    c.headings
                    and (c.headings[0] in skip or c.headings[0].strip().lower() in skip)
                )
            ]
            doc_extractions[doc_id] = (
                doc_name,
                toc_entries,
                chapters,
                doc_chunks,
                is_small,
                use_heading_filter,
            )
            logger.info(
                "Filtered %d/%d chunks for %s (skip headings: %s)",
                before - len(doc_chunks),
                before,
                doc_name,
                skip,
            )
    # Rebuild all_chunks after filtering
    all_chunks = []
    for _, (_, _, _, dc, _, _) in doc_extractions.items():
        all_chunks.extend(dc)

    # 5. Embed
    tracker.update(f"🔢 Embedding {len(all_chunks)} chunks...")
    embeddings_client = create_embeddings(settings, callbacks=callbacks)
    embeddings = await embed_chunks(embeddings_client, all_chunks)

    # 6. Store in ChromaDB
    tracker.update("📊 Indexing in ChromaDB...")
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
                "chunking_strategy": doc_chunking_strategies.get(c.doc_id, "standard"),
                "detected_as_small": doc_detection_results.get(
                    c.doc_id, (False, "none", {})
                )[0],
            }
            for c in all_chunks
        ],
    )
    tracker.update(f"Indexed {store.count()} total chunks")

    # 7. Summarize new docs (educational profile — one LLM call each)
    tracker.update("📝 Generating educational profiles...")
    summary_tasks = [
        summarize_document(
            llm,
            doc_id,
            doc_name,
            toc_entries,
            chapters,
            doc_chunks,
            summaries_dir,
            concurrency=settings.summarize_concurrency,
            callbacks=callbacks,
            skip_headings=doc_skip_headings.get(doc_id),
        )
        for doc_id, (
            doc_name,
            toc_entries,
            chapters,
            doc_chunks,
            is_small,
            use_heading_filter,
        ) in doc_extractions.items()
    ]
    await asyncio.gather(*summary_tasks)

    tracker.complete(
        f"Ingestion complete — {len(files)} docs, {store.count()} chunks",
        detail={"total_docs": len(files), "total_chunks": store.count()},
    )

    # Return combined result (new + existing)
    all_summaries = _load_existing_summaries(
        summaries_dir, files, doc_id_strategy=doc_id_strategy
    )

    # Build small_doc_detection dict for result
    small_doc_detection = {}
    for doc_id, (is_small, method, metadata) in doc_detection_results.items():
        small_doc_detection[doc_id] = {
            "detected_as_small": is_small,
            "method": method,
            "pages": metadata.get("pages"),
            "words": metadata["words"],
            "strategy": doc_chunking_strategies.get(doc_id, "standard"),
        }

    return IngestionResult(
        total_documents=len(files),
        total_chunks=store.count(),
        summaries=all_summaries,
        small_doc_detection=small_doc_detection,
    )


def _load_existing_summaries(
    summaries_dir: Path,
    files: list[Path],
    doc_id_strategy: str = "stem",
) -> list[EducationalProfile]:
    """Load summaries from disk for the given document files."""
    summaries = []
    for file_path in files:
        doc_id = build_doc_id(file_path, strategy=doc_id_strategy)
        summary_path = summaries_dir / f"{doc_id}.json"
        if summary_path.exists():
            data = json.loads(summary_path.read_text(encoding="utf-8"))
            summaries.append(
                EducationalProfile(
                    doc_id=data["doc_id"],
                    doc_name=data["doc_name"],
                    native_toc=data.get("native_toc", []),
                    educational_summary=data.get("educational_summary", {}),
                    chapters=data.get("chapters", {}),
                    method=data.get("method", "loaded"),
                    heading_summaries=data.get("heading_summaries", []),
                )
            )
    return summaries
