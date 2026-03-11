---
phase: 2
plan: 4
wave: 2
---

# Plan 2.4: Ingestion Orchestrator & CLI Integration

## Objective
Create the top-level ingestion pipeline that wires together document conversion, chunking, embedding, vector store insertion, and summarization. Wire it into the existing CLI `create` command so users can run the full ingestion from the command line.

## Context
- .gsd/SPEC.md — Pipeline: Documents → Ingestion → Architect Agent
- src/scorm_agents/cli.py — Existing `create` command (stub)
- src/scorm_agents/ingestion/converter.py — `discover_documents`, `convert_document`, `create_converter`
- src/scorm_agents/ingestion/chunker.py — `chunk_document`, `DocumentChunk`
- src/scorm_agents/ingestion/embedder.py — `embed_chunks`
- src/scorm_agents/ingestion/store.py — `VectorStore`
- src/scorm_agents/ingestion/summarizer.py — `summarize_document`, `DocumentSummary`
- src/scorm_agents/config.py — `get_settings()`
- src/scorm_agents/clients/ — LLM, embedding client factories

## Tasks

<task type="auto">
  <name>Implement ingestion pipeline orchestrator</name>
  <files>src/scorm_agents/ingestion/pipeline.py</files>
  <action>
    Create `pipeline.py` — the orchestrator:
    
    ```python
    import asyncio
    import json
    from dataclasses import asdict
    from pathlib import Path
    
    from scorm_agents.config import Settings
    from scorm_agents.clients import create_llm, create_embeddings
    from scorm_agents.ingestion.converter import create_converter, discover_documents, convert_document
    from scorm_agents.ingestion.chunker import chunk_document, DocumentChunk
    from scorm_agents.ingestion.embedder import embed_chunks
    from scorm_agents.ingestion.store import VectorStore
    from scorm_agents.ingestion.summarizer import summarize_document, DocumentSummary
    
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
        def log(msg: str):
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
        doc_texts: dict[str, tuple[str, str, str]] = {}  # doc_id -> (doc_name, full_text, sections)
        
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
    ```
    
    Key constraints:
    - Docling conversion is synchronous/CPU-bound — run sequentially
    - Embedding and summarization are async — leverage vLLM batching
    - Store summaries as JSON for Architect Agent tools to load
    - `on_progress` callback for CLI progress display
    - `IngestionResult` gives CLI something to report on
    - `headings` stored as JSON string in ChromaDB metadata (ChromaDB doesn't support list values natively as metadata)
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.pipeline import ingest_documents, IngestionResult; print('Pipeline OK')"</verify>
  <done>pipeline.py orchestrates the full ingestion flow: discover → convert → chunk → embed → store → summarize</done>
</task>

<task type="auto">
  <name>Wire ingestion into CLI and update package exports</name>
  <files>
    src/scorm_agents/cli.py
    src/scorm_agents/ingestion/__init__.py
  </files>
  <action>
    1. Update `ingestion/__init__.py` with public exports:
    ```python
    from scorm_agents.ingestion.pipeline import ingest_documents, IngestionResult
    from scorm_agents.ingestion.store import VectorStore
    from scorm_agents.ingestion.summarizer import DocumentSummary
    from scorm_agents.ingestion.chunker import DocumentChunk
    
    __all__ = ["ingest_documents", "IngestionResult", "VectorStore", "DocumentSummary", "DocumentChunk"]
    ```
    
    2. Update `cli.py` — replace the stub in `create` command with actual ingestion:
    ```python
    @app.command()
    def create(
        docs: Path = typer.Option(..., "--docs", help="Path to documents folder"),
        output: Path = typer.Option("./output", "--output", help="Output directory"),
        config: Path | None = typer.Option(None, "--config", help="Course config YAML"),
        mastery_score: int = typer.Option(70, "--mastery-score", help="Passing score (0-100)"),
    ) -> None:
        """Create a SCORM course from a folder of documents."""
        import asyncio
        from scorm_agents.config import get_settings
        from scorm_agents.ingestion import ingest_documents
        
        if not docs.exists():
            typer.echo(f"❌ Documents directory not found: {docs}")
            raise typer.Exit(code=1)
        
        settings = get_settings()
        
        typer.echo(f"📄 Documents: {docs}")
        typer.echo(f"📦 Output: {output}")
        typer.echo(f"🎯 Mastery: {mastery_score}%\n")
        
        def progress(msg: str):
            typer.echo(f"  {msg}")
        
        typer.echo("═══ Stage 1: Document Ingestion ═══")
        result = asyncio.run(ingest_documents(docs, settings, on_progress=progress))
        typer.echo(f"\n✅ Ingestion complete: {result.total_documents} docs, {result.total_chunks} chunks")
        
        for s in result.summaries:
            typer.echo(f"  📋 {s.doc_name} ({s.method})")
        
        typer.echo("\n🚧 Pipeline stages 2-4 not yet implemented (Phase 3+)")
    ```
    
    Key constraints:
    - Keep existing `health` command unchanged
    - `asyncio.run()` for top-level async call (same pattern as health check)
    - Progress callback prints with indentation for readability
    - Validate docs directory exists before proceeding
  </action>
  <verify>uv run scorm-agents create --help</verify>
  <done>CLI `create` command runs ingestion pipeline, ingestion package has clean public API</done>
</task>

## Success Criteria
- [ ] `ingest_documents()` orchestrates the full pipeline end-to-end
- [ ] CLI `create` command runs ingestion with progress output
- [ ] Summaries are saved as JSON files to `data/summaries/`
- [ ] ChromaDB is populated with embedded chunks and metadata
- [ ] `ingestion/__init__.py` exports clean public API
