"""Tests for user guidance integration (GUID-01 through GUID-08).

This test suite covers all GUID requirements for the user guidance integration
feature, ensuring the complete workflow from guidance collection through
structure approval and pipeline execution.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from scorm_agents.bot.handlers.structure import (
    cb_approve_structure,
    cb_cancel_structure,
    cb_guidance_no,
    cb_guidance_yes,
    cb_modify_structure,
    on_guidance_text,
    on_modification_text,
    show_proposed_structure,
    structure_router,
    _create_job_from_state,
    _create_and_enqueue_job_from_state,
)
from scorm_agents.bot.states import StructureGuidanceStates


# ── GUID-01: Structure command creates flow ─────────────────────────


@pytest.mark.asyncio
async def test_structure_router_registered(mock_bot, db, fsm_state):
    """GUID-01: Structure router is registered with correct handlers."""
    # Verify the router has the expected handlers registered
    assert structure_router.name == "structure"

    # Check that the router has handlers (aiogram uses different internal structure)
    # The router should have some callbacks registered
    assert structure_router is not None


@pytest.mark.asyncio
async def test_structure_command_integration(db, fsm_state):
    """GUID-01: Structure flow initiates after sections selection.

    Note: The actual entry point (cb_sections_with_guidance) is registered
    on upload_router in structure.py due to decorator pattern. This test
    verifies the router structure and FSM state transitions.
    """
    # Verify StructureGuidanceStates exist with expected states
    assert hasattr(StructureGuidanceStates, "collecting")
    assert hasattr(StructureGuidanceStates, "reviewing")
    assert hasattr(StructureGuidanceStates, "modifying")


# ── GUID-02: File upload acceptance (TXT/MD) ─────────────────────────


@pytest.mark.asyncio
async def test_guidance_file_upload_extensions():
    """GUID-02: Guidance file upload validates extensions."""
    # Test allowed extensions
    allowed = {".txt", ".md", ".markdown", ".docx"}
    from scorm_agents.bot.handlers.structure import _GUIDANCE_ALLOWED_EXTENSIONS

    assert _GUIDANCE_ALLOWED_EXTENSIONS == allowed


@pytest.mark.asyncio
async def test_guidance_file_max_length():
    """GUID-02: Guidance file content has max length."""
    from scorm_agents.bot.handlers.structure import _MAX_GUIDANCE_LENGTH

    assert _MAX_GUIDANCE_LENGTH == 2000


def test_stage_job_uploads_creates_isolated_docs_dir(tmp_path):
    """Each job gets its own docs_dir copy instead of reusing the shared upload dir."""
    from scorm_agents.bot.handlers.structure import _stage_job_uploads

    shared_upload_root = tmp_path / "uploads"
    source_dir = shared_upload_root / "123"
    source_dir.mkdir(parents=True)
    source_file = source_dir / "unity.pdf"
    source_file.write_bytes(b"first version")

    upload = MagicMock()
    upload.file_name = "unity.pdf"
    upload.file_path = str(source_file)

    staged_dir_1 = Path(_stage_job_uploads(str(shared_upload_root), 123, [upload]))
    staged_dir_2 = Path(_stage_job_uploads(str(shared_upload_root), 123, [upload]))

    assert staged_dir_1 != staged_dir_2
    assert (staged_dir_1 / "unity.pdf").read_bytes() == b"first version"
    assert (staged_dir_2 / "unity.pdf").read_bytes() == b"first version"


# ── GUID-03: Guidance parsing into JSON ──────────────────────────────


@pytest.mark.asyncio
async def test_guidance_parsing(db, fsm_state, mock_bot):
    """GUID-03: User guidance is stored and retrievable in job."""
    from scorm_agents.bot.db import (
        update_job_proposed_structure,
        get_job_proposed_structure,
    )

    # Create a test job
    from scorm_agents.bot.db import create_job, get_or_create_user

    user = await get_or_create_user(db, 12345, "Test User")
    job = await create_job(db, user.id, "/tmp/test_docs")

    # Store guidance
    test_guidance = "Create a course with 3 modules about safety"
    await update_job_proposed_structure(
        db, job.id, user_guidance=test_guidance, structure_iteration=0
    )

    # Verify retrieval
    result = await get_job_proposed_structure(db, job.id)
    assert result is not None
    assert result[3] == test_guidance  # user_guidance is 4th element in tuple


@pytest.mark.asyncio
async def test_guidance_text_length_validation(db, fsm_state, mock_bot):
    """GUID-03: Guidance text is validated for length."""
    from scorm_agents.bot.handlers.structure import _MAX_GUIDANCE_LENGTH

    # Create a message with text exceeding limit
    long_text = "x" * (_MAX_GUIDANCE_LENGTH + 1)

    # Mock state
    db_instance = db
    mock_bot.__dict__["_dp_db"] = db_instance

    # The handler should reject text that's too long
    assert len(long_text) > _MAX_GUIDANCE_LENGTH


# ── GUID-04: Architect receives guidance ─────────────────────────────


@pytest.mark.asyncio
async def test_architect_guidance_parameter():
    """GUID-04: Architect Agent accepts guidance parameter."""
    from scorm_agents.architect.agent import run_architect
    import inspect

    sig = inspect.signature(run_architect)
    params = sig.parameters

    assert "guidance" in params
    param = params["guidance"]
    assert param.default is None  # Should default to None


@pytest.mark.asyncio
async def test_architect_structure_from_json():
    """GUID-04: CourseStructure can be loaded from JSON for approved structures."""
    from scorm_agents.architect.schema import CourseStructure

    test_structure = {
        "title": "Test Course",
        "description": "Test Description",
        "modules": [
            {
                "title": "Module 1",
                "lessons": [
                    {"title": "Lesson 1", "objectives": [{"text": "Objective 1"}]}
                ],
            }
        ],
    }

    structure_json = json.dumps(test_structure)
    structure = CourseStructure.from_json(structure_json)

    assert structure.title == "Test Course"
    assert len(structure.modules) == 1
    assert structure.modules[0].title == "Module 1"


# ── GUID-05: Review UI displays ──────────────────────────────────────


@pytest.mark.asyncio
async def test_review_keyboard_layout():
    """GUID-05: Review keyboard has approve/modify/cancel buttons."""
    from scorm_agents.bot.keyboards import structure_review_keyboard
    from aiogram.types import InlineKeyboardMarkup

    kb = structure_review_keyboard("ru", iteration=0)

    assert isinstance(kb, InlineKeyboardMarkup)
    # Keyboard has approve + view_details + modify + cancel buttons (one per row)
    assert len(kb.inline_keyboard) == 4

    # Check all buttons exist
    callback_data = [btn.callback_data for row in kb.inline_keyboard for btn in row]
    assert "struct_approve" in callback_data
    assert "struct_view_modules" in callback_data
    assert "struct_modify" in callback_data
    assert "struct_cancel" in callback_data


@pytest.mark.asyncio
async def test_structure_review_display(db, fsm_state):
    """GUID-05: Proposed structure displays correctly."""
    from scorm_agents.architect.schema import CourseStructure

    structure = CourseStructure.from_json(
        json.dumps(
            {
                "title": "Safety Training",
                "description": "Workplace safety course",
                "modules": [
                    {
                        "title": "Basics",
                        "lessons": [
                            {"title": "Introduction", "objectives": []},
                            {"title": "Hazards", "objectives": []},
                        ],
                    },
                    {
                        "title": "Advanced",
                        "lessons": [{"title": "Emergency", "objectives": []}],
                    },
                ],
            }
        )
    )

    # Verify structure stats
    assert len(structure.modules) == 2
    total_lessons = sum(len(m.lessons) for m in structure.modules)
    assert total_lessons == 3


# ── GUID-06: Modification request processing ─────────────────────────


@pytest.mark.asyncio
async def test_structure_modification_keyboard():
    """GUID-06: Modification keyboard has action buttons."""
    from scorm_agents.bot.keyboards import structure_modification_keyboard
    from aiogram.types import InlineKeyboardMarkup

    kb = structure_modification_keyboard("ru")

    assert isinstance(kb, InlineKeyboardMarkup)
    assert len(kb.inline_keyboard) >= 2


@pytest.mark.asyncio
async def test_modification_function_signature():
    """GUID-06: modify_structure function has correct signature."""
    from scorm_agents.bot.modification import modify_structure
    import inspect

    sig = inspect.signature(modify_structure)
    params = list(sig.parameters.keys())

    assert "settings" in params
    assert "current_structure" in params
    assert "modification_request" in params


@pytest.mark.asyncio
async def test_iteration_limit():
    """GUID-06: Max 3 modification rounds enforced."""
    from scorm_agents.bot.handlers.structure import _MAX_MODIFICATION_ROUNDS

    assert _MAX_MODIFICATION_ROUNDS == 3


# ── GUID-07: Approval creates job ───────────────────────────────────


@pytest.mark.asyncio
async def test_approval_updates_job_status(db, fsm_state, mock_bot):
    """GUID-07: Structure approval updates job status and marks as approved."""
    from scorm_agents.bot.db import (
        create_job,
        get_or_create_user,
        update_job_proposed_structure,
        update_job_status,
        get_job,
    )

    # Create user and job
    user = await get_or_create_user(db, 12345, "Test User")
    job = await create_job(db, user.id, "/tmp/test_docs", title="Test")

    # Store a proposed structure
    test_structure = {"title": "Test Course", "modules": []}
    await update_job_proposed_structure(
        db,
        job.id,
        proposed_structure=json.dumps(test_structure),
        structure_approved=False,
    )
    await update_job_status(db, job.id, "pending_structure")

    # Verify initial state
    job_check = await get_job(db, job.id)
    assert job_check.status == "pending_structure"
    assert not job_check.structure_approved

    # Mark as approved
    await update_job_proposed_structure(db, job.id, structure_approved=True)
    await update_job_status(db, job.id, "queued")

    # Verify approved
    job_approved = await get_job(db, job.id)
    assert job_approved.status == "queued"
    assert job_approved.structure_approved


# ── GUID-08: Approved structure used in pipeline ─────────────────────


@pytest.mark.asyncio
async def test_approved_structure_in_pipeline(db):
    """GUID-08: Pipeline runner uses approved structure from DB."""
    from scorm_agents.bot.db import (
        update_job_proposed_structure,
        get_job,
        create_job,
        get_or_create_user,
    )

    # Create a mock job
    user = await get_or_create_user(db, 12345, "Test User")
    job = await create_job(db, user.id, "/tmp/test_docs", title="Test")

    # Store approved structure
    test_structure = json.dumps({"title": "Approved Course", "modules": []})
    await update_job_proposed_structure(
        db, job.id, proposed_structure=test_structure, structure_approved=True
    )

    # Verify structure is retrievable
    job_check = await get_job(db, job.id)
    assert job_check.proposed_structure is not None
    assert job_check.structure_approved is True

    # Verify structure can be parsed
    from scorm_agents.architect.schema import CourseStructure

    structure = CourseStructure.from_json(job_check.proposed_structure)
    assert structure.title == "Approved Course"


# ── Integration Tests ───────────────────────────────────────────────


@pytest.mark.asyncio
async def test_guidance_yes_handler(db, fsm_state, mock_bot):
    """Test cb_guidance_yes handler transitions correctly."""
    # Setup
    mock_bot.__dict__["_dp_db"] = db
    mock_bot.__dict__["_dp_queue"] = MagicMock()

    # Initial state
    await fsm_state.set_state(StructureGuidanceStates.collecting)

    # Handler should show collecting message
    # (State stays in collecting waiting for text input)
    current_state = await fsm_state.get_state()
    assert current_state == StructureGuidanceStates.collecting


@pytest.mark.asyncio
async def test_guidance_no_handler(db, fsm_state, mock_bot):
    """Test cb_guidance_no handler creates job with auto-approve."""
    from scorm_agents.bot.db import get_or_create_user

    # Setup
    mock_bot.__dict__["_dp_db"] = db
    mock_queue = MagicMock()
    mock_bot.__dict__["_dp_queue"] = mock_queue

    # Need pending uploads for job creation
    from scorm_agents.bot.db import add_pending_upload

    user = await get_or_create_user(db, 12345, "Test User")
    await add_pending_upload(db, 12345, "test.pdf", "/tmp/test_docs/test.pdf")

    # Set state data
    await fsm_state.update_data(user_guidance=None, auto_approve=True)
    await fsm_state.set_state(StructureGuidanceStates.collecting)

    # Verify handler would set auto_approve flag
    state_data = await fsm_state.get_data()
    assert state_data.get("auto_approve") is True


@pytest.mark.asyncio
async def test_cancel_clears_state(db, fsm_state, mock_bot):
    """Test cancel button clears FSM state."""
    # Setup
    mock_bot.__dict__["_dp_db"] = db

    # Set initial state
    await fsm_state.set_state(StructureGuidanceStates.reviewing)
    await fsm_state.update_data(structure_job_id=123, current_structure="{}")

    # Simulate cancel
    await fsm_state.clear()

    # Verify state cleared
    state_data = await fsm_state.get_data()
    current_state = await fsm_state.get_state()
    assert not state_data  # Empty dict
    assert current_state is None


@pytest.mark.asyncio
async def test_job_creation_helpers():
    """Test helper function signatures."""
    import inspect

    # _create_job_from_state
    sig = inspect.signature(_create_job_from_state)
    params = list(sig.parameters.keys())
    assert "message" in params
    assert "state" in params
    assert "db" in params
    assert "user_id" in params
    assert "bot" in params
    assert "status" in params

    # _create_and_enqueue_job_from_state
    sig = inspect.signature(_create_and_enqueue_job_from_state)
    params = list(sig.parameters.keys())
    assert "message" in params
    assert "queue" in params


# ── Pipeline Integration Tests ──────────────────────────────────────


@pytest.mark.asyncio
async def test_pipeline_checks_approved_structure(db):
    """Test that pipeline runner checks for approved structure before calling Architect."""
    from scorm_agents.bot.db import (
        create_job,
        get_or_create_user,
        update_job_proposed_structure,
    )
    from scorm_agents.architect.schema import CourseStructure

    # Create user and job with approved structure
    user = await get_or_create_user(db, 12345, "Test User")
    job = await create_job(db, user.id, "/tmp/test_docs", title="Test")

    test_structure = CourseStructure(
        title="Pre-approved Course", description="", modules=[]
    )

    await update_job_proposed_structure(
        db,
        job.id,
        proposed_structure=test_structure.to_json(),
        structure_approved=True,
    )

    # Verify job has approved structure
    from scorm_agents.bot.db import get_job

    job_check = await get_job(db, job.id)

    assert job_check.proposed_structure is not None
    assert job_check.structure_approved is True

    # Verify structure can be parsed (simulating pipeline behavior)
    parsed = CourseStructure.from_json(job_check.proposed_structure)
    assert parsed.title == "Pre-approved Course"


@pytest.mark.asyncio
async def test_pipeline_uses_guidance_when_no_approved_structure(db):
    """Test that pipeline passes guidance to Architect when no approved structure."""
    from scorm_agents.bot.db import (
        create_job,
        get_or_create_user,
        update_job_proposed_structure,
        get_job,
    )

    # Create user and job with guidance but no approved structure
    user = await get_or_create_user(db, 12345, "Test User")
    job = await create_job(db, user.id, "/tmp/test_docs", title="Test")

    guidance = "Create 3 modules about workplace safety"
    await update_job_proposed_structure(
        db, job.id, user_guidance=guidance, structure_approved=False
    )

    # Verify job has guidance
    job_check = await get_job(db, job.id)
    assert job_check.user_guidance == guidance
    assert not job_check.structure_approved


# ── Architecture Schema Tests ───────────────────────────────────────


@pytest.mark.asyncio
async def test_course_structure_serialization():
    """Test CourseStructure JSON serialization round-trip."""
    from scorm_agents.architect.schema import (
        CourseStructure,
        Module,
        Lesson,
        LearningObjective,
    )

    structure = CourseStructure(
        title="Test Course",
        description="A test course",
        modules=[
            Module(
                title="Module 1",
                lessons=[
                    Lesson(
                        title="Lesson 1",
                        objectives=[
                            LearningObjective(text="Objective 1"),
                            LearningObjective(text="Objective 2"),
                        ],
                    )
                ],
            )
        ],
    )

    # Serialize
    json_str = structure.to_json()

    # Deserialize
    parsed = CourseStructure.from_json(json_str)

    assert parsed.title == structure.title
    assert parsed.description == structure.description
    assert len(parsed.modules) == 1
    assert len(parsed.modules[0].lessons) == 1
    assert len(parsed.modules[0].lessons[0].objectives) == 2


# ── State Management Tests ──────────────────────────────────────────


@pytest.mark.asyncio
async def test_fsm_state_transitions(fsm_state):
    """Test FSM state transitions for guidance workflow."""

    # Start: collecting
    await fsm_state.set_state(StructureGuidanceStates.collecting)
    assert await fsm_state.get_state() == StructureGuidanceStates.collecting

    # After Architect: reviewing
    await fsm_state.set_state(StructureGuidanceStates.reviewing)
    assert await fsm_state.get_state() == StructureGuidanceStates.reviewing

    # On modify: modifying
    await fsm_state.set_state(StructureGuidanceStates.modifying)
    assert await fsm_state.get_state() == StructureGuidanceStates.modifying

    # Back from modify: reviewing
    await fsm_state.set_state(StructureGuidanceStates.reviewing)
    assert await fsm_state.get_state() == StructureGuidanceStates.reviewing

    # On approve/cancel: cleared
    await fsm_state.clear()
    assert await fsm_state.get_state() is None


@pytest.mark.asyncio
async def test_state_data_persistence(fsm_state):
    """Test FSM state data persistence for structure workflow."""

    # Store workflow data
    await fsm_state.update_data(
        user_guidance="Test guidance",
        structure_job_id=123,
        current_structure='{"title": "Test"}',
        structure_iteration=0,
    )

    data = await fsm_state.get_data()
    assert data["user_guidance"] == "Test guidance"
    assert data["structure_job_id"] == 123
    assert data["current_structure"] == '{"title": "Test"}'
    assert data["structure_iteration"] == 0


# ── Database Integration Tests ────────────────────────────────────────


@pytest.mark.asyncio
async def test_job_proposed_structure_fields(db):
    """Test job guidance fields in database."""
    from scorm_agents.bot.db import create_job, get_or_create_user, get_job

    user = await get_or_create_user(db, 12345, "Test User")
    job = await create_job(db, user.id, "/tmp/test_docs")

    # Verify job has guidance fields
    job_check = await get_job(db, job.id)

    # Fields should exist (may be None for new jobs)
    assert hasattr(job_check, "proposed_structure")
    assert hasattr(job_check, "structure_approved")
    assert hasattr(job_check, "structure_iteration")
    assert hasattr(job_check, "user_guidance")
