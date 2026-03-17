"""Retrieval tools for the Writer ReAct Agent — LangChain @tool functions (ADR-052)."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from langchain_core.tools import tool

from scorm_agents.clients.embeddings import create_embeddings
from scorm_agents.config import Settings
from scorm_agents.ingestion.store import VectorStore

# Max chars to return from get_chapter_text before truncation
CHAPTER_TEXT_MAX_CHARS = 8000


def create_writer_tools(
    settings: Settings,
    doc_ids: list[str] | None = None,
    summaries_dir: Path | str | None = None,
) -> list:
    """Create retrieval tools for the Writer ReAct agent.

    Tools capture state via closure so the agent never touches infrastructure.
    Intentionally duplicates chapter-read logic from architect/tools.py (ADR-052).

    Args:
        settings: Application settings.
        doc_ids: Optional list of doc_ids to scope searches to.
        summaries_dir: Path to document summaries. Defaults to
            ``<chroma_persist_dir>/../summaries``.

    Returns:
        List of 3 LangChain tool-decorated functions.
    """
    if summaries_dir is None:
        summaries_dir = Path(settings.chroma_persist_dir).parent / "summaries"
    else:
        summaries_dir = Path(summaries_dir)

    store = VectorStore(settings)
    embeddings_client = create_embeddings(settings)
    scope = set(doc_ids) if doc_ids else None

    # Closure-scoped state (ADR-050)
    chapter_read_counts: dict[str, int] = defaultdict(int)
    max_chapters = settings.writer_max_chapters_per_doc
    fetched_chapter_texts: list[str] = []

    @tool
    async def search_chunks(query: str, doc_id: str | None = None) -> str:
        """🔍 PRIMARY TOOL — semantic search for relevant content chunks.

        Fast, focused search across ingested documents. Returns the most
        relevant chunks with heading context. Always use this FIRST before
        resorting to get_chapter_text().

        Args:
            query: Natural language search query.
            doc_id: Optional — restrict search to a single document.

        Returns formatted text of matching chunks, or a message if none found.
        """
        query_embedding = await embeddings_client.aembed_query(query)

        # Build where clause
        where = None
        if doc_id:
            where = {"doc_id": doc_id}
        elif scope:
            where = {"doc_id": {"$in": list(scope)}}

        raw = store.query(
            query_embeddings=[query_embedding],
            n_results=settings.retrieval_n_results,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        docs = raw.get("documents", [[]])[0]
        metas = raw.get("metadatas", [[]])[0]
        distances = raw.get("distances", [[]])[0]

        if not docs:
            return "No relevant chunks found."

        # Format results, dedup against previously fetched chapter texts
        parts = []
        for text, meta, dist in zip(docs, metas, distances):
            if not text:
                continue
            # Quality gate: skip chunks above distance threshold
            if dist >= settings.retrieval_similarity_threshold:
                continue
            # Dedup: skip chunks whose text is a substring of a fetched chapter
            stripped = text.strip()
            if any(stripped in ch_text for ch_text in fetched_chapter_texts):
                continue
            # Format with heading context
            headings_raw = (meta or {}).get("headings", "[]")
            try:
                headings = json.loads(headings_raw)
            except (json.JSONDecodeError, TypeError):
                headings = []
            if headings:
                heading_ctx = " > ".join(headings)
                parts.append(f"[Контекст: {heading_ctx}]\n{text}")
            else:
                parts.append(text)

        if not parts:
            return "No relevant chunks found (all filtered by quality threshold or dedup)."

        return "\n\n---\n\n".join(parts)

    @tool
    def get_chapter_text(doc_id: str, chapter_title: str) -> str:
        """⚠️ HIGH TOKEN COST — read a full chapter. Use search_chunks() first.

        Returns the full markdown text of a specific chapter. You are limited
        to a few chapter reads per document.

        Args:
            doc_id: Document identifier.
            chapter_title: Chapter title as shown in list_available_chapters().

        Returns the chapter content (truncated to ~8000 chars if very long).
        """
        if scope and doc_id not in scope:
            return f"Document '{doc_id}' is not in the current document scope."

        # Per-document chapter-read guard (ADR-050)
        if chapter_read_counts[doc_id] >= max_chapters:
            return (
                f"⚠️ Limit reached: You have already read {max_chapters} chapters "
                f"from document '{doc_id}'. Use search_chunks(query, doc_id='{doc_id}') "
                f"to find specific information instead."
            )

        # Find the summary JSON for this doc
        for fp in summaries_dir.glob("*.json"):
            with open(fp) as f:
                data = json.load(f)
            if data["doc_id"] != doc_id:
                continue

            chapters = data.get("chapters", {})
            if not chapters:
                return f"No chapters available for document '{doc_id}'."

            # Look up chapter by title (case-insensitive, then substring match)
            rel_path = None
            for title, path in chapters.items():
                if title.lower() == chapter_title.lower():
                    rel_path = path
                    break

            # Fuzzy fallback: substring match
            if not rel_path:
                chapter_lower = chapter_title.lower()
                for title, path in chapters.items():
                    if chapter_lower in title.lower() or title.lower() in chapter_lower:
                        rel_path = path
                        break

            if not rel_path:
                available = ", ".join(f'"{t}"' for t in chapters.keys())
                return (
                    f"Chapter '{chapter_title}' not found in document '{doc_id}'. "
                    f"Available chapters: {available}"
                )

            # Read the chapter file
            chapter_path = summaries_dir / rel_path
            if not chapter_path.exists():
                return f"Chapter file not found at {rel_path}."

            content = chapter_path.read_text(encoding="utf-8")
            if len(content) > CHAPTER_TEXT_MAX_CHARS:
                content = content[:CHAPTER_TEXT_MAX_CHARS] + "\n\n... [truncated]"

            # Track: increment counter + store text for dedup
            chapter_read_counts[doc_id] += 1
            fetched_chapter_texts.append(content)
            return content

        return f"Document '{doc_id}' not found."

    @tool
    def list_available_chapters(doc_id: str) -> str:
        """List all chapters available for a document (lightweight TOC lookup).

        Use this to see what chapters exist before deciding whether to read one.

        Args:
            doc_id: Document identifier.

        Returns a formatted list of chapter titles.
        """
        if scope and doc_id not in scope:
            return f"Document '{doc_id}' is not in the current document scope."

        for fp in summaries_dir.glob("*.json"):
            with open(fp) as f:
                data = json.load(f)
            if data["doc_id"] != doc_id:
                continue

            chapters = data.get("chapters", {})
            if not chapters:
                return f"No chapters available for document '{doc_id}'."

            lines = [f"Chapters in '{doc_id}':"]
            for i, title in enumerate(chapters.keys(), 1):
                lines.append(f"  {i}. {title}")
            return "\n".join(lines)

        return f"Document '{doc_id}' not found."

    return [search_chunks, get_chapter_text, list_available_chapters]
