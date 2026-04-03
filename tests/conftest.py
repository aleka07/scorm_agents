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


# ── Question Bank fixtures for Phase 5 ─────────────────────────────────
# Created in Wave 0 (05-00), used in Waves 1-3


@pytest_asyncio.fixture
async def question_bank_db(tmp_path):
    """
    Provide temporary question bank database for tests.

    Creates isolated database in tmp_path with:
    - WAL mode enabled
    - Full schema initialized
    - Migrations applied

    Yields: aiosqlite.Connection
    Cleanup: Automatically closed after test

    Usage:
        async def test_something(question_bank_db):
            await save_question(question_bank_db, question)
    """
    from scorm_agents.question_bank.db import init_db

    db_path = tmp_path / "question_bank_test.db"
    db = await init_db(str(db_path))

    yield db

    # Cleanup
    await db.close()


@pytest.fixture
def sample_lesson_content():
    """
    Provide sample lesson content for generation tests.

    Returns: LessonContent dataclass with realistic content
    """
    from scorm_agents.writer.schema import LessonContent

    return LessonContent(
        title="Introduction to SCORM Standards",
        objectives=[
            "Understand the purpose of SCORM in e-learning",
            "Identify key SCORM 1.2 components",
            "Explain the role of the imsmanifest.xml file",
        ],
        content="""
# Introduction to SCORM Standards

SCORM (Sharable Content Object Reference Model) is a collection of standards
and specifications for web-based e-learning. It defines how online learning
content and Learning Management Systems (LMS) communicate with each other.

## Key Components

### The Manifest File
Every SCORM package contains an imsmanifest.xml file that describes:
- Course structure and organization
- Resource files and locations
- Metadata about the content

### Content Aggregation Model
The CAM defines how content is packaged and delivered:
- Organizations (course structure)
- Resources (learning materials)
- Sequencing and navigation rules

### Run-Time Environment
The RTE handles communication between content and LMS:
- Initialization and termination
- Data model elements (cmi.core.lesson_status, etc.)
- Commit and error handling

## SCORM Versions

**SCORM 1.2** (2001): The most widely adopted version, supported by most LMSs.
**SCORM 2004**: Added sequencing and navigation capabilities.

## Best Practices

1. Always include complete manifest metadata
2. Test packages in multiple LMS environments
3. Use relative paths for resource references
4. Implement proper error handling in JavaScript API calls

This content provides sufficient material for generating assessment questions
about SCORM fundamentals, components, versions, and implementation practices.
"""
        * 10,  # Repeat to ensure sufficient length
        source_chunks=[
            "SCORM stands for Sharable Content Object Reference Model",
            "The manifest file is imsmanifest.xml",
            "SCORM 1.2 is the most widely adopted version",
        ],
    )


@pytest.fixture
def simple_course_structure():
    """
    Provide simple course structure for pipeline tests (1 module, 2 lessons).

    Returns: CourseStructure with minimal test data
    """
    from scorm_agents.architect.schema import (
        CourseStructure,
        LearningObjective,
        Lesson,
        Module,
    )

    return CourseStructure(
        title="Simple Test Course",
        description="A simple course for testing pipeline",
        modules=[
            Module(
                title="Module 1: Basics",
                lessons=[
                    Lesson(
                        title="Lesson 1: Introduction",
                        objectives=[
                            LearningObjective(text="Understand basic concepts"),
                            LearningObjective(text="Identify key components"),
                        ],
                    ),
                    Lesson(
                        title="Lesson 2: Fundamentals",
                        objectives=[
                            LearningObjective(text="Apply fundamental principles"),
                            LearningObjective(text="Analyze simple scenarios"),
                        ],
                    ),
                ],
            )
        ],
    )


@pytest.fixture
def multi_module_course():
    """
    Provide multi-module course for pipeline tests (2 modules, 2 lessons each).

    Returns: CourseStructure with multiple modules
    """
    from scorm_agents.architect.schema import (
        CourseStructure,
        LearningObjective,
        Lesson,
        Module,
    )

    return CourseStructure(
        title="Multi-Module Test Course",
        description="A course with multiple modules for testing",
        modules=[
            Module(
                title="Module 1: Foundation",
                lessons=[
                    Lesson(
                        title="Lesson 1.1: Basic Concepts",
                        objectives=[
                            LearningObjective(text="Define key terms"),
                        ],
                    ),
                    Lesson(
                        title="Lesson 1.2: Core Principles",
                        objectives=[
                            LearningObjective(text="Explain core principles"),
                        ],
                    ),
                ],
            ),
            Module(
                title="Module 2: Advanced",
                lessons=[
                    Lesson(
                        title="Lesson 2.1: Advanced Techniques",
                        objectives=[
                            LearningObjective(text="Apply advanced methods"),
                        ],
                    ),
                    Lesson(
                        title="Lesson 2.2: Expert Topics",
                        objectives=[
                            LearningObjective(text="Evaluate complex scenarios"),
                        ],
                    ),
                ],
            ),
        ],
    )
