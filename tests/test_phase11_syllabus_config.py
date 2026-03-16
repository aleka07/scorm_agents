"""Tests for Phase 11 — Interactive Syllabus Configuration & Editing.

Covers: SyllabusConfig model + DB functions, SyllabusConfigStates FSM,
architect prompt constraints, syllabus display helpers.
"""

from __future__ import annotations

import os
import tempfile

import pytest
import pytest_asyncio

from scorm_agents.bot.db import (
    delete_syllabus_config,
    get_or_create_user,
    get_syllabus_config,
    init_db,
    upsert_syllabus_config,
)
from scorm_agents.bot.models import SyllabusConfig


# ── Fixtures ──────────────────────────────────────────────────────────


@pytest_asyncio.fixture
async def db():
    """Provide an in-memory-on-disk temp database connection."""
    with tempfile.TemporaryDirectory() as d:
        conn = await init_db(os.path.join(d, "test.db"))
        yield conn
        await conn.close()


# ── Model tests ──────────────────────────────────────────────────────


def test_syllabus_config_model():
    """SyllabusConfig model instantiation and defaults."""
    from datetime import datetime, timezone

    config = SyllabusConfig(
        id=1,
        user_id=100,
        created_at=datetime.now(timezone.utc),
    )
    assert config.course_hours == 2.0  # default
    assert config.num_sections == 3  # default
    assert config.user_id == 100


def test_syllabus_config_model_custom_values():
    """SyllabusConfig model with custom values."""
    from datetime import datetime, timezone

    config = SyllabusConfig(
        id=1,
        user_id=100,
        course_hours=8.0,
        num_sections=7,
        created_at=datetime.now(timezone.utc),
    )
    assert config.course_hours == 8.0
    assert config.num_sections == 7


# ── DB tests ──────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_upsert_syllabus_config_creates(db):
    """upsert creates a new config."""
    await get_or_create_user(db, 1, "Alice")
    config = await upsert_syllabus_config(db, 1, 4.0, 5)

    assert config.user_id == 1
    assert config.course_hours == 4.0
    assert config.num_sections == 5
    assert config.id is not None


@pytest.mark.asyncio
async def test_upsert_syllabus_config_updates(db):
    """upsert on same user_id updates values."""
    await get_or_create_user(db, 1, "Alice")
    config1 = await upsert_syllabus_config(db, 1, 2.0, 3)
    config2 = await upsert_syllabus_config(db, 1, 8.0, 7)

    assert config2.course_hours == 8.0
    assert config2.num_sections == 7
    # Same row (UNIQUE constraint)
    assert config2.user_id == config1.user_id


@pytest.mark.asyncio
async def test_get_syllabus_config(db):
    """Retrieves stored values correctly."""
    await get_or_create_user(db, 1, "Alice")
    await upsert_syllabus_config(db, 1, 4.0, 5)

    config = await get_syllabus_config(db, 1)
    assert config is not None
    assert config.course_hours == 4.0
    assert config.num_sections == 5


@pytest.mark.asyncio
async def test_get_syllabus_config_not_found(db):
    """Returns None for unknown user."""
    config = await get_syllabus_config(db, 99999)
    assert config is None


@pytest.mark.asyncio
async def test_delete_syllabus_config(db):
    """Deletes and subsequent get returns None."""
    await get_or_create_user(db, 1, "Alice")
    await upsert_syllabus_config(db, 1, 2.0, 3)

    await delete_syllabus_config(db, 1)
    config = await get_syllabus_config(db, 1)
    assert config is None


# ── FSM state tests ──────────────────────────────────────────────────


def test_syllabus_config_states_importable():
    """States are importable and have correct substates."""
    from scorm_agents.bot.states import SyllabusConfigStates

    assert hasattr(SyllabusConfigStates, "asking_hours")
    assert hasattr(SyllabusConfigStates, "asking_sections")


def test_syllabus_config_states_are_states_group():
    """Verify StateGroup structure."""
    from aiogram.fsm.state import StatesGroup

    from scorm_agents.bot.states import SyllabusConfigStates

    assert issubclass(SyllabusConfigStates, StatesGroup)


# ── Architect prompt tests ───────────────────────────────────────────


def test_build_system_prompt_no_constraints():
    """Default prompt unchanged (backward compat)."""
    from scorm_agents.architect.agent import SYSTEM_PROMPT, build_system_prompt

    prompt = build_system_prompt()
    assert prompt == SYSTEM_PROMPT


