"""Phase 16 tests — Docling Serve GPU-accelerated conversion integration.

Tests:
  - Config: docling_serve_url field
  - DoclingServeClient: health check, async flow, error handling (mocked)
  - Pipeline integration: remote vs local routing (mocked)
  - Deploy config: env example has the variable
  - Live integration: real API call against Docling Serve (skipped if unreachable)
"""

from __future__ import annotations

import os

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from scorm_agents.config import Settings
from scorm_agents.ingestion.chunker import DocumentChunk
from scorm_agents.ingestion.docling_client import (
    ConversionResult,
    DoclingServeClient,
    DoclingServeError,
)


# ────────────────────────────────────────────────────────────────────
# Config tests
# ────────────────────────────────────────────────────────────────────


class TestDoclingServeConfig:
    """Settings class has docling_serve_url field."""

    def test_settings_has_docling_serve_url(self):
        s = Settings()
        assert hasattr(s, "docling_serve_url")

    def test_settings_docling_serve_url_from_env(self, monkeypatch):
        monkeypatch.setenv("SCORM_DOCLING_SERVE_URL", "http://gpu-host:5001")
        s = Settings()
        assert s.docling_serve_url == "http://gpu-host:5001"


# ────────────────────────────────────────────────────────────────────
# DoclingServeClient unit tests (mocked httpx)
# ────────────────────────────────────────────────────────────────────

# Sample chunk JSON matching the Docling Serve API response format
SAMPLE_CHUNKS_JSON = {
    "chunks": [
        {
            "filename": "test-doc.pdf",
            "chunk_index": 0,
            "text": "Introduction\nThis is the first chunk of the document.",
            "num_tokens": 50,
            "headings": ["Introduction"],
            "page_numbers": [1],
        },
        {
            "filename": "test-doc.pdf",
            "chunk_index": 1,
            "text": "Chapter 1\nThis is the second chunk.",
            "num_tokens": 30,
            "headings": ["Chapter 1"],
            "page_numbers": [2, 3],
        },
    ]
}


class TestDoclingServeClientHealth:
    """Health check tests."""

    @pytest.mark.asyncio
    async def test_health_check_ok(self):
        mock_response = MagicMock()
        mock_response.json.return_value = {"status": "ok"}

        with patch.object(
            httpx.AsyncClient, "get", new_callable=AsyncMock, return_value=mock_response
        ):
            async with DoclingServeClient("http://test:5001") as client:
                result = await client.health_check()
            assert result is True

    @pytest.mark.asyncio
    async def test_health_check_down(self):
        with patch.object(
            httpx.AsyncClient,
            "get",
            new_callable=AsyncMock,
            side_effect=httpx.ConnectError("Connection refused"),
        ):
            async with DoclingServeClient("http://test:5001") as client:
                result = await client.health_check()
            assert result is False


