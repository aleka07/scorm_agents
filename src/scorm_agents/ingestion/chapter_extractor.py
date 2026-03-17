"""Chapter extraction from DoclingDocument — TOC parsing and markdown chapter splitting.

ADR-025: Extract native TOC from DoclingDocument heading nodes.
ADR-026: Split full markdown by H1 headings with fallback chain (H1→H2→sentence-split).
ADR-028: Export markdown from DoclingDocument for chapter-based summarization.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import logging

logger = logging.getLogger(__name__)


@dataclass
class TocEntry:
    """A single entry in the document's table of contents."""

    level: int  # 1 = H1, 2 = H2, etc.
    title: str
    page: int | None = None


@dataclass
class Chapter:
    """A chapter of the document with its title and full markdown content."""

    title: str
    content: str  # full markdown text of this chapter


def extract_native_toc(
    docling_doc: dict,
    chunks: list | None = None,
) -> list[TocEntry]:
    """Extract native TOC from DoclingDocument JSON heading nodes.

    Primary: reconstruct via docling_core typed API and iterate items.
    Fallback 1: manual JSON field matching.
    Fallback 2: build TOC from chunk headings metadata (HybridChunker).
    """
    if not docling_doc and not chunks:
        return []

    entries: list[TocEntry] = []

    if docling_doc:
        # Primary path: use docling_core typed API (reliable, schema-aware)
        try:
            from docling_core.types.doc.document import (
                DoclingDocument as DoclingDocumentModel,
                SectionHeaderItem,
                TitleItem,
            )

            doc = DoclingDocumentModel.model_validate(docling_doc)
            for item, _level in doc.iterate_items():
                if isinstance(item, SectionHeaderItem):
                    page = item.prov[0].page_no if item.prov else None
                    entries.append(TocEntry(
                        level=item.level,
                        title=item.text.strip(),
                        page=page,
                    ))
                elif isinstance(item, TitleItem):
                    page = item.prov[0].page_no if item.prov else None
                    entries.append(TocEntry(
                        level=1,
                        title=item.text.strip(),
                        page=page,
                    ))
            if entries:
                logger.info("Extracted %d TOC entries via DoclingDocument API", len(entries))
                return entries
        except Exception as exc:
            logger.debug("DoclingDocument.model_validate failed (%s), trying fallback", exc)

        # Fallback 1: manual JSON field matching
        entries = _extract_toc_from_raw_json(docling_doc)
        if entries:
            return entries

    # Fallback 2: build TOC from chunk headings
    if chunks:
        entries = _extract_toc_from_chunks(chunks)
        if entries:
            logger.info("Built %d TOC entries from chunk headings", len(entries))
    return entries


def _extract_toc_from_chunks(chunks: list) -> list[TocEntry]:
    """Build TOC from chunk headings metadata (HybridChunker output).

    Extracts unique top-level headings in document order from chunk metadata.
    Only uses the first (top-level) heading from each chunk's hierarchy
    to produce a concise TOC rather than listing every sub-heading.
    """
    seen: set[str] = set()
    entries: list[TocEntry] = []

    for chunk in chunks:
        # Support both DocumentChunk objects and dicts
        if hasattr(chunk, "headings"):
            headings = chunk.headings
        elif isinstance(chunk, dict):
            headings = chunk.get("headings", [])
        else:
            continue

        if not headings:
            continue

        # Take only the first (top-level) heading for TOC
        heading = headings[0].strip()
        if heading and heading not in seen:
            seen.add(heading)
            entries.append(TocEntry(level=1, title=heading))

    return entries


def _extract_toc_from_raw_json(docling_doc: dict) -> list[TocEntry]:
    """Fallback TOC extraction from raw JSON dicts."""
    entries: list[TocEntry] = []

    # Try texts list directly (items have label/type fields)
    texts = docling_doc.get("texts", [])
    if isinstance(texts, list):
        for item in texts:
            if not isinstance(item, dict):
                continue
            label = item.get("label", "")
            if isinstance(label, str):
                label_val = label
            else:
                label_val = getattr(label, "value", str(label))
            if label_val in ("section_header", "title"):
                text = item.get("text", "")
                level = item.get("level", 1)
                if isinstance(level, str):
                    try:
                        level = int(level)
                    except ValueError:
                        level = 1
                if text.strip():
                    entries.append(TocEntry(level=level, title=text.strip()))

    if entries:
        return entries

    # Legacy: main_text list
    main_text = docling_doc.get("main_text", [])
    for item in main_text:
        if not isinstance(item, dict):
            continue
        obj_type = item.get("type", "") or item.get("obj_type", "")
        label = item.get("label", "")
        if obj_type in ("heading", "section_header") or label in (
            "section_header", "title",
        ):
            text = item.get("text", "")
            level = item.get("level", 1)
            if isinstance(level, str):
                try:
                    level = int(level)
                except ValueError:
                    level = 1
            if text.strip():
                entries.append(TocEntry(level=level, title=text.strip()))

    return entries


