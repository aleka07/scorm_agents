"""Edge case and failure mode tests.

Tests boundary conditions that can crash the bot in production.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from aiogram.exceptions import TelegramBadRequest

from scorm_agents.bot.db import (
    create_course,
    create_job,
    get_job,
    get_or_create_user,
    update_course_status,
    update_job_status,
    update_user_phone,
)
from scorm_agents.bot.handlers.commands import cb_download_course, cb_my_courses
from scorm_agents.bot.handlers.upload import cb_upload_done, on_document
from scorm_agents.bot.states import UploadStates

from conftest import (
    create_registered_user,
    make_callback,
    make_message,
)


@pytest.mark.asyncio
async def test_large_file_rejection(db, fsm_state, mock_bot):
    """Document exceeding 20MB → error message, upload state preserved."""
    await create_registered_user(db, user_id=700)
    await fsm_state.set_state(UploadStates.collecting)
    await fsm_state.update_data(uploaded_files=[])

    msg = make_message(user_id=700, bot=mock_bot)
    msg.document = MagicMock()
    msg.document.file_name = "huge.pdf"
    msg.document.file_size = 25 * 1024 * 1024  # 25MB
    msg.document.file_id = "file_big"

    await on_document(msg, fsm_state, mock_bot)

    # Error message about file size
    msg.answer.assert_called()
    call_text = msg.answer.call_args.args[0]
    assert "слишком большой" in call_text or "МБ" in call_text

    # File NOT downloaded
    mock_bot.download.assert_not_called()

    # Upload state preserved (can still add other files)
    data = await fsm_state.get_data()
    assert data.get("__fsm_state__") == UploadStates.collecting


@pytest.mark.asyncio
async def test_pipeline_failure_handling(db):
    """Pipeline failure → job status 'failed' in DB, error message stored."""
    await create_registered_user(db, user_id=800)
    job = await create_job(db, 800, "/tmp/docs", "Failing Job")

    # Simulate pipeline failure by updating job status directly
    await update_job_status(
        db, job.id, "failed",
        error_message="Pipeline exploded: OOM",
    )

    # Verify DB state
    failed_job = await get_job(db, job.id)
    assert failed_job.status == "failed"
    assert "OOM" in failed_job.error_message


@pytest.mark.asyncio
async def test_empty_upload_no_files(db, fsm_state):
    """Press 'done' without uploading any files → error message."""
    await create_registered_user(db, user_id=900)
    await fsm_state.set_state(UploadStates.collecting)
    # No uploaded_files, no upload_dir
    await fsm_state.update_data(uploaded_files=[])

    from scorm_agents.bot.queue import JobQueue
    queue = JobQueue()

    cb = make_callback("upload_done", user_id=900)
    cb.bot.__dict__["_dp_db"] = db
    cb.bot.__dict__["_dp_queue"] = queue

    await cb_upload_done(cb, fsm_state)

    # Error message
    cb.message.edit_text.assert_called()
    call_text = cb.message.edit_text.call_args.args[0]
    assert "не загрузили" in call_text


@pytest.mark.asyncio
async def test_download_nonexistent_course(db):
    """Download course with invalid ID → error, no crash."""
    await create_registered_user(db, user_id=1000)

    cb = make_callback("download_99999", user_id=1000)
    cb.bot.__dict__["_dp_db"] = db

    await cb_download_course(cb)

    # Error message sent (safe_callback_answer uses kwargs)
    cb.answer.assert_called()
    call_text = cb.answer.call_args.kwargs.get("text", "")
    assert "не найден" in call_text


@pytest.mark.asyncio
async def test_download_missing_zip_file(db):
    """Course exists but ZIP file deleted → graceful error."""
    await create_registered_user(db, user_id=1100)
    job = await create_job(db, 1100, "/tmp/docs", "Course X")
    await update_job_status(
        db, job.id, "completed",
        zip_path="/tmp/nonexistent_file_that_does_not_exist.zip",
        started_at="2026-01-01T00:00:00",
        completed_at="2026-01-01T00:05:00",
    )

    cb = make_callback(f"download_{job.id}", user_id=1100)
    cb.bot.__dict__["_dp_db"] = db

    await cb_download_course(cb)

    # Graceful error about missing file
    cb.message.edit_text.assert_called()
    call_text = cb.message.edit_text.call_args.args[0]
    assert "не найден" in call_text or "удалён" in call_text


@pytest.mark.asyncio
async def test_telegram_large_zip_delivery(db):
    """ZIP >50MB → bot handles TelegramBadRequest gracefully."""
    await create_registered_user(db, user_id=1200)
    job = await create_job(db, 1200, "/tmp/docs", "Big Course")

    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as f:
        zip_path = f.name
        f.write(b"x")  # file exists but we mock the send

    try:
        await update_job_status(
            db, job.id, "completed",
            zip_path=zip_path,
            started_at="2026-01-01T00:00:00",
            completed_at="2026-01-01T00:05:00",
        )

        cb = make_callback(f"download_{job.id}", user_id=1200)
        cb.bot.__dict__["_dp_db"] = db

        # Mock send_document to raise TelegramBadRequest (file too large)
        cb.bot.send_document = AsyncMock(
            side_effect=TelegramBadRequest(
                method=MagicMock(),
                message="Request Entity Too Large",
            )
        )

        await cb_download_course(cb)

        # Error handled gracefully
        cb.message.edit_text.assert_called()
        call_text = cb.message.edit_text.call_args.args[0]
        assert "отправить" in call_text or "Попробуйте" in call_text
    finally:
        os.unlink(zip_path)


@pytest.mark.asyncio
async def test_message_not_modified_handling():
    """TelegramBadRequest 'message is not modified' → handled gracefully, no crash."""
    from scorm_agents.bot.handlers.commands import cb_back_menu

    cb = make_callback("back_menu", user_id=1300)
    cb.message.edit_text = AsyncMock(
        side_effect=TelegramBadRequest(
            method=MagicMock(),
            message="Bad Request: message is not modified",
        )
    )

    # Should not raise
    await cb_back_menu(cb)

    # The handler should have caught the error and NOT called message.answer
    # (because the error contains "message is not modified", it's intentionally swallowed)
    cb.answer.assert_called()