class TestDoclingServeClientConvert:
    """Async convert and chunk flow tests."""

    @pytest.mark.asyncio
    async def test_convert_and_chunk_async_flow(self, tmp_path):
        # Create a dummy file
        test_file = tmp_path / "test-doc.pdf"
        test_file.write_bytes(b"%PDF-fake-content")

        # Mock responses for the 3-step async flow
        submit_response = MagicMock()
        submit_response.json.return_value = {"task_id": "task-abc-123"}
        submit_response.raise_for_status = MagicMock()

        poll_response = MagicMock()
        poll_response.json.return_value = {"task_status": "success"}
        poll_response.raise_for_status = MagicMock()

        result_response = MagicMock()
        result_response.json.return_value = SAMPLE_CHUNKS_JSON
        result_response.raise_for_status = MagicMock()

        async def mock_post(*args, **kwargs):
            return submit_response

        async def mock_get(url, **kwargs):
            if "/v1/status/poll/" in str(url):
                return poll_response
            if "/v1/result/" in str(url):
                return result_response
            return MagicMock()

        with patch.object(httpx.AsyncClient, "post", side_effect=mock_post):
            with patch.object(httpx.AsyncClient, "get", side_effect=mock_get):
                async with DoclingServeClient("http://test:5001") as client:
                    result = await client.convert_and_chunk(
                        test_file, max_tokens=2048, merge_peers=True
                    )

        # Verify correct ConversionResult mapping
        chunks = result.chunks
        assert len(chunks) == 2
        assert all(isinstance(c, DocumentChunk) for c in chunks)

        assert chunks[0].doc_id == "test-doc"
        assert chunks[0].doc_name == "test-doc.pdf"
        assert chunks[0].chunk_index == 0
        assert chunks[0].headings == ["Introduction"]
        assert "first chunk" in chunks[0].text

        assert chunks[1].chunk_index == 1
        assert chunks[1].headings == ["Chapter 1"]

    @pytest.mark.asyncio
    async def test_convert_and_chunk_failure(self, tmp_path):
        test_file = tmp_path / "test-doc.pdf"
        test_file.write_bytes(b"%PDF-fake-content")

        submit_response = MagicMock()
        submit_response.json.return_value = {"task_id": "task-fail-456"}
        submit_response.raise_for_status = MagicMock()

        poll_response = MagicMock()
        poll_response.json.return_value = {
            "task_status": "failure",
            "error_message": "Unsupported format",
        }
        poll_response.raise_for_status = MagicMock()

        async def mock_post(*args, **kwargs):
            return submit_response

        async def mock_get(url, **kwargs):
            return poll_response

        with patch.object(httpx.AsyncClient, "post", side_effect=mock_post):
            with patch.object(httpx.AsyncClient, "get", side_effect=mock_get):
                async with DoclingServeClient("http://test:5001") as client:
                    with pytest.raises(DoclingServeError, match="Unsupported format"):
                        await client.convert_and_chunk(test_file)


# ────────────────────────────────────────────────────────────────────
# Pipeline integration tests (mock client)
# ────────────────────────────────────────────────────────────────────


