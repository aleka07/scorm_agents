---
phase: 2
plan: 1
wave: 1
---

# Plan 2.1: Document Conversion & Chunking

## Objective
Build the Docling integration layer that converts PDF/DOCX/PPTX files into structured documents and chunks them using HierarchicalChunker. This is the entry point of the ingestion pipeline — raw files go in, structured chunks with metadata come out.

## Context
- .gsd/SPEC.md — Document processing requirements, supported formats
- .gsd/ROADMAP.md — Phase 2 deliverables
- .gsd/phases/2/RESEARCH.md — Docling API patterns
- src/scorm_agents/config.py — Existing settings (no new config needed for Docling)

## Tasks

<task type="auto">
  <name>Add Docling dependency and create ingestion package</name>
  <files>
    pyproject.toml
    src/scorm_agents/ingestion/__init__.py
  </files>
  <action>
    1. Add `docling` to dependencies in `pyproject.toml`
    2. Run `uv sync` to install
    3. Create `src/scorm_agents/ingestion/` package directory
    4. Create `__init__.py` with public exports (will be populated as modules are created)
    
    Do NOT add chromadb yet — that's Plan 2.2.
  </action>
  <verify>uv run python -c "import docling; from docling.document_converter import DocumentConverter; print('Docling OK')"</verify>
  <done>docling is importable, ingestion package exists</done>
</task>

<task type="auto">
  <name>Implement document converter wrapper</name>
  <files>src/scorm_agents/ingestion/converter.py</files>
  <action>
    Create `converter.py` with a `convert_documents()` function:
    
    ```python
    from pathlib import Path
    from docling.document_converter import DocumentConverter, PdfFormatOption, WordFormatOption, PowerpointFormatOption
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    
    SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".pptx"}
    
    def create_converter() -> DocumentConverter:
        """Create a configured DocumentConverter for PDF/DOCX/PPTX."""
        return DocumentConverter(
            allowed_formats=[InputFormat.PDF, InputFormat.DOCX, InputFormat.PPTX],
            format_options={
                InputFormat.PDF: PdfFormatOption(
                    pipeline_options=PdfPipelineOptions()
                ),
                InputFormat.DOCX: WordFormatOption(),
                InputFormat.PPTX: PowerpointFormatOption(),
            },
        )
    
    def discover_documents(docs_dir: Path) -> list[Path]:
        """Find all supported document files in a directory."""
        files = []
        for ext in SUPPORTED_EXTENSIONS:
            files.extend(docs_dir.glob(f"**/*{ext}"))
        return sorted(files)
    
    def convert_document(converter: DocumentConverter, file_path: Path) -> ConversionResult:
        """Convert a single document. Returns ConversionResult with .document attribute."""
        return converter.convert(str(file_path))
    ```
    
    Key constraints:
    - Do NOT enable OCR (out of scope per SPEC non-goals)
    - Keep it synchronous — Docling's converter is CPU-bound, not async
    - Return the raw ConversionResult so downstream can access .document
    - `discover_documents()` searches recursively with `**/*`
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.converter import create_converter, discover_documents, SUPPORTED_EXTENSIONS; print(f'Supported: {SUPPORTED_EXTENSIONS}'); c = create_converter(); print('Converter created OK')"</verify>
  <done>converter.py exists, creates DocumentConverter with PDF/DOCX/PPTX support, discover_documents finds files</done>
</task>

<task type="auto">
  <name>Implement hierarchical chunker wrapper</name>
  <files>src/scorm_agents/ingestion/chunker.py</files>
  <action>
    Create `chunker.py` with chunking logic:
    
    ```python
    from dataclasses import dataclass
    from docling.chunking import HierarchicalChunker
    
    @dataclass
    class DocumentChunk:
        """A chunk of text with metadata from a processed document."""
        text: str
        doc_id: str          # unique document identifier (filename stem)
        doc_name: str         # original filename
        chunk_index: int      # position in document
        headings: list[str]   # hierarchical headings from Docling metadata
    
    def chunk_document(docling_document, doc_id: str, doc_name: str) -> list[DocumentChunk]:
        """Chunk a DoclingDocument using HierarchicalChunker.
        
        Args:
            docling_document: A Docling Document object (result.document)
            doc_id: Unique identifier for this document
            doc_name: Original filename
            
        Returns:
            List of DocumentChunk with text and metadata
        """
        chunker = HierarchicalChunker()
        raw_chunks = list(chunker.chunk(docling_document))
        
        chunks = []
        for idx, chunk in enumerate(raw_chunks):
            # Extract heading hierarchy from chunk metadata
            headings = []
            if hasattr(chunk, 'meta') and hasattr(chunk.meta, 'headings'):
                headings = chunk.meta.headings or []
            
            chunks.append(DocumentChunk(
                text=chunk.text,
                doc_id=doc_id,
                doc_name=doc_name,
                chunk_index=idx,
                headings=headings,
            ))
        
        return chunks
    ```
    
    Key constraints:
    - Use `HierarchicalChunker` with defaults (merge_list_items=True)
    - Extract heading metadata from chunks for better retrieval context
    - `DocumentChunk` dataclass holds everything ChromaDB will need later
    - `doc_id` should be the filename stem (e.g., "safety_manual") for uniqueness
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.chunker import DocumentChunk, chunk_document; print(f'DocumentChunk fields: {DocumentChunk.__dataclass_fields__.keys()}'); print('Chunker OK')"</verify>
  <done>chunker.py exists, DocumentChunk dataclass has text/doc_id/doc_name/chunk_index/headings, chunk_document uses HierarchicalChunker</done>
</task>

## Success Criteria
- [ ] `docling` dependency installed and importable
- [ ] `ingestion/` package created with `converter.py` and `chunker.py`
- [ ] `discover_documents()` finds PDF/DOCX/PPTX files recursively
- [ ] `create_converter()` returns a configured DocumentConverter
- [ ] `chunk_document()` produces `DocumentChunk` list with metadata
