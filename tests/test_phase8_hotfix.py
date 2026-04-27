"""Phase 8-hotfix tests — non-recursive glob, active jobs, close button."""

import os
import tempfile

import pytest
import pytest_asyncio

from scorm_agents.bot.db import (
    create_job,
    get_or_create_user,
    get_user_active_jobs,
    init_db,
    update_job_status,
)
from scorm_agents.ingestion.converter import discover_documents


@pytest_asyncio.fixture
async def db():
    """Provide a temporary database connection."""
    with tempfile.TemporaryDirectory() as d:
        conn = await init_db(os.path.join(d, "test.db"))
        yield conn
        await conn.close()


# ── discover_documents non-recursive ─────────────────────────────────


def test_discover_documents_non_recursive():
    """Top-level files found, subdirectory files ignored."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Top-level file
        top_pdf = os.path.join(tmpdir, "doc.pdf")
        open(top_pdf, "w").close()

        # Subdirectory file (should be ignored)
        sub_dir = os.path.join(tmpdir, "sub")
        os.makedirs(sub_dir)
        stale_pdf = os.path.join(sub_dir, "stale.pdf")
        open(stale_pdf, "w").close()

        from pathlib import Path

        found = discover_documents(Path(tmpdir))
        found_names = [f.name for f in found]
        assert "doc.pdf" in found_names
        assert "stale.pdf" not in found_names
        assert len(found) == 1


# ── get_user_active_jobs ─────────────────────────────────────────────


@pytest.mark.asyncio
async def test_get_user_active_jobs_returns_active(db):
    """Active (processing/queued) jobs are returned."""
    await get_or_create_user(db, 1, "Alice")
    job = await create_job(db, 1, "/tmp/docs", title="Test")
    await update_job_status(db, job.id, "processing")

    active = await get_user_active_jobs(db, 1)
    assert len(active) == 1
    assert active[0].id == job.id


@pytest.mark.asyncio
async def test_get_user_active_jobs_excludes_completed(db):
    """Completed and failed jobs are NOT returned."""
    await get_or_create_user(db, 1, "Alice")
    j1 = await create_job(db, 1, "/tmp/docs1", title="Done")
    await update_job_status(db, j1.id, "completed")
    j2 = await create_job(db, 1, "/tmp/docs2", title="Failed")
    await update_job_status(db, j2.id, "failed")

    active = await get_user_active_jobs(db, 1)
    assert len(active) == 0


# ── Main menu close button ──────────────────────────────────────────


def test_main_menu_has_close_button():
    """Main menu keyboard includes ❌ Закрыть with close_menu callback."""
    from scorm_agents.bot.keyboards import main_menu_keyboard

    kb = main_menu_keyboard("ru")
    all_buttons = [b for row in kb.inline_keyboard for b in row]
    close_buttons = [b for b in all_buttons if b.text == "❌ Закрыть"]
    assert len(close_buttons) == 1
    assert close_buttons[0].callback_data == "close_menu"


# ── close_menu handler registered ───────────────────────────────────


def test_close_menu_handler_registered():
    """cb_close_menu handler is registered on commands_router."""
    from scorm_agents.bot.handlers.commands import commands_router

    handler_names = set()
    for observer in commands_router.callback_query.handlers:
        handler_names.add(observer.callback.__name__)

    assert "cb_close_menu" in handler_names