def split_markdown_by_chapters(markdown: str) -> list[Chapter]:
    """Split full markdown text by chapter headings.

    Fallback chain (ADR-026):
    1. Split by H1 headings (# Heading)
    2. If no H1 found, split by H2 headings (## Heading)
    3. If no headings at all, sentence-boundary-aware splitting (~30k chars each)
    """
    # Try H1 first
    chapters = _split_by_heading(markdown, level=1)
    if chapters:
        return chapters

    # Fallback to H2
    chapters = _split_by_heading(markdown, level=2)
    if chapters:
        return chapters

    # Fallback to sentence-boundary-aware splitting
    return _split_by_sentences(markdown, target_size=30_000)


def _split_by_heading(markdown: str, level: int = 1) -> list[Chapter]:
    """Split markdown by headings of the given level."""
    prefix = "#" * level
    # Pattern: line starting with exactly N '#' followed by a space
    pattern = rf"^({re.escape(prefix)}\s+.+)$"

    parts = re.split(pattern, markdown, flags=re.MULTILINE)

    if len(parts) <= 1:
        return []  # No headings of this level found

    chapters: list[Chapter] = []

    # Handle content before the first heading (preamble)
    preamble = parts[0].strip()

    # Parts alternate: [preamble, heading1, content1, heading2, content2, ...]
    i = 1
    while i < len(parts):
        heading = parts[i].strip()
        # Remove the heading prefix to get the title
        title = re.sub(rf"^{re.escape(prefix)}\s+", "", heading).strip()
        content = parts[i + 1].strip() if i + 1 < len(parts) else ""
        # Include the heading in the content
        full_content = f"{heading}\n\n{content}" if content else heading
        chapters.append(Chapter(title=title, content=full_content))
        i += 2

    # If there's significant preamble content, prepend it to first chapter
    if preamble and chapters:
        chapters[0] = Chapter(
            title=chapters[0].title,
            content=f"{preamble}\n\n{chapters[0].content}",
        )

    return chapters


def _split_by_sentences(markdown: str, target_size: int = 30_000) -> list[Chapter]:
    """Split text at sentence boundaries into chunks of ~target_size chars."""
    if len(markdown) <= target_size:
        return [Chapter(title="Full Document", content=markdown)]

    chapters: list[Chapter] = []
    # Split on sentence boundaries: ". " or ".\n"
    sentences = re.split(r"(?<=\.)\s+", markdown)

    current_chunk: list[str] = []
    current_size = 0
    part_num = 0

    for sentence in sentences:
        if current_size + len(sentence) > target_size and current_chunk:
            part_num += 1
            chapters.append(
                Chapter(
                    title=f"Part {part_num}",
                    content=" ".join(current_chunk),
                )
            )
            current_chunk = []
            current_size = 0

        current_chunk.append(sentence)
        current_size += len(sentence)

    # Don't forget the last chunk
    if current_chunk:
        part_num += 1
        chapters.append(
            Chapter(
                title=f"Part {part_num}",
                content=" ".join(current_chunk),
            )
        )

    return chapters


def export_markdown_from_docling_doc(docling_doc: dict) -> str:
    """Export full-text markdown from a DoclingDocument JSON dict.

    Prefers reconstructing the DoclingDocument object and calling
    export_to_markdown(). Falls back to joining text items if that fails.
    """
    if not docling_doc:
        return ""

    # Option A: Reconstruct via docling_core (preferred)
    try:
        from docling_core.types import DoclingDocument as DoclingDocumentModel

        doc = DoclingDocumentModel.model_validate(docling_doc)
        return doc.export_to_markdown()
    except Exception as exc:
        logger.debug("DoclingDocument reconstruction failed (%s), using fallback", exc)

    # Option B: Join text content from main_text or body items
    return _join_text_items(docling_doc)


def _join_text_items(docling_doc: dict) -> str:
    """Fallback: join all text items from the DoclingDocument JSON."""
    texts: list[str] = []

    # Try main_text first (older format)
    main_text = docling_doc.get("main_text", [])
    if main_text:
        for item in main_text:
            text = item.get("text", "")
            if text:
                obj_type = item.get("type", "") or item.get("obj_type", "")
                label = item.get("label", "")
                if obj_type in ("heading", "section_header") or label in (
                    "section_header",
                    "title",
                ):
                    level = item.get("level", 1)
                    if isinstance(level, str):
                        try:
                            level = int(level)
                        except ValueError:
                            level = 1
                    texts.append(f"{'#' * level} {text}")
                else:
                    texts.append(text)
        return "\n\n".join(texts)

    # Try body.children with texts lookup (newer format)
    body = docling_doc.get("body", {})
    children = body.get("children", [])
    text_items = docling_doc.get("texts", [])

    def _format_text_item(item: dict) -> str:
        """Format a text item, adding heading markers for section headers."""
        text = item.get("text", "")
        if not text:
            return ""
        label = item.get("label", "")
        if isinstance(label, str):
            label_val = label
        else:
            label_val = getattr(label, "value", str(label))
        if label_val in ("section_header", "title"):
            level = item.get("level", 1)
            if isinstance(level, str):
                try:
                    level = int(level)
                except ValueError:
                    level = 1
            return f"{'#' * level} {text}"
        return text

    if isinstance(text_items, list):
        for item in text_items:
            formatted = _format_text_item(item)
            if formatted:
                texts.append(formatted)
    elif isinstance(text_items, dict):
        for item in text_items.values():
            formatted = _format_text_item(item)
            if formatted:
                texts.append(formatted)

    return "\n\n".join(texts)
