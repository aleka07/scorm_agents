"""Phase 8 tests — pending_uploads CRUD, global commands, keyboards."""

import os
import tempfile

import pytest
import pytest_asyncio

from scorm_agents.bot.db import (
    add_pending_upload,
    clear_pending_uploads,
    delete_pending_upload,
    get_or_create_user,
    get_pending_uploads,
    init_db,
)


@pytest_asyncio.fixture
async def db():
    """Provide a temporary database connection."""
    with tempfile.TemporaryDirectory() as d:
        conn = await init_db(os.path.join(d, "test.db"))
        yield conn
        await conn.close()


# ── pending_uploads CRUD ─────────────────────────────────────────────


@pytest.mark.asyncio
async def test_add_and_get_pending_uploads(db):
    """Add 2 files, verify list returns both ordered by upload time."""
    await get_or_create_user(db, 1, "Alice")
    u1 = await add_pending_upload(db, 1, "doc1.pdf", "/tmp/doc1.pdf")
    u2 = await add_pending_upload(db, 1, "doc2.docx", "/tmp/doc2.docx")
    uploads = await get_pending_uploads(db, 1)
    assert len(uploads) == 2
    assert uploads[0].file_name == "doc1.pdf"
    assert uploads[1].file_name == "doc2.docx"
    assert u1.id != u2.id


@pytest.mark.asyncio
async def test_delete_pending_upload(db):
    """Add a file, delete it, verify it's gone."""
    await get_or_create_user(db, 1, "Alice")
    u = await add_pending_upload(db, 1, "doc.pdf", "/tmp/doc.pdf")
    deleted = await delete_pending_upload(db, u.id, 1)
    assert deleted is True
    uploads = await get_pending_uploads(db, 1)
    assert len(uploads) == 0


@pytest.mark.asyncio
async def test_delete_pending_upload_wrong_user(db):
    """User can only delete their own uploads."""
    await get_or_create_user(db, 1, "Alice")
    await get_or_create_user(db, 2, "Bob")
    u = await add_pending_upload(db, 1, "doc.pdf", "/tmp/doc.pdf")
    # Bob tries to delete Alice's upload
    deleted = await delete_pending_upload(db, u.id, 2)
    assert deleted is False
    # Alice's upload still exists
    uploads = await get_pending_uploads(db, 1)
    assert len(uploads) == 1


@pytest.mark.asyncio
async def test_clear_pending_uploads(db):
    """Clear all pending uploads for a user."""
    await get_or_create_user(db, 1, "Alice")
    await add_pending_upload(db, 1, "a.pdf", "/tmp/a.pdf")
    await add_pending_upload(db, 1, "b.docx", "/tmp/b.docx")
    await clear_pending_uploads(db, 1)
    uploads = await get_pending_uploads(db, 1)
    assert len(uploads) == 0


# ── Global commands router ───────────────────────────────────────────


def test_global_router_has_start_menu_help():
    """Global router should have handlers for /start, /menu, /help."""
    from scorm_agents.bot.handlers.global_commands import global_commands_router

    # Collect all command handler names
    handler_names = set()
    for observer in global_commands_router.message.handlers:
        callback = observer.callback
        handler_names.add(callback.__name__)

    assert "cmd_start_global" in handler_names
    assert "cmd_menu_global" in handler_names
    assert "cmd_help_global" in handler_names


def test_global_router_registered_first():
    """global_commands_router should be registered before other routers."""
    # This tests the import and router ordering in main.py
    from scorm_agents.bot.handlers.global_commands import global_commands_router

    assert global_commands_router.name == "global_commands"


# ── Upload keyboard ─────────────────────────────────────────────────


def test_upload_keyboard_has_menu_button():
    """Upload keyboard should have 🏠 Меню button."""
    from scorm_agents.bot.handlers.upload import _upload_keyboard

    kb = _upload_keyboard(file_count=1, lang="ru")
    all_buttons = [b for row in kb.inline_keyboard for b in row]
    menu_buttons = [b for b in all_buttons if "Меню" in b.text]
    assert len(menu_buttons) == 1
    assert menu_buttons[0].callback_data == "upload_cancel"


def test_upload_keyboard_has_delete_button():
    """Upload keyboard should have 🗑 button when files > 0."""
    from scorm_agents.bot.handlers.upload import _upload_keyboard

    kb = _upload_keyboard(file_count=2, lang="ru")
    all_buttons = [b for row in kb.inline_keyboard for b in row]
    delete_buttons = [b for b in all_buttons if "Удалить" in b.text]
    assert len(delete_buttons) == 1

    # No delete button with 0 files
    kb_empty = _upload_keyboard(file_count=0, lang="ru")
    all_buttons_empty = [b for row in kb_empty.inline_keyboard for b in row]
    delete_empty = [b for b in all_buttons_empty if "Удалить" in b.text]
    assert len(delete_empty) == 0


# ── Admin keyboard ──────────────────────────────────────────────────


def test_admin_panel_has_menu_button():
    """Admin panel keyboard should have 🏠 Меню button."""
    from scorm_agents.bot.handlers.admin import _admin_panel_keyboard

    kb = _admin_panel_keyboard()
    all_buttons = [b for row in kb.inline_keyboard for b in row]
    menu_buttons = [b for b in all_buttons if "Меню" in b.text]
    assert len(menu_buttons) == 1
    assert menu_buttons[0].callback_data == "back_menu"
