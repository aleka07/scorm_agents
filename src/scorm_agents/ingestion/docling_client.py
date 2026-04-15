"""Async HTTP client for Docling Serve GPU-accelerated document conversion (ADR-015).

Uses the async endpoint flow to bypass the 120s sync timeout:
  POST /v1/chunk/hybrid/file/async → task_id
  GET /v1/status/poll/{task_id}?wait=30 → poll until success
  GET /v1/result/{task_id} → full result JSON
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from pathlib import Path

import httpx

from scorm_agents.ingestion.chunker import DocumentChunk

logger = logging.getLogger(__name__)


@dataclass
class ConversionResult:
    """Result of a Docling Serve conversion: chunks + optional DoclingDocument."""

    chunks: list[DocumentChunk]
    docling_document: dict | None = field(default=None, repr=False)


class DoclingServeError(Exception):
    """Error from Docling Serve API."""


class DoclingServeTimeoutError(DoclingServeError):
    """Polling timeout waiting for Docling Serve task to complete."""


class DoclingServeClient:
    """Async HTTP client for the Docling Serve REST API.

    Usage::

        async with DoclingServeClient("http://192.168.0.196:5001") as client:
            if await client.health_check():
                result = await client.convert_and_chunk(file_path, max_tokens=2048)
                chunks = result.chunks
                doc_json = result.docling_document
    """

    def __init__(
        self,
        base_url: str,
        timeout: float = 600.0,
        max_retries: int = 3,
        retry_delay: float = 30.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self._max_retries = max_retries
        self._retry_delay = retry_delay
        self._client = httpx.AsyncClient(base_url=self.base_url, timeout=timeout)

    async def __aenter__(self) -> DoclingServeClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self._client.aclose()

    # ── Health ────────────────────────────────────────────────────────

    async def health_check(self) -> bool:
        """Return True if Docling Serve is healthy, False on any error.

        Retries up to 3 times with 10s delay between attempts.
        """
        for attempt in range(3):
            try:
                resp = await self._client.get("/health", timeout=10.0)
                data = resp.json()
                if data.get("status") == "ok":
                    return True
            except Exception:
                if attempt < 2:
                    await asyncio.sleep(10)
        return False

    # ── Convert + Chunk (async flow) ─────────────────────────────────

    async def convert_and_chunk(
        self,
        file_path: Path,
        max_tokens: int = 2048,
        merge_peers: bool = True,
        doc_id: str | None = None,
    ) -> ConversionResult:
        """Send a file to Docling Serve and return chunked results + DoclingDocument.

        Uses the async endpoint to avoid the 120s sync timeout limit.
        Returns a ConversionResult with both chunks and the full DoclingDocument JSON.

        Args:
            file_path: Path to the file to convert.
            max_tokens: Maximum tokens per chunk.
            merge_peers: Whether to merge peer chunks.
            doc_id: Explicit document ID to assign to chunks. If None, falls back
                to Path(filename).stem (stem-based). Pass the caller-computed
                path_hash ID here to ensure retrieval consistency.
        """
        last_error: Exception | None = None
        for attempt in range(1, self._max_retries + 1):
            try:
                task_id = await self._submit_task(file_path, max_tokens, merge_peers)
                logger.info(
                    "Docling Serve task submitted: %s for %s", task_id, file_path.name
                )
                await self._poll_until_done(task_id)
                return await self._fetch_result(task_id, file_path, doc_id=doc_id)
            except (httpx.ConnectError, httpx.ReadTimeout, DoclingServeError) as e:
                last_error = e
                if attempt < self._max_retries:
                    logger.warning(
                        "Docling attempt %d/%d failed (%s), retrying in %ds...",
                        attempt,
                        self._max_retries,
                        e,
                        self._retry_delay,
                    )
                    await asyncio.sleep(self._retry_delay)
        raise last_error  # type: ignore[misc]

    # ── Private helpers ──────────────────────────────────────────────

    async def _submit_task(
        self, file_path: Path, max_tokens: int, merge_peers: bool
    ) -> str:
        """POST the file to the async chunking endpoint, return task_id."""
        with open(file_path, "rb") as f:
            resp = await self._client.post(
                "/v1/chunk/hybrid/file/async",
                files={"files": (file_path.name, f, "application/octet-stream")},
                data={
                    "include_converted_doc": "true",
                    "convert_pipeline": "standard",
                    "convert_image_export_mode": "placeholder",
                    "convert_do_ocr": "true",
                    "convert_table_mode": "accurate",
                    "convert_do_picture_description": "false",
                    "convert_do_formula_enrichment": "true",
                    "chunking_tokenizer": "Qwen/Qwen3-Embedding-0.6B",
                    "chunking_max_tokens": str(max_tokens),
                    "chunking_merge_peers": str(merge_peers).lower(),
                },
            )
        resp.raise_for_status()
        data = resp.json()
        task_id = data.get("task_id") or data.get("id")
        if not task_id:
            raise DoclingServeError(f"No task_id in response: {data}")
        return task_id

    async def _poll_until_done(self, task_id: str) -> None:
        """Poll the status endpoint until the task completes or fails."""
        import asyncio

        poll_count = 0
        poll_interval = 5  # seconds between polls
        while True:
            poll_count += 1
            resp = await self._client.get(
                f"/v1/status/poll/{task_id}",
                params={"wait": 30},
            )
            resp.raise_for_status()
            data = resp.json()
            status = data.get("task_status", "")

            if status == "success":
                logger.info(
                    "Docling Serve task %s completed after %d polls (~%ds)",
                    task_id, poll_count, poll_count * poll_interval,
                )
                return

            if status == "failure":
                error_msg = data.get("error_message", "unknown error")
                raise DoclingServeError(
                    f"Docling Serve task {task_id} failed: {error_msg}"
                )

            # Still processing — log every 6th poll (~30s)
            if poll_count % 6 == 0:
                logger.info(
                    "Docling Serve task %s still processing (~%ds elapsed)...",
                    task_id,
                    poll_count * poll_interval,
                )

            await asyncio.sleep(poll_interval)

    async def _fetch_result(
        self, task_id: str, file_path: Path, doc_id: str | None = None
    ) -> ConversionResult:
        """Fetch the completed result and map to ConversionResult.

        Args:
            task_id: Docling Serve task ID.
            file_path: Original file path (used for fallback doc_id and logging).
            doc_id: Explicit document ID to use for all chunks. If None, falls
                back to Path(filename).stem which breaks path_hash retrieval.
        """
        resp = await self._client.get(f"/v1/result/{task_id}")
        resp.raise_for_status()
        data = resp.json()

        # Extract the full DoclingDocument JSON (ADR-025)
        docling_document = data.get("document") or data.get("converted_document")

        # The result contains a `chunks` array
        raw_chunks = data.get("chunks", [])
        if not raw_chunks:
            logger.warning("Docling Serve returned 0 chunks for %s", file_path.name)
            return ConversionResult(chunks=[], docling_document=docling_document)

        chunks: list[DocumentChunk] = []
        for item in raw_chunks:
            filename = item.get("filename", file_path.name)
            headings = item.get("headings") or []
            raw_text = item.get("text", "")
            # Prepend heading hierarchy to match local chunker's contextualize() output
            if headings:
                prefix = " > ".join(headings)
                text = f"{prefix}\n\n{raw_text}"
            else:
                text = raw_text
            # Use caller-provided doc_id (e.g. path_hash) to ensure retrieval
            # consistency. Fall back to stem only if no doc_id given.
            chunk_doc_id = doc_id if doc_id is not None else Path(filename).stem
            chunks.append(
                DocumentChunk(
                    text=text,
                    doc_id=chunk_doc_id,
                    doc_name=filename,
                    chunk_index=item.get("chunk_index", 0),
                    headings=headings,
                )
            )

        logger.info(
            "Docling Serve: %d chunks from %s (task %s, doc_id=%s)",
            len(chunks),
            file_path.name,
            task_id,
            doc_id or Path(file_path.name).stem,
        )
        return ConversionResult(chunks=chunks, docling_document=docling_document)

    # ── Cache management ─────────────────────────────────────────────

    async def clear_converters(self) -> None:
        """Clear Docling Serve converter cache to prevent OOM (ADR-043)."""
        try:
            resp = await self._client.get("/v1/clear/converters")
            resp.raise_for_status()
            logger.info("Docling Serve converter cache cleared")
        except Exception as exc:
            logger.warning("Failed to clear Docling Serve cache: %s", exc)
