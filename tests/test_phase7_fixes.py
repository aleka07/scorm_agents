"""Phase 7 tests — asyncio.to_thread, safe_callback_answer, log suppression."""

from __future__ import annotations

import asyncio
import inspect
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from aiogram.exceptions import TelegramBadRequest

from scorm_agents.bot.utils import safe_callback_answer


# ── safe_callback_answer tests ───────────────────────────────────────


@pytest.mark.asyncio
async def test_safe_callback_answer_normal():
    """Normal callback.answer() succeeds — no exception."""
    callback = MagicMock()
    callback.answer = AsyncMock()

    await safe_callback_answer(callback, "test text")

    callback.answer.assert_called_once_with(text="test text", show_alert=False)


@pytest.mark.asyncio
async def test_safe_callback_answer_stale_query():
    """Stale 'query is too old' error is silently suppressed."""
    callback = MagicMock()
    callback.answer = AsyncMock(
        side_effect=TelegramBadRequest(
            method="answerCallbackQuery",
            message="query is too old and response timeout expired",
        )
    )

    # Should NOT raise
    await safe_callback_answer(callback)


@pytest.mark.asyncio
async def test_safe_callback_answer_other_error():
    """Non-stale TelegramBadRequest is re-raised."""
    callback = MagicMock()
    callback.answer = AsyncMock(
        side_effect=TelegramBadRequest(
            method="answerCallbackQuery",
            message="some other telegram error",
        )
    )

    with pytest.raises(TelegramBadRequest):
        await safe_callback_answer(callback)


# ── _convert_and_chunk_sync tests ────────────────────────────────────


def test_convert_and_chunk_sync_exists():
    """_convert_and_chunk_sync is importable and callable."""
    from scorm_agents.ingestion.pipeline import _convert_and_chunk_sync

    assert callable(_convert_and_chunk_sync)


@pytest.mark.asyncio
async def test_ingest_documents_uses_to_thread():
    """ingest_documents calls asyncio.to_thread for each document."""
    from scorm_agents.ingestion.pipeline import _convert_and_chunk_sync

    # Verify that asyncio.to_thread is referenced in ingest_documents source
    from scorm_agents.ingestion.pipeline import ingest_documents

    source = inspect.getsource(ingest_documents)
    assert "asyncio.to_thread" in source, "ingest_documents must use asyncio.to_thread"
    assert "_convert_and_chunk_sync" in source, "ingest_documents must call _convert_and_chunk_sync"


# ── Log suppression test ────────────────────────────────────────────


def test_docling_log_suppression_in_main():
    """Bot main.py contains log suppression for noisy Docling loggers."""
    from scorm_agents.bot import main as main_module

    source = inspect.getsource(main_module.main)
    assert "docling.pipeline" in source, "main() must suppress docling.pipeline"
    assert "docling.document_converter" in source, "main() must suppress docling.document_converter"
    assert "logging.ERROR" in source or "setLevel" in source, "main() must set loggers to ERROR"
