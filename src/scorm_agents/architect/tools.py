"""Retrieval tools for the Architect Agent — LangChain @tool functions."""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.tools import tool

from scorm_agents.config import Settings
from scorm_agents.clients.embeddings import create_embeddings
from scorm_agents.ingestion.store import VectorStore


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
        List of 4 LangChain tool-decorated functions.
    """
    summaries_dir = Path(settings.chroma_persist_dir).parent / "summaries"
    store = VectorStore(settings)
    embeddings_client = create_embeddings(settings)
    scope = set(doc_ids) if doc_ids else None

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
        """Get the full summary of a specific document.

        Args:
            doc_id: Document identifier from list_documents().

        Returns the summary text generated during ingestion.
        """
        if scope and doc_id not in scope:
            return f"Document '{doc_id}' is not in the current document scope."
        for fp in summaries_dir.glob("*.json"):
            with open(fp) as f:
                data = json.load(f)
            if data["doc_id"] == doc_id:
                return data["summary"]
        return f"Document '{doc_id}' not found."

    @tool
    def get_document_toc(doc_id: str) -> str:
        """Get the table of contents of a specific document.

        Args:
            doc_id: Document identifier from list_documents().

        Returns the hierarchical TOC extracted during ingestion.
        """
        if scope and doc_id not in scope:
            return f"Document '{doc_id}' is not in the current document scope."
        for fp in summaries_dir.glob("*.json"):
            with open(fp) as f:
                data = json.load(f)
            if data["doc_id"] == doc_id:
                return data.get("toc", "No TOC available.")
        return f"Document '{doc_id}' not found."

    @tool
    async def search_documents(query: str, doc_id: str | None = None) -> str:
        """Semantic search across ingested documents.

        Use this to find specific information, verify facts, or explore
        topics that the summaries don't cover in detail.

        Args:
            query: Natural language search query.
            doc_id: Optional — restrict search to a single document.

        Returns JSON list of matching chunks with text, doc_name, and headings.
        """
        query_embedding = await embeddings_client.aembed_query(query)

        # Build where clause: single doc_id filter, scope filter, or none
        where = None
        if doc_id:
            where = {"doc_id": doc_id}
        elif scope:
            where = {"doc_id": {"$in": list(scope)}}

        raw = store.query(
            query_embeddings=[query_embedding],
            n_results=20,
            where=where,
        )

        results = []
        docs = raw.get("documents", [[]])[0]
        metas = raw.get("metadatas", [[]])[0]
        for text, meta in zip(docs, metas):
            results.append({
                "text": text[:1000],  # truncate for LLM context
                "doc_name": meta.get("doc_name", ""),
                "headings": meta.get("headings", ""),
            })

        return json.dumps(results, ensure_ascii=False, indent=2)

    return [list_documents, get_document_summary, get_document_toc, search_documents]
