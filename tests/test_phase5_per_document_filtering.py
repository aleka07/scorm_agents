"""Phase 5 tests — Per-Document Filtering & Incremental Ingest.

Tests:
  - TestHasDocument: VectorStore.has_document() unit tests (2 tests)
  - TestIncrementalIngest: smart skip logic in ingest_documents (1 test)
  - TestMultiDocFilter: where clause construction in _retrieve_and_rerank (2 tests)
"""

import json
import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch, PropertyMock

from scorm_agents.config import Settings


# ────────────────────────────────────────────────────────────────────
# 1. TestHasDocument
# ────────────────────────────────────────────────────────────────────

class TestHasDocument:
    """VectorStore.has_document() returns correct bool based on ChromaDB results."""

    def test_has_document_returns_true_when_exists(self):
        """has_document('report') returns True when collection has chunks with that doc_id."""
        with patch("scorm_agents.ingestion.store.chromadb") as mock_chromadb:
            mock_collection = MagicMock()
            mock_collection.get.return_value = {"ids": ["report_0"]}
            mock_client = MagicMock()
            mock_client.get_or_create_collection.return_value = mock_collection
            mock_chromadb.PersistentClient.return_value = mock_client

            from scorm_agents.ingestion.store import VectorStore
            store = VectorStore(Settings())
            assert store.has_document("report") is True
            mock_collection.get.assert_called_once_with(
                where={"doc_id": "report"}, limit=1, include=[],
            )

    def test_has_document_returns_false_when_missing(self):
        """has_document('nonexistent') returns False when no chunks found."""
        with patch("scorm_agents.ingestion.store.chromadb") as mock_chromadb:
            mock_collection = MagicMock()
            mock_collection.get.return_value = {"ids": []}
            mock_client = MagicMock()
            mock_client.get_or_create_collection.return_value = mock_collection
            mock_chromadb.PersistentClient.return_value = mock_client

            from scorm_agents.ingestion.store import VectorStore
            store = VectorStore(Settings())
            assert store.has_document("nonexistent") is False


# ────────────────────────────────────────────────────────────────────
# 2. TestIncrementalIngest
# ────────────────────────────────────────────────────────────────────

class TestIncrementalIngest:
    """Smart skip logic in ingest_documents skips already-indexed docs."""

    @pytest.mark.asyncio
    async def test_ingest_skips_already_ingested_documents(self, tmp_path):
        """Documents with existing summary + chunks in store are skipped entirely."""
        # Set up docs directory with 2 files
        docs_dir = tmp_path / "docs"
        docs_dir.mkdir()
        (docs_dir / "existing_doc.pdf").write_bytes(b"%PDF-1.4 fake")
        (docs_dir / "new_doc.pdf").write_bytes(b"%PDF-1.4 fake2")

        # Set up summaries directory — only existing_doc has a summary
        chroma_dir = tmp_path / "chroma"
        chroma_dir.mkdir()
        summaries_dir = tmp_path / "summaries"
        summaries_dir.mkdir()
        (summaries_dir / "existing_doc.json").write_text(json.dumps({
            "doc_id": "existing_doc",
            "doc_name": "existing_doc.pdf",
            "native_toc": [],
            "educational_summary": {},
            "chapters": {},
            "method": "map_reduce",
            "heading_summaries": [],
        }))

        # Disable remote Docling to force local CPU path
        settings = Settings(
            chroma_persist_dir=str(chroma_dir),
            docling_serve_url="",
        )

        # Mock VectorStore — has_document True for existing_doc, False for new_doc
        mock_store = MagicMock()
        mock_store.has_document.side_effect = lambda doc_id: doc_id == "existing_doc"
        mock_store.count.return_value = 42

        # Mock converter result for new_doc
        mock_converter = MagicMock()
        mock_convert_result = MagicMock()
        mock_document = MagicMock()
        mock_document.export_to_markdown.return_value = "# New Doc\nContent"
        mock_document.model_dump.return_value = {}
        mock_convert_result.document = mock_document

        mock_chunks = [MagicMock(
            doc_id="new_doc", doc_name="new_doc.pdf", chunk_index=0,
            text="New content", headings=["H1"],
        )]

        # Mock embeddings
        mock_embed_client = AsyncMock()
        mock_embed_client.aembed_documents.return_value = [[0.1, 0.2]]

        # Mock LLM for summarization
        mock_llm = AsyncMock()

        with patch("scorm_agents.ingestion.pipeline.VectorStore", return_value=mock_store), \
             patch("scorm_agents.ingestion.pipeline.create_converter", return_value=mock_converter), \
             patch("scorm_agents.ingestion.pipeline.convert_document", return_value=mock_convert_result), \
             patch("scorm_agents.ingestion.pipeline.chunk_document", return_value=mock_chunks), \
             patch("scorm_agents.ingestion.pipeline.embed_chunks", return_value=[[0.1, 0.2]]), \
             patch("scorm_agents.ingestion.pipeline.create_embeddings", return_value=mock_embed_client), \
             patch("scorm_agents.ingestion.pipeline.create_llm", return_value=mock_llm), \
             patch("scorm_agents.ingestion.pipeline.summarize_document", new_callable=AsyncMock), \
             patch("scorm_agents.ingestion.pipeline.extract_native_toc", return_value=[]), \
             patch("scorm_agents.ingestion.pipeline.split_markdown_by_chapters", return_value=[]):

            from scorm_agents.ingestion.pipeline import ingest_documents
            result = await ingest_documents(docs_dir, settings)

        # Verify: has_document was called for both docs
        assert mock_store.has_document.call_count == 2

        # The store.add_chunks should have been called with new_doc chunks only
        mock_store.add_chunks.assert_called_once()
        call_kwargs = mock_store.add_chunks.call_args[1]
        assert all(m["doc_id"] == "new_doc" for m in call_kwargs["metadatas"])