def test_build_system_prompt_with_hours_and_sections():
    """Constraints section appended when both params provided."""
    from scorm_agents.architect.agent import build_system_prompt

    prompt = build_system_prompt(course_hours=4.0, num_sections=5)
    assert "EXACTLY 5 modules" in prompt
    assert "4 hours" in prompt
    assert "Course Constraints" in prompt


def test_build_system_prompt_with_goals_and_constraints():
    """Both goals and constraints in prompt."""
    from scorm_agents.architect.agent import build_system_prompt

    prompt = build_system_prompt(
        goals=["Learn Python", "Master OOP"],
        course_hours=2.0,
        num_sections=3,
    )
    assert "Learning Goals" in prompt
    assert "Learn Python" in prompt
    assert "EXACTLY 3 modules" in prompt
    assert "2 hours" in prompt


def test_build_system_prompt_hours_only():
    """Only hours constraint without sections."""
    from scorm_agents.architect.agent import build_system_prompt

    prompt = build_system_prompt(course_hours=8.0)
    assert "8 hours" in prompt
    assert "EXACTLY" not in prompt  # no section constraint


def test_build_system_prompt_sections_only():
    """Only sections constraint without hours."""
    from scorm_agents.architect.agent import build_system_prompt

    prompt = build_system_prompt(num_sections=4)
    assert "EXACTLY 4 modules" in prompt
    assert "hours" not in prompt.split("Course Constraints")[1].split("modules")[0]


# ── Syllabus display tests ───────────────────────────────────────────


def test_pluralize_lessons():
    """Test all Russian plural forms."""
    from scorm_agents.bot.pipeline_runner import _pluralize_lessons

    assert _pluralize_lessons(1) == "урок"
    assert _pluralize_lessons(2) == "урока"
    assert _pluralize_lessons(3) == "урока"
    assert _pluralize_lessons(4) == "урока"
    assert _pluralize_lessons(5) == "уроков"
    assert _pluralize_lessons(10) == "уроков"
    assert _pluralize_lessons(11) == "уроков"
    assert _pluralize_lessons(12) == "уроков"
    assert _pluralize_lessons(14) == "уроков"
    assert _pluralize_lessons(21) == "урок"
    assert _pluralize_lessons(22) == "урока"
    assert _pluralize_lessons(25) == "уроков"
    assert _pluralize_lessons(111) == "уроков"


def test_build_syllabus_compact():
    """Generates correct HTML for a sample CourseStructure."""
    from scorm_agents.architect.schema import (
        CourseStructure,
        Lesson,
        LearningObjective,
        Module,
    )
    from scorm_agents.bot.pipeline_runner import _build_syllabus_compact

    structure = CourseStructure(
        title="Test Course",
        description="A test",
        modules=[
            Module(title="Mod 1", lessons=[
                Lesson(title="L1", objectives=[LearningObjective(text="O1")]),
                Lesson(title="L2", objectives=[]),
            ]),
            Module(title="Mod 2", lessons=[
                Lesson(title="L3", objectives=[]),
            ]),
        ],
    )
    text = _build_syllabus_compact(structure)
    assert "Test Course" in text
    assert "A test" in text
    assert "Модуль 1" in text
    assert "Mod 1" in text
    assert "2 урока" in text  # Module 1 has 2 lessons
    assert "1 урок" in text  # Module 2 has 1 lesson
    assert "3 урока" in text  # Total: 3 lessons


def test_build_module_detail():
    """Generates correct detail for a sample Module."""
    from scorm_agents.architect.schema import Lesson, LearningObjective, Module
    from scorm_agents.bot.pipeline_runner import _build_module_detail

    mod = Module(title="Intro", lessons=[
        Lesson(title="Getting Started", objectives=[
            LearningObjective(text="Set up environment"),
            LearningObjective(text="Run first program"),
        ]),
        Lesson(title="Basics", objectives=[
            LearningObjective(text="Understand variables"),
        ]),
    ])
    text = _build_module_detail(mod, 1)
    assert "Модуль 1: Intro" in text
    assert "Getting Started" in text
    assert "Set up environment" in text
    assert "Run first program" in text
    assert "Basics" in text
    assert "Understand variables" in text
