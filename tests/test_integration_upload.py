"""Integration tests for the upload → queue flow.

Tests call handler functions directly with mock messages, real DB + FSM.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from scorm_agents.bot.db import (
    add_pending_upload,
    create_job,
    get_free_runs_used,
    get_or_create_user,
    get_pending_uploads,
    get_queued_jobs_count,
    get_user,
    update_user_phone,
)
from scorm_agents.bot.handlers.upload import (
    cb_start_upload,
    cb_upload_done,
    on_document,
    on_non_document,
)
from scorm_agents.bot.states import UploadStates

from conftest import create_registered_user, make_callback, make_message


@pytest.mark.asyncio
async def test_free_tier_allowed(db, fsm_state):
    """User with 0 free_runs_used taps create_course → upload instructions shown."""
    await create_registered_user(db, user_id=100)

    cb = make_callback("create_course", user_id=100)
    cb.bot.__dict__["_dp_db"] = db

    with patch("scorm_agents.bot.handlers.upload.get_bot_settings") as mock_settings, \
         patch("scorm_agents.bot.handlers.admin._get_admin_ids", return_value=[]):
        mock_settings.return_value.max_free_runs = 1
        await cb_start_upload(cb, fsm_state)

    # Upload instructions shown
    cb.message.edit_text.assert_called()
    call_text = cb.message.edit_text.call_args.args[0]
    assert "Загрузите документы" in call_text

    # FSM state set
    data = await fsm_state.get_data()
    assert data.get("__fsm_state__") == UploadStates.collecting


@pytest.mark.asyncio
async def test_free_tier_blocked(db, fsm_state):
    """User with max free_runs_used (non-admin) → 'contact us' shown."""
    await create_registered_user(db, user_id=200)
    # Increment counter to simulate a used free run
    from scorm_agents.bot.db import increment_free_runs_used
    await increment_free_runs_used(db, 200)

    cb = make_callback("create_course", user_id=200)
    cb.bot.__dict__["_dp_db"] = db

    with patch("scorm_agents.bot.handlers.upload.get_bot_settings") as mock_settings, \
         patch("scorm_agents.bot.handlers.admin._get_admin_ids", return_value=[]):
        mock_settings.return_value.max_free_runs = 1
        await cb_start_upload(cb, fsm_state)

    # Limit message shown
    cb.message.edit_text.assert_called()
    call_text = cb.message.edit_text.call_args.args[0]
    assert "Лимит" in call_text or "исчерпан" in call_text

    # FSM NOT set to collecting
    data = await fsm_state.get_data()
    assert data.get("__fsm_state__") != UploadStates.collecting


@pytest.mark.asyncio
async def test_document_upload(db, fsm_state, mock_bot):
    """Document upload during collecting → file downloaded, persisted in DB."""
    await create_registered_user(db, user_id=300)
    await fsm_state.set_state(UploadStates.collecting)

    mock_bot.__dict__["_dp_db"] = db
    msg = make_message(user_id=300, bot=mock_bot)
    msg.document = MagicMock()
    msg.document.file_name = "test_doc.pdf"
    msg.document.file_size = 1024 * 1024  # 1MB
    msg.document.file_id = "file_123"

    with tempfile.TemporaryDirectory() as tmpdir, \
         patch("scorm_agents.bot.handlers.upload.get_bot_settings") as mock_settings:
        mock_settings.return_value.upload_dir = tmpdir
        await on_document(msg, fsm_state, mock_bot)

    # File downloaded
    mock_bot.download.assert_called_once()

    # File persisted in DB (not FSMContext)
    uploads = await get_pending_uploads(db, 300)
    assert len(uploads) == 1
    assert uploads[0].file_name == "test_doc.pdf"

    # Confirmation message
    msg.answer.assert_called()
    call_text = msg.answer.call_args.args[0]
    assert "test_doc.pdf" in call_text


@pytest.mark.asyncio
async def test_invalid_file_type(db, fsm_state, mock_bot):
    """Сend a .txt file during upload → rejection message."""
    await create_registered_user(db, user_id=400)
    await fsm_state.set_state(UploadStates.collecting)

    msg = make_message(user_id=400, bot=mock_bot)
    msg.document = MagicMock()
    msg.document.file_name = "notes.txt"
    msg.document.file_size = 1024
    msg.document.file_id = "file_txt"

    await on_document(msg, fsm_state, mock_bot)

    # Rejection message
    msg.answer.assert_called()
    call_text = msg.answer.call_args.args[0]
    assert ".txt" in call_text
    assert "не поддерживается" in call_text

    # File NOT downloaded
    mock_bot.download.assert_not_called()


@pytest.mark.asyncio
async def test_upload_done_enqueues_job(db, fsm_state):
    """Press done after uploading → syllabus config flow starts (Phase 11 change).

    cb_upload_done now transitions to SyllabusConfigStates.asking_hours
    instead of immediately creating a job. Job is created after config completes.
    """
    await create_registered_user(db, user_id=500)

    with tempfile.TemporaryDirectory() as tmpdir:
        fake_file = os.path.join(tmpdir, "lecture.pdf")
        Path(fake_file).touch()

        # Pre-populate pending_uploads via DB (the new way)
        await add_pending_upload(db, 500, "lecture.pdf", fake_file)

        await fsm_state.set_state(UploadStates.collecting)

        cb = make_callback("upload_done", user_id=500)
        cb.bot.__dict__["_dp_db"] = db

        with patch("scorm_agents.bot.handlers.upload.get_bot_settings") as mock_settings:
            mock_settings.return_value.upload_dir = tmpdir
            await cb_upload_done(cb, fsm_state)

    # Config prompt shown (not job creation)
    cb.message.edit_text.assert_called()
    call_text = cb.message.edit_text.call_args.args[0]
    assert "Настройка курса" in call_text

    # FSM transitions to asking_hours (not cleared)
    from scorm_agents.bot.states import SyllabusConfigStates
    data = await fsm_state.get_data()
    assert data.get("__fsm_state__") == SyllabusConfigStates.asking_hours

    # Syllabus config created in DB with defaults
    from scorm_agents.bot.db import get_syllabus_config
    config = await get_syllabus_config(db, 500)
    assert config is not None
    assert config.course_hours == 2.0
    assert config.num_sections == 3


@pytest.mark.asyncio
async def test_admin_bypasses_free_tier(db, fsm_state):
    """Admin user with 1+ free runs can still start upload."""
    await create_registered_user(db, user_id=600)
    # Increment counter so free-tier gate would block a non-admin
    from scorm_agents.bot.db import increment_free_runs_used
    await increment_free_runs_used(db, 600)

    cb = make_callback("create_course", user_id=600)
    cb.bot.__dict__["_dp_db"] = db

    with patch("scorm_agents.bot.handlers.upload.get_bot_settings") as mock_settings, \
         patch("scorm_agents.bot.handlers.admin._get_admin_ids", return_value=[600]):
        mock_settings.return_value.max_free_runs = 1
        await cb_start_upload(cb, fsm_state)

    # Upload instructions shown (not blocked)
    cb.message.edit_text.assert_called()
    call_text = cb.message.edit_text.call_args.args[0]
    assert "Загрузите документы" in call_text

    # FSM set to collecting
    data = await fsm_state.get_data()
    assert data.get("__fsm_state__") == UploadStates.collecting
