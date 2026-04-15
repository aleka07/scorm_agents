"""Document conversion using Docling — PDF, DOCX, PPTX to structured documents."""

import hashlib
from pathlib import Path

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import (
    DocumentConverter,
    PdfFormatOption,
    PowerpointFormatOption,
    WordFormatOption,
)

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".pptx"}


def build_doc_id(file_path: Path, strategy: str = "stem") -> str:
    """Build a document ID for indexing and retrieval."""
    if strategy == "stem":
        return file_path.stem
    if strategy == "path_hash":
        digest = hashlib.sha1(str(file_path.resolve()).encode("utf-8")).hexdigest()[:12]
        return f"{file_path.stem}__{digest}"
    if strategy == "content_hash":
        digest = hashlib.sha256(file_path.read_bytes()).hexdigest()[:12]
        return f"{file_path.stem}__{digest}"
    raise ValueError(f"Unsupported doc_id strategy: {strategy}")


def create_converter() -> DocumentConverter:
    """Create a configured DocumentConverter for PDF/DOCX/PPTX.

    OCR is not enabled (out of scope per SPEC non-goals).
    """
    return DocumentConverter(
        allowed_formats=[InputFormat.PDF, InputFormat.DOCX, InputFormat.PPTX],
        format_options={
            InputFormat.PDF: PdfFormatOption(
                pipeline_options=PdfPipelineOptions(),
            ),
            InputFormat.DOCX: WordFormatOption(),
            InputFormat.PPTX: PowerpointFormatOption(),
        },
    )


def discover_documents(docs_dir: Path) -> list[Path]:
    """Find all supported document files in a directory (top-level only).

    Args:
        docs_dir: Root directory to search for documents.

    Returns:
        Sorted list of paths to supported files.
    """
    files = []
    for ext in SUPPORTED_EXTENSIONS:
        files.extend(docs_dir.glob(f"*{ext}"))
    return sorted(files)


def convert_document(converter: DocumentConverter, file_path: Path):
    """Convert a single document via Docling.

    Args:
        converter: A configured DocumentConverter instance.
        file_path: Path to the document file.

    Returns:
        ConversionResult with a `.document` attribute containing
        the parsed DoclingDocument.
    """
    return converter.convert(str(file_path))