# ────────────────────────────────────────────────────────────────────
# 3. TestMultiDocFilter
# ────────────────────────────────────────────────────────────────────

class TestMultiDocFilter:
    """_retrieve_and_rerank builds correct where clause for doc_id filtering."""

    @pytest.mark.asyncio
    async def test_single_doc_id_uses_equality_filter(self):
        """Single doc_id uses {'doc_id': 'x'} instead of $in."""
        settings = Settings(reranker_enabled=False, retrieval_top_n=5)

        mock_query_result = {
            "documents": [["chunk from doc-a"]],
            "distances": [[0.1]],
            "metadatas": [[{"headings": "[]"}]],
        }

        mock_store = MagicMock()
        mock_store.query.return_value = mock_query_result

        mock_embed = AsyncMock()
        mock_embed.aembed_documents.return_value = [[0.1, 0.2]]

        with patch("scorm_agents.writer.agent.VectorStore", return_value=mock_store), \
             patch("scorm_agents.writer.agent.create_embeddings", return_value=mock_embed):
            from scorm_agents.writer.agent import _retrieve_and_rerank
            await _retrieve_and_rerank(
                settings, queries=["q"], lesson_title="Test", doc_ids=["doc-a"],
            )

        # Verify the where clause used equality, not $in
        call_kwargs = mock_store.query.call_args[1]
        assert call_kwargs["where"] == {"doc_id": "doc-a"}

    @pytest.mark.asyncio
    async def test_multiple_doc_ids_uses_in_filter(self):
        """Multiple doc_ids use {'doc_id': {'$in': [...]}} filter."""
        settings = Settings(reranker_enabled=False, retrieval_top_n=5)

        mock_query_result = {
            "documents": [["chunk from somewhere"]],
            "distances": [[0.15]],
            "metadatas": [[{"headings": "[]"}]],
        }

        mock_store = MagicMock()
        mock_store.query.return_value = mock_query_result

        mock_embed = AsyncMock()
        mock_embed.aembed_documents.return_value = [[0.1, 0.2]]

        with patch("scorm_agents.writer.agent.VectorStore", return_value=mock_store), \
             patch("scorm_agents.writer.agent.create_embeddings", return_value=mock_embed):
            from scorm_agents.writer.agent import _retrieve_and_rerank
            await _retrieve_and_rerank(
                settings, queries=["q"], lesson_title="Test",
                doc_ids=["doc-a", "doc-b", "doc-c"],
            )

        # Verify the where clause used $in
        call_kwargs = mock_store.query.call_args[1]
        assert call_kwargs["where"] == {"doc_id": {"$in": ["doc-a", "doc-b", "doc-c"]}}
