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


def extract_native_toc(docling_doc: dict) -> list[TocEntry]:
    """Extract native TOC from DoclingDocument JSON heading nodes.

    Parses the DoclingDocument structure to find heading/section_header items
    and returns them as a flat list of TocEntry objects in document order.
    """
    entries: list[TocEntry] = []

    if not docling_doc:
        return entries

    # DoclingDocument stores content in "main_text" (older) or "body" (newer)
    # Try both structures
    body = docling_doc.get("body") or {}
    children = body.get("children", [])

    # Also check "main_text" for older DoclingDocument format
    main_text = docling_doc.get("main_text", [])

    if children:
        _extract_headings_from_children(children, entries, docling_doc)
    elif main_text:
        _extract_headings_from_main_text(main_text, entries)

    return entries


def _extract_headings_from_children(
    children: list[dict], entries: list[TocEntry], docling_doc: dict
) -> None:
    """Extract headings from the body.children structure."""
    # DoclingDocument body children are references like {"$ref": "#/texts/42"}
    texts = docling_doc.get("texts", [])
    # Build a lookup if texts is a list
    text_lookup: dict[str, dict] = {}
    if isinstance(texts, list):
        for i, t in enumerate(texts):
            text_lookup[f"#/texts/{i}"] = t
    elif isinstance(texts, dict):
        text_lookup = {f"#/texts/{k}": v for k, v in texts.items()}

    for child in children:
        ref = child.get("$ref", "")
        item = text_lookup.get(ref, child)

        obj_type = item.get("type", "") or item.get("obj_type", "")
        label = item.get("label", "")

        if obj_type in ("heading", "section_header") or label in (
            "section_header",
            "page_header",
            "title",
        ):
            text = item.get("text", "")
            if not text:
                # Try to get text from "orig" or "content"
                text = item.get("orig", "") or item.get("content", "")
            level = item.get("level", 1)
            if isinstance(level, str):
                try:
                    level = int(level)
                except ValueError:
                    level = 1
            page = item.get("page", None) or item.get("prov", [{}])[0].get("page", None) if item.get("prov") else None

            if text.strip():
                entries.append(TocEntry(level=level, title=text.strip(), page=page))


def _extract_headings_from_main_text(
    main_text: list[dict], entries: list[TocEntry]
) -> None:
    """Extract headings from the main_text list structure."""
    for item in main_text:
        obj_type = item.get("type", "") or item.get("obj_type", "")
        label = item.get("label", "")

        if obj_type in ("heading", "section_header") or label in (
            "section_header",
            "page_header",
            "title",
        ):
            text = item.get("text", "")
            level = item.get("level", 1)
            if isinstance(level, str):
                try:
                    level = int(level)
                except ValueError:
                    level = 1
            page = item.get("page", None)

            if text.strip():
                entries.append(TocEntry(level=level, title=text.strip(), page=page))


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

    if isinstance(text_items, list):
        for item in text_items:
            text = item.get("text", "")
            if text:
                texts.append(text)
    elif isinstance(text_items, dict):
        for item in text_items.values():
            text = item.get("text", "")
            if text:
                texts.append(text)

    return "\n\n".join(texts)