class TestPipelineDoclingServeIntegration:
    """Pipeline routes to remote or local based on settings."""

    @pytest.mark.asyncio
    async def test_pipeline_uses_remote_when_url_set(self, tmp_path, monkeypatch):
        """When docling_serve_url is set and healthy, pipeline uses DoclingServeClient."""
        # Create a test document
        doc_file = tmp_path / "test.pdf"
        doc_file.write_bytes(b"%PDF-fake")

        monkeypatch.setenv("SCORM_DOCLING_SERVE_URL", "http://gpu:5001")
        settings = Settings(chroma_persist_dir=str(tmp_path / "chroma"))

        mock_chunks = [
            DocumentChunk(text="chunk1", doc_id="test", doc_name="test.pdf", chunk_index=0),
        ]

        mock_client = AsyncMock(spec=DoclingServeClient)
        mock_client.health_check.return_value = True
        mock_client.convert_and_chunk.return_value = ConversionResult(
            chunks=mock_chunks, docling_document={"main_text": []},
        )
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        with patch(
            "scorm_agents.ingestion.pipeline.DoclingServeClient",
            return_value=mock_client,
        ):
            with patch("scorm_agents.ingestion.pipeline.discover_documents", return_value=[doc_file]):
                with patch("scorm_agents.ingestion.pipeline.VectorStore") as mock_store_cls:
                    mock_store = MagicMock()
                    mock_store.has_document.return_value = False
                    mock_store.count.return_value = 1
                    mock_store_cls.return_value = mock_store

                    with patch("scorm_agents.ingestion.pipeline.embed_chunks", new_callable=AsyncMock) as mock_embed:
                        mock_embed.return_value = [[0.1] * 768]

                        with patch("scorm_agents.ingestion.pipeline.summarize_document", new_callable=AsyncMock) as mock_summ:
                            from scorm_agents.ingestion.summarizer import EducationalProfile
                            mock_summ.return_value = EducationalProfile(
                                doc_id="test", doc_name="test.pdf",
                            )

                            with patch("scorm_agents.ingestion.pipeline.create_embeddings"):
                                with patch("scorm_agents.ingestion.pipeline.create_llm"):
                                    from scorm_agents.ingestion.pipeline import ingest_documents
                                    result = await ingest_documents(tmp_path, settings)

        # DoclingServeClient was used (health_check + convert_and_chunk called)
        assert mock_client.health_check.called
        assert mock_client.convert_and_chunk.called

    @pytest.mark.asyncio
    async def test_pipeline_falls_back_on_health_failure(self, tmp_path, monkeypatch):
        """When health check fails, pipeline falls back to local converter."""
        doc_file = tmp_path / "test.pdf"
        doc_file.write_bytes(b"%PDF-fake")

        monkeypatch.setenv("SCORM_DOCLING_SERVE_URL", "http://gpu:5001")
        settings = Settings(chroma_persist_dir=str(tmp_path / "chroma"))

        mock_client = AsyncMock(spec=DoclingServeClient)
        mock_client.health_check.return_value = False
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)

        mock_result = MagicMock()
        mock_result.document = MagicMock()
        mock_result.document.export_to_markdown.return_value = "# Chapter\n\nLocal content."
        local_chunks = [
            DocumentChunk(text="local chunk", doc_id="test", doc_name="test.pdf", chunk_index=0),
        ]

        with patch(
            "scorm_agents.ingestion.pipeline.DoclingServeClient",
            return_value=mock_client,
        ):
            with patch("scorm_agents.ingestion.pipeline.discover_documents", return_value=[doc_file]):
                with patch("scorm_agents.ingestion.pipeline.VectorStore") as mock_store_cls:
                    mock_store = MagicMock()
                    mock_store.has_document.return_value = False
                    mock_store.count.return_value = 1
                    mock_store_cls.return_value = mock_store

                    with patch("scorm_agents.ingestion.pipeline.create_converter") as mock_conv:
                        with patch(
                            "scorm_agents.ingestion.pipeline._convert_and_chunk_sync",
                            return_value=(mock_result, local_chunks),
                        ):
                            with patch("scorm_agents.ingestion.pipeline.embed_chunks", new_callable=AsyncMock) as mock_embed:
                                mock_embed.return_value = [[0.1] * 768]

                                with patch("scorm_agents.ingestion.pipeline.summarize_document", new_callable=AsyncMock) as mock_summ:
                                    from scorm_agents.ingestion.summarizer import EducationalProfile
                                    mock_summ.return_value = EducationalProfile(
                                        doc_id="test", doc_name="test.pdf",
                                    )

                                    with patch("scorm_agents.ingestion.pipeline.create_embeddings"):
                                        with patch("scorm_agents.ingestion.pipeline.create_llm"):
                                            from scorm_agents.ingestion.pipeline import ingest_documents
                                            result = await ingest_documents(tmp_path, settings)

        # Health check called but failed, so local converter was used
        assert mock_client.health_check.called
        assert not mock_client.convert_and_chunk.called
        assert mock_conv.called  # local converter was created

    @pytest.mark.asyncio
    async def test_pipeline_uses_local_when_url_empty(self, tmp_path):
        """When docling_serve_url is empty, pipeline uses local converter directly."""
        doc_file = tmp_path / "test.pdf"
        doc_file.write_bytes(b"%PDF-fake")

        settings = Settings(docling_serve_url="", chroma_persist_dir=str(tmp_path / "chroma"))

        mock_result = MagicMock()
        mock_result.document = MagicMock()
        mock_result.document.export_to_markdown.return_value = "# Chapter\n\nLocal content."
        local_chunks = [
            DocumentChunk(text="local chunk", doc_id="test", doc_name="test.pdf", chunk_index=0),
        ]

        with patch("scorm_agents.ingestion.pipeline.discover_documents", return_value=[doc_file]):
            with patch("scorm_agents.ingestion.pipeline.VectorStore") as mock_store_cls:
                mock_store = MagicMock()
                mock_store.has_document.return_value = False
                mock_store.count.return_value = 1
                mock_store_cls.return_value = mock_store

                with patch("scorm_agents.ingestion.pipeline.create_converter") as mock_conv:
                    with patch(
                        "scorm_agents.ingestion.pipeline._convert_and_chunk_sync",
                        return_value=(mock_result, local_chunks),
                    ):
                        with patch("scorm_agents.ingestion.pipeline.embed_chunks", new_callable=AsyncMock) as mock_embed:
                            mock_embed.return_value = [[0.1] * 768]

                            with patch("scorm_agents.ingestion.pipeline.summarize_document", new_callable=AsyncMock) as mock_summ:
                                from scorm_agents.ingestion.summarizer import EducationalProfile
                                mock_summ.return_value = EducationalProfile(
                                    doc_id="test", doc_name="test.pdf",
                                )

                                with patch("scorm_agents.ingestion.pipeline.create_embeddings"):
                                    with patch("scorm_agents.ingestion.pipeline.create_llm"):
                                        from scorm_agents.ingestion.pipeline import ingest_documents
                                        result = await ingest_documents(tmp_path, settings)

        # Local converter was used, no DoclingServeClient created
        assert mock_conv.called


