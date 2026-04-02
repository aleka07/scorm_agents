"""Retrieval tools for the Architect Agent — LangChain @tool functions."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from langchain_core.tools import tool

from scorm_agents.config import Settings
from scorm_agents.clients.embeddings import create_embeddings, embed_queries
from scorm_agents.ingestion.store import VectorStore

# Max chars to return from get_chapter_text before truncation
CHAPTER_TEXT_MAX_CHARS = 8000


def create_architect_tools(
    settings: Settings,
    doc_ids: list[str] | None = None,
) -> list:
    """Create the retrieval tools the Architect Agent uses to explore documents.

    Tools capture ``settings``, ``VectorStore``, and ``embeddings_client``
    via closure so the agent never needs to know about infrastructure.

    Args:
        settings: Application settings.
        doc_ids: Optional list of doc_ids to scope tools to. When provided,
            tools will only see/search documents in this list.

    Returns:
        List of 5 LangChain tool-decorated functions.
    """
    summaries_dir = Path(settings.chroma_persist_dir).parent / "summaries"
    store = VectorStore(settings)
    embeddings_client = create_embeddings(settings)
    scope = set(doc_ids) if doc_ids else None

    # Per-document chapter-read counter (ADR-050)
    chapter_read_counts: dict[str, int] = defaultdict(int)
    max_chapters = settings.architect_max_chapters_per_doc

    @tool
    def list_documents() -> str:
        """List all ingested documents with their IDs and names.

        Call this FIRST to see what documents are available for course design.
        Returns a JSON list of {doc_id, doc_name} objects.
        """
        results = []
        for fp in sorted(summaries_dir.glob("*.json")):
            with open(fp) as f:
                data = json.load(f)
            if scope and data["doc_id"] not in scope:
                continue
            results.append({
                "doc_id": data["doc_id"],
                "doc_name": data["doc_name"],
            })
        return json.dumps(results, ensure_ascii=False, indent=2)

    @tool
    def get_document_summary(doc_id: str) -> str:
        """Get the educational profile summary of a specific document.

        Args:
            doc_id: Document identifier from list_documents().

        Returns formatted educational profile with target audience,
        description, core topics, and extractable skills.
        """
        if scope and doc_id not in scope:
            return f"Document '{doc_id}' is not in the current document scope."
        for fp in summaries_dir.glob("*.json"):
            with open(fp) as f:
                data = json.load(f)
            if data["doc_id"] == doc_id:
                # New format: educational_summary dict
                edu = data.get("educational_summary", {})
                if edu:
                    parts = []
                    if edu.get("target_audience"):
                        parts.append(f"Target Audience: {edu['target_audience']}")
                    if edu.get("global_description"):
                        parts.append(f"Description: {edu['global_description']}")
                    if edu.get("core_topics"):
                        parts.append(f"Core Topics: {', '.join(edu['core_topics'])}")
                    if edu.get("extractable_skills"):
                        parts.append(f"Extractable Skills: {', '.join(edu['extractable_skills'])}")
                    return "\n".join(parts) if parts else "No educational profile available."
                # Fallback: old format
                return data.get("summary", "No summary available.")
        return f"Document '{doc_id}' not found."

    @tool
    def get_document_toc(doc_id: str) -> str:
        """Get the table of contents of a specific document.

        Args:
            doc_id: Document identifier from list_documents().

        Returns the hierarchical TOC extracted from document headings.
        """
        if scope and doc_id not in scope:
            return f"Document '{doc_id}' is not in the current document scope."
        for fp in summaries_dir.glob("*.json"):
            with open(fp) as f:
                data = json.load(f)
            if data["doc_id"] == doc_id:
                # New format: native_toc list of dicts
                native_toc = data.get("native_toc", [])
                if native_toc:
                    lines = []
                    for entry in native_toc:
                        level = entry.get("level", 1)
                        title = entry.get("title", "")
                        indent = "  " * (level - 1)
                        lines.append(f"{indent}- {title}")
                    return "\n".join(lines)
                # Fallback: old format toc string
                if data.get("toc"):
                    return data["toc"]
                # Last resort: list chapter titles from chapters map
                chapters = data.get("chapters", {})
                if chapters:
                    lines = [f"- {title}" for title in chapters.keys()]
                    return "\n".join(lines)
                return "No TOC available."
        return f"Document '{doc_id}' not found."

    @tool
    def get_chapter_text(doc_id: str, chapter_title: str) -> str:
        """Read the full text of a specific chapter from a document.

        Use this to read chapter content for course design. Especially useful
        for documents with few chapters or to understand the full scope of a topic.

        Args:
            doc_id: Document identifier from list_documents().
            chapter_title: Chapter title as shown in the TOC.

        Returns the chapter markdown content (truncated to ~8000 chars if very long).
        """
        if scope and doc_id not in scope:
            return f"Document '{doc_id}' is not in the current document scope."

        # Per-document chapter-read guard (ADR-050)
        if chapter_read_counts[doc_id] >= max_chapters:
            return (
                f"⚠️ Limit reached: You have already read {max_chapters} chapters "
                f"from document '{doc_id}'. Use search_documents(query, doc_id='{doc_id}') "
                f"to find specific information instead."
            )
        chapter_read_counts[doc_id] += 1

        # Find the summary JSON for this doc
        for fp in summaries_dir.glob("*.json"):
            with open(fp) as f:
                data = json.load(f)
            if data["doc_id"] != doc_id:
                continue

            chapters = data.get("chapters", {})
            if not chapters:
                return f"No chapters available for document '{doc_id}'."

            # Look up the chapter by title (case-insensitive, then substring match)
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
            return content

        return f"Document '{doc_id}' not found."

    @tool
    async def search_documents(query: str, doc_id: str | None = None) -> str:
        """Semantic search across ingested documents.

        Returns the most relevant content chunks for a given query.
        Useful for finding specific topics or comparing coverage across documents.

        Args:
            query: Natural language search query.
            doc_id: Restrict search to a single document.

        Returns JSON list of matching chunks with text, doc_name, and headings.
        """
        query_embeddings = await embed_queries(embeddings_client, [query])
        query_embedding = query_embeddings[0]

        # Build where clause: single doc_id filter, scope filter, or none
        where = None
        if doc_id:
            where = {"doc_id": doc_id}
        elif scope:
            where = {"doc_id": {"$in": list(scope)}}

        raw = store.query(
            query_embeddings=[query_embedding],
            n_results=10,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        results = []
        all_results = []  # pre-filter for fallback
        docs = raw.get("documents", [[]])[0]
        metas = raw.get("metadatas", [[]])[0]
        distances = raw.get("distances", [[]])[0]
        threshold = settings.retrieval_similarity_threshold
        for text, meta, dist in zip(docs, metas, distances):
            entry = {
                "text": text,
                "doc_name": meta.get("doc_name", ""),
                "headings": meta.get("headings", ""),
            }
            all_results.append(entry)
            if dist < threshold:
                results.append(entry)

        # Fallback: if threshold filtered everything, return top-5 without filter
        if not results and all_results:
            results = all_results[:5]

        return json.dumps(results, ensure_ascii=False, indent=2)

    return [list_documents, get_document_summary, get_document_toc, get_chapter_text, search_documents]
