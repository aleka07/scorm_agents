"""Shared fixtures for bot integration tests."""

from __future__ import annotations

import asyncio
import os
import tempfile
from pathlib import Path
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock, PropertyMock, patch

import pytest
import pytest_asyncio

from scorm_agents.bot.db import (
    get_or_create_user,
    init_db,
    update_user_phone,
)
from scorm_agents.bot.queue import JobQueue


@pytest_asyncio.fixture
async def db():
    """Provide a temporary database connection with schema initialized."""
    with tempfile.TemporaryDirectory() as d:
        conn = await init_db(os.path.join(d, "test.db"))
        yield conn
        await conn.close()


# ── Real document fixtures per TEST-01, D-18, D-19 ─────────────────────


@pytest.fixture(scope="session")
def fixtures_dir() -> Path:
    """Return the path to test fixtures directory."""
    return Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def ru_document(fixtures_dir: Path) -> Path:
    """Return path to Russian test document."""
    # Find first .docx or .pdf file in ru/
    ru_dir = fixtures_dir / "ru"
    for ext in [".docx", ".pdf", ".txt"]:
        files = list(ru_dir.glob(f"*{ext}"))
        if files:
            return files[0]
    raise FileNotFoundError(f"No test document found in {ru_dir}")


@pytest.fixture(scope="session")
def kk_document(fixtures_dir: Path) -> Path:
    """Return path to Kazakh test document."""
    # Find first .docx or .pdf file in kk/
    kk_dir = fixtures_dir / "kk"
    for ext in [".docx", ".pdf", ".txt"]:
        files = list(kk_dir.glob(f"*{ext}"))
        if files:
            return files[0]
    raise FileNotFoundError(f"No test document found in {kk_dir}")


# ── Small document fixtures for CONT-01 through CONT-06 ───────────────


@pytest.fixture(scope="session")
def small_pdf_document(fixtures_dir: Path) -> Path:
    """Return path to a small PDF document (<20 pages) for testing."""
    # Look for small PDFs in fixtures
    pdf_files = list(fixtures_dir.rglob("*.pdf"))
    for pdf_file in pdf_files:
        # Return the first PDF found (assumed to be small for testing)
        return pdf_file
    # If no small PDF, return Kazakh document as fallback
    return kk_document(fixtures_dir)


@pytest.fixture(scope="session")
def small_docx_document(fixtures_dir: Path) -> Path:
    """Return path to a small DOCX document (<10000 words) for testing."""
    # Look for small DOCX files in fixtures
    docx_files = list(fixtures_dir.rglob("*.docx"))
    for docx_file in docx_files:
        return docx_file
    # If no small DOCX, return Russian document as fallback
    return ru_document(fixtures_dir)


@pytest.fixture
def temp_chroma_dir():
    """Provide a temporary directory for ChromaDB."""
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)


@pytest.fixture
def temp_upload_dir():
    """Provide a temporary directory simulating user upload directory."""
    with tempfile.TemporaryDirectory() as d:
        user_dir = Path(d) / "12345"
        user_dir.mkdir(parents=True, exist_ok=True)
        yield str(user_dir)


@pytest.fixture
def small_doc_settings(temp_chroma_dir: Path):
    """Settings configured for small document testing with low thresholds."""
    from scorm_agents.config import Settings

    # Override settings for faster testing
    return Settings(
        chroma_persist_dir=str(temp_chroma_dir),
        small_doc_page_threshold=5,  # Lower threshold for testing
        small_doc_word_threshold=1000,  # Lower threshold for testing
        small_doc_chunk_tokens=500,  # Smaller chunks for testing
        complete_preservation_mode="auto",
    )


@pytest.fixture
def job_queue():
    """A fresh JobQueue instance (worker NOT started)."""
    return JobQueue()


@pytest.fixture
def mock_bot(db, job_queue):
    """AsyncMock of aiogram.Bot with _dp_db and _dp_queue attached."""
    bot = AsyncMock()
    bot.__dict__["_dp_db"] = db
    bot.__dict__["_dp_queue"] = job_queue
    # download() returns successfully by default
    bot.download = AsyncMock()
    return bot


@pytest.fixture
def fsm_state():
    """AsyncMock of aiogram FSMContext."""
    state = AsyncMock()
    _data: dict = {}

    async def _get_data():
        return dict(_data)

    async def _set_state(s):
        _data["__fsm_state__"] = s

    async def _get_state():
        return _data.get("__fsm_state__")

    async def _update_data(**kwargs):
        _data.update(kwargs)
        return dict(_data)

    async def _clear():
        _data.clear()

    state.get_data = _get_data
    state.set_state = _set_state
    state.get_state = _get_state
    state.update_data = _update_data
    state.clear = _clear
    return state


def make_message(
    text: str = "",
    user_id: int = 12345,
    full_name: str = "Test User",
    chat_id: int | None = None,
    bot: AsyncMock | None = None,
):
    """Factory to create a mock types.Message with proper from_user, chat, answer."""
    msg = AsyncMock()
    msg.text = text
    msg.message_id = 1

    # from_user
    msg.from_user = MagicMock()
    msg.from_user.id = user_id
    msg.from_user.full_name = full_name

    # chat
    msg.chat = MagicMock()
    msg.chat.id = chat_id or user_id

    # answer / reply
    msg.answer = AsyncMock()
    msg.reply = AsyncMock()

    if bot:
        msg.bot = bot

    return msg


def make_contact_message(
    user_id: int = 12345,
    contact_user_id: int | None = None,
    phone: str = "+77001112233",
    full_name: str = "Test User",
    bot: AsyncMock | None = None,
):
    """Factory for a message with .contact set (for registration)."""
    msg = make_message(user_id=user_id, full_name=full_name, bot=bot)

    msg.contact = MagicMock()
    msg.contact.user_id = contact_user_id or user_id
    msg.contact.phone_number = phone

    return msg


def make_callback(
    data: str,
    user_id: int = 12345,
    full_name: str = "Test User",
    bot: AsyncMock | None = None,
):
    """Factory for a mock types.CallbackQuery."""
    cb = AsyncMock()
    cb.data = data

    cb.from_user = MagicMock()
    cb.from_user.id = user_id
    cb.from_user.full_name = full_name

    cb.message = AsyncMock()
    cb.message.chat = MagicMock()
    cb.message.chat.id = user_id
    cb.message.message_id = 1
    cb.message.edit_text = AsyncMock()
    cb.message.answer = AsyncMock()

    cb.answer = AsyncMock()

    if bot:
        cb.bot = bot
    else:
        cb.bot = AsyncMock()

    return cb


async def create_registered_user(
    db, user_id: int = 12345, full_name: str = "Test User", phone: str = "+77001112233"
):
    """Helper: create a user with phone already set (bypasses registration)."""
    await get_or_create_user(db, user_id, full_name)
    await update_user_phone(db, user_id, phone)