# ────────────────────────────────────────────────────────────────────
# Deploy config test
# ────────────────────────────────────────────────────────────────────


class TestDeployConfig:
    """Deploy env template includes Docling Serve URL."""

    def test_env_example_has_docling_serve_url(self):
        env_path = Path("deploy/scorm-agents.env.example")
        assert env_path.exists(), "deploy/scorm-agents.env.example not found"
        content = env_path.read_text()
        assert "SCORM_DOCLING_SERVE_URL" in content


# ────────────────────────────────────────────────────────────────────
# Live integration tests (skip if server unreachable)
# ────────────────────────────────────────────────────────────────────

DOCLING_SERVE_URL = os.environ.get("SCORM_DOCLING_SERVE_URL", "http://localhost:5001")


def _docling_serve_reachable() -> bool:
    try:
        r = httpx.get(f"{DOCLING_SERVE_URL}/health", timeout=5)
        return r.status_code == 200
    except Exception:
        return False


skip_no_server = pytest.mark.skipif(
    not _docling_serve_reachable(),
    reason=f"Docling Serve not reachable at {DOCLING_SERVE_URL}",
)


class TestLiveDoclingServe:
    """Live integration tests against real Docling Serve (skipped if unreachable)."""

    @skip_no_server
    @pytest.mark.asyncio
    async def test_live_health_check(self):
        async with DoclingServeClient(DOCLING_SERVE_URL) as client:
            assert await client.health_check() is True

    @skip_no_server
    @pytest.mark.asyncio
    @pytest.mark.timeout(300)
    async def test_live_convert_and_chunk(self):
        test_pdf = Path("input/lets-go.pdf")
        if not test_pdf.exists():
            pytest.skip("input/lets-go.pdf not found")

        async with DoclingServeClient(DOCLING_SERVE_URL) as client:
            result = await client.convert_and_chunk(
                test_pdf, max_tokens=2048, merge_peers=True
            )

        chunks = result.chunks
        # Research showed 306 chunks — allow some flexibility
        assert len(chunks) >= 280, f"Expected 280+ chunks, got {len(chunks)}"

        # All chunks should have correct doc_id and doc_name
        for c in chunks:
            assert c.doc_id == "lets-go", f"Expected doc_id 'lets-go', got '{c.doc_id}'"
            assert c.doc_name == "lets-go.pdf", f"Expected doc_name 'lets-go.pdf', got '{c.doc_name}'"

        # High heading coverage (research showed 305/306 = 100%)
        with_headings = sum(1 for c in chunks if c.headings)
        coverage = with_headings / len(chunks)
        assert coverage > 0.95, f"Heading coverage {coverage:.1%} below 95%"

        # No chunk exceeds max_tokens (rough approximation: 1 token ≈ 4 chars)
        # The server uses the actual tokenizer, so this is a loose check
        for c in chunks:
            assert len(c.text) < 2048 * 6, f"Chunk {c.chunk_index} text suspiciously long ({len(c.text)} chars)"
