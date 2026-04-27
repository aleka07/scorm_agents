"""Structure guidance handlers for user-guided course structure.

Handles the optional guidance collection flow after syllabus configuration.
Users can describe desired course structure via free text or file upload.

Extends to include review, modification, and approval workflow per D-10 through D-20:
- Compact summary display with approve/modify/cancel buttons
- LLM-powered structure modification agent
- Modification interface with action buttons and free text input
- Up to 3 modification rounds enforced
"""

from __future__ import annotations

import asyncio
import logging
import shutil
import uuid
from pathlib import Path
from typing import Any

from aiogram import Bot, F, Router, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext

from scorm_agents.bot.config import get_bot_settings
from scorm_agents.bot.db import (
    clear_pending_uploads,
    create_job,
    get_job_proposed_structure,
    get_language_config,
    get_or_create_user,
    get_pending_uploads,
    get_queued_jobs_count,
    get_syllabus_config,
    update_job_proposed_structure,
    upsert_syllabus_config,
)
from scorm_agents.bot.handlers.upload import upload_router
from scorm_agents.bot.keyboards import (
    main_menu_keyboard,
    module_detail_keyboard,
    structure_modification_keyboard,
    structure_modules_overview_keyboard,
    structure_review_keyboard,
)
from scorm_agents.bot.modification import modify_structure
from scorm_agents.bot.states import StructureGuidanceStates, SyllabusConfigStates
from scorm_agents.bot.utils import safe_callback_answer
from scorm_agents.translations import get_text

logger = logging.getLogger(__name__)

structure_router = Router(name="structure")

# Allowed file extensions for guidance documents
_GUIDANCE_ALLOWED_EXTENSIONS = {".txt", ".md", ".markdown", ".docx"}
_MAX_GUIDANCE_LENGTH = 2000  # Maximum characters for guidance text
_MAX_MODIFICATION_ROUNDS = 3  # Maximum modification iterations per D-17


def _stage_job_uploads(upload_root: str, user_id: int, uploads: list[Any]) -> str:
    """Copy current uploads into a unique per-job directory."""
    staged_dir = Path(upload_root) / str(user_id) / "jobs" / uuid.uuid4().hex
    staged_dir.mkdir(parents=True, exist_ok=True)

    for upload in uploads:
        source = Path(upload.file_path)
        if not source.exists():
            raise FileNotFoundError(f"Uploaded file not found: {source}")
        shutil.copy2(source, staged_dir / upload.file_name)

    return str(staged_dir)


def _guidance_prompt_keyboard(lang: str) -> types.InlineKeyboardMarkup:
    """Keyboard for guidance prompt with Yes/No options."""
    return types.InlineKeyboardMarkup(
        inline_keyboard=[
            [
                types.InlineKeyboardButton(
                    text=get_text("bot.guidance_yes", lang),
                    callback_data="guidance_yes",
                ),
                types.InlineKeyboardButton(
                    text=get_text("bot.guidance_no", lang),
                    callback_data="guidance_no",
                ),
            ],
        ]
    )


# ── Entry point from upload.py ───────────────────────────────────────


@upload_router.callback_query(
    SyllabusConfigStates.asking_sections,
    F.data.startswith("config_sections_"),
)
async def cb_sections_with_guidance(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Handle sections selection and redirect to guidance collection.

    Replaces the original cb_config_sections to insert guidance flow
    before job creation.
    """
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return

    try:
        num_sections = int(callback.data.split("config_sections_")[1])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await safe_callback_answer(callback, "❌ Invalid value")
        return

    # Store num_sections in FSM state for later use
    await state.update_data(num_sections=num_sections)

    # Get current config and update with num_sections
    config = await get_syllabus_config(db, callback.from_user.id)
    course_hours = config.course_hours if config else 2.0
    await upsert_syllabus_config(db, callback.from_user.id, course_hours, num_sections)

    # Get language for translations
    lang = await get_language_config(db, callback.from_user.id)

    # Transition to guidance collection state
    await state.set_state(StructureGuidanceStates.collecting)

    # Show guidance prompt with Yes/No keyboard
    text = get_text("bot.guidance_prompt", lang)
    kb = _guidance_prompt_keyboard(lang)

    try:
        await callback.message.edit_text(text, reply_markup=kb)  # type: ignore[union-attr]
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(text, reply_markup=kb)  # type: ignore[union-attr]
    except Exception:
        await callback.message.answer(text, reply_markup=kb)  # type: ignore[union-attr]

    await safe_callback_answer(callback)


# ── Guidance choice handlers ─────────────────────────────────────────


@structure_router.callback_query(
    StructureGuidanceStates.collecting,
    F.data == "guidance_yes",
)
async def cb_guidance_yes(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """User wants to provide structure guidance."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return

    lang = await get_language_config(db, callback.from_user.id)

    # Show collecting message with file upload hint
    text = get_text("bot.guidance_collecting", lang)

    try:
        await callback.message.edit_text(text)  # type: ignore[union-attr]
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(text)  # type: ignore[union-attr]
    except Exception:
        await callback.message.answer(text)  # type: ignore[union-attr]

    # Stay in collecting state waiting for text or document
    await safe_callback_answer(callback)


@structure_router.callback_query(
    StructureGuidanceStates.collecting,
    F.data == "guidance_no",
)
async def cb_guidance_no(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """User wants AI to decide structure — skip guidance."""
    db = callback.bot.__dict__.get("_dp_db")
    queue = callback.bot.__dict__.get("_dp_queue")
    if not db or not queue:
        await safe_callback_answer(callback)
        return

    lang = await get_language_config(db, callback.from_user.id)

    # Show skip message
    text = get_text("bot.guidance_skip", lang)

    try:
        await callback.message.edit_text(text)  # type: ignore[union-attr]
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(text)  # type: ignore[union-attr]
    except Exception:
        await callback.message.answer(text)  # type: ignore[union-attr]

    # Store empty guidance (None) and auto_approve flag in state
    await state.update_data(user_guidance=None, auto_approve=True)

    # Proceed to create job
    await _create_and_enqueue_job_from_state(
        callback.message, state, db, queue, callback.from_user.id, callback.bot
    )

    await safe_callback_answer(callback)


# ── Guidance text input handler ──────────────────────────────────────


@structure_router.message(
    StructureGuidanceStates.collecting,
    F.text,
)
async def on_guidance_text(
    message: types.Message,
    state: FSMContext,
) -> None:
    """Handle free-text guidance input from user.

    Creates job with 'pending_structure' status, calls Architect with guidance,
    stores proposed structure, and shows for review.
    """
    db = message.bot.__dict__.get("_dp_db")  # type: ignore[union-attr]
    if not db:
        await message.answer("❌ Service unavailable.")
        return

    lang = await get_language_config(db, message.from_user.id)  # type: ignore[union-attr]

    # Validate text length
    text_content = message.text or ""  # type: ignore[union-attr]
    if len(text_content) > _MAX_GUIDANCE_LENGTH:
        await message.answer(
            f"⚠️ Text is too long ({len(text_content)} characters). "
            f"Maximum: {_MAX_GUIDANCE_LENGTH} characters.\n"
            f"Please shorten the description."
        )
        return

    # Store guidance in state
    await state.update_data(user_guidance=text_content)

    # Show confirmation
    confirmation = get_text("bot.guidance_received", lang)
    processing_msg = await message.answer(confirmation)

    # Create job with 'pending_structure' status
    job = await _create_job_from_state(
        message,
        state,
        db,
        message.from_user.id,  # type: ignore[union-attr]
        message.bot,  # type: ignore[union-attr]
        status="pending_structure",
    )

    if not job:
        return  # Error already handled in _create_job_from_state

    # Get syllabus config
    syllabus_config = await get_syllabus_config(db, message.from_user.id)  # type: ignore[union-attr]

    # Get settings for Architect call
    from scorm_agents.config import get_settings

    settings = get_settings()

    # Call Architect with timeout handling
    try:
        # Show "Generating..." message per D-28
        generating_text = get_text("bot.structure_generating", lang)
        await processing_msg.edit_text(generating_text)

        # Get doc_ids
        from scorm_agents.ingestion.converter import build_doc_id, discover_documents

        docs_path = Path(job.docs_dir)
        doc_ids = [
            build_doc_id(file_path, strategy="content_hash")
            for file_path in discover_documents(docs_path)
        ]

        # Import Architect agent
        from scorm_agents.architect.agent import run_architect

        # Call Architect with timeout
        timeout_seconds = getattr(settings, "structure_timeout", 60)

        try:
            structure = await asyncio.wait_for(
                run_architect(
                    settings,
                    doc_ids=doc_ids,
                    course_hours=syllabus_config.course_hours
                    if syllabus_config
                    else None,
                    num_sections=syllabus_config.num_sections
                    if syllabus_config
                    else None,
                    language=lang,
                    guidance=text_content,
                ),
                timeout=timeout_seconds,
            )
        except asyncio.TimeoutError:
            # Show "Still working..." per D-29
            timeout_text = get_text("bot.structure_timeout", lang)
            await processing_msg.edit_text(timeout_text)
            # Continue waiting without timeout
            structure = await run_architect(
                settings,
                doc_ids=doc_ids,
                course_hours=syllabus_config.course_hours if syllabus_config else None,
                num_sections=syllabus_config.num_sections if syllabus_config else None,
                language=lang,
                guidance=text_content,
            )

        # Store proposed structure (not yet approved)
        from scorm_agents.architect.schema import CourseStructure

        structure_json = structure.to_json()
        await update_job_proposed_structure(
            db,
            job.id,
            proposed_structure=structure_json,
            structure_approved=False,
            structure_iteration=0,
        )

        # Update state with structure for review
        await state.update_data(
            current_structure=structure_json,
            structure_job_id=job.id,
            structure_iteration=0,
        )

        # Transition to reviewing state
        await state.set_state(StructureGuidanceStates.reviewing)

        # Show proposed structure for review
        await show_proposed_structure(message, structure, job.id, 0, lang)

    except Exception as e:
        logger.exception("Failed to generate structure: %s", e)
        await processing_msg.edit_text(
            "❌ Structure generation failed. Try again or skip this step."
        )
        # Allow user to continue without guidance
        await state.clear()


# ── Guidance document upload handler ─────────────────────────────────


@structure_router.message(
    StructureGuidanceStates.collecting,
    F.content_type == types.ContentType.DOCUMENT,
)
async def on_guidance_document(
    message: types.Message,
    state: FSMContext,
    bot: Bot,
) -> None:
    """Handle guidance document upload (TXT, Markdown, DOCX)."""
    db = bot.__dict__.get("_dp_db")
    queue = bot.__dict__.get("_dp_queue")
    if not db or not queue:
        await message.answer("❌ Service unavailable.")
        return

    doc = message.document
    if not doc or not doc.file_name:
        await message.answer("⚠️ Could not get the file. Please try again.")
        return

    # Validate file extension
    ext = Path(doc.file_name).suffix.lower()
    if ext not in _GUIDANCE_ALLOWED_EXTENSIONS:
        await message.answer(
            f"❌ Format <b>{ext}</b> is not supported for structure guidance.\n"
            f"Supported formats: TXT, Markdown (MD), DOCX"
        )
        return

    lang = await get_language_config(db, message.from_user.id)  # type: ignore[union-attr]

    # Download and extract text (simple text files only for now)
    try:
        file_content = await bot.download(doc)
        if file_content:
            if ext in (".txt", ".md", ".markdown"):
                # Read as text
                text_content = file_content.read().decode("utf-8")
            elif ext == ".docx":
                # For now, DOCX not fully supported — inform user
                await message.answer(
                    "⚠️ DOCX files are not supported for structure guidance yet. "
                    "Please send a text description or a TXT file."
                )
                return
            else:
                text_content = ""
        else:
            text_content = ""
    except Exception as e:
        logger.exception("Failed to read guidance file: %s", e)
        await message.answer(
            "⚠️ Could not read the file. Try sending a text description."
        )
        return

    # Validate text length
    if len(text_content) > _MAX_GUIDANCE_LENGTH:
        await message.answer(
            f"⚠️ File content is too long ({len(text_content)} characters). "
            f"Maximum: {_MAX_GUIDANCE_LENGTH} characters.\n"
            f"Please shorten the description."
        )
        return

    # Store guidance in state
    await state.update_data(user_guidance=text_content)

    # Show confirmation
    confirmation = get_text("bot.guidance_received", lang)
    await message.answer(confirmation)

    # Proceed to create job
    await _create_and_enqueue_job_from_state(
        message, state, db, queue, message.from_user.id, bot
    )


# ── Job creation helper ───────────────────────────────────────────────


async def _call_architect_with_timeout(
    message: types.Message,
    settings: Any,
    job_id: int,
    guidance: str | None,
    syllabus_config: Any,
) -> Any:  # CourseStructure
    """Call Architect with timeout handling per D-29."""
    from scorm_agents.architect.agent import run_architect
    from scorm_agents.ingestion.converter import build_doc_id, discover_documents
    from scorm_agents.bot.db import get_job
    from scorm_agents.config import get_settings

    # Get job to find docs_dir
    job = await get_job(message.bot.__dict__.get("_dp_db"), job_id)
    if not job:
        raise ValueError("Job not found")

    # Get doc_ids from the job's docs_dir
    docs_path = Path(job.docs_dir)
    doc_ids = [
        build_doc_id(file_path, strategy="content_hash")
        for file_path in discover_documents(docs_path)
    ]

    # Show "Generating..." message per D-28
    lang = syllabus_config.language if syllabus_config else "ru"
    generating_text = get_text("bot.structure_generating", lang)
    await message.edit_text(generating_text)

    # Call Architect with timeout
    settings_core = get_settings()
    timeout_seconds = getattr(settings_core, "structure_timeout", 60)

    try:
        structure = await asyncio.wait_for(
            run_architect(
                settings_core,
                doc_ids=doc_ids,
                course_hours=syllabus_config.course_hours if syllabus_config else None,
                num_sections=syllabus_config.num_sections if syllabus_config else None,
                language=lang,
                guidance=guidance,
            ),
            timeout=timeout_seconds,
        )
    except asyncio.TimeoutError:
        # Show "Still working..." per D-29
        timeout_text = get_text("bot.structure_timeout", lang)
        await message.edit_text(timeout_text)
        # Continue waiting without timeout
        structure = await run_architect(
            settings_core,
            doc_ids=doc_ids,
            course_hours=syllabus_config.course_hours if syllabus_config else None,
            num_sections=syllabus_config.num_sections if syllabus_config else None,
            language=lang,
            guidance=guidance,
        )

    return structure


async def _create_job_from_state(
    message: types.Message,
    state: FSMContext,
    db: Any,
    user_id: int,
    bot: Bot,
    status: str = "pending_structure",
) -> Any:  # Job
    """Create job from pending uploads with specified status (does not enqueue)."""
    uploads = await get_pending_uploads(db, user_id)
    user = await get_or_create_user(db, user_id, "User")
    if not uploads:
        await message.answer("⚠️ No uploaded files. Start again: /start")
        await state.clear()
        return None

    # Get state data
    state_data = await state.get_data()
    user_guidance = state_data.get("user_guidance")

    # Stage uploads into a dedicated docs_dir for this job.
    settings = get_bot_settings()
    docs_dir = _stage_job_uploads(settings.upload_dir, user_id, uploads)

    file_names = [u.file_name for u in uploads]
    title = file_names[0].rsplit(".", 1)[0] if len(file_names) == 1 else None

    # Create job with specified status
    job = await create_job(db, user.id, docs_dir, title=title)

    # Update job status if not default
    if status != "queued":
        from scorm_agents.bot.db import update_job_status

        await update_job_status(db, job.id, status)

    # Store guidance if provided
    if user_guidance:
        await update_job_proposed_structure(
            db, job.id, user_guidance=user_guidance, structure_iteration=0
        )

    # Clear pending uploads
    await clear_pending_uploads(db, user_id)

    return job


async def _create_and_enqueue_job_from_state(
    message: types.Message,
    state: FSMContext,
    db: Any,
    queue: Any,
    user_id: int,
    bot: Bot,
) -> None:
    """Create job from pending uploads and state data, then enqueue."""
    uploads = await get_pending_uploads(db, user_id)
    user = await get_or_create_user(db, user_id, "User")
    if not uploads:
        await message.answer("⚠️ No uploaded files. Start again: /start")
        await state.clear()
        return

    # Get state data
    state_data = await state.get_data()
    user_guidance = state_data.get("user_guidance")

    # Stage uploads into a dedicated docs_dir for this job.
    settings = get_bot_settings()
    docs_dir = _stage_job_uploads(settings.upload_dir, user_id, uploads)

    file_names = [u.file_name for u in uploads]
    title = file_names[0].rsplit(".", 1)[0] if len(file_names) == 1 else None

    # Create job
    job = await create_job(db, user.id, docs_dir, title=title)

    # If user provided guidance, store it in job (via guidance fields)
    if user_guidance:
        from scorm_agents.bot.db import update_job_proposed_structure

        await update_job_proposed_structure(
            db, job.id, user_guidance=user_guidance, structure_iteration=0
        )

    # Clear pending uploads from DB
    await clear_pending_uploads(db, user_id)

    # Enqueue
    await queue.enqueue(job.id)
    pending = await get_queued_jobs_count(db)
    lang = await get_language_config(db, user_id)

    queue_labels = {
        "en": {
            "start": "🚀 Starting course generation!",
            "position": "📊 Queue position: <b>{pending}</b>",
            "created": "✅ <b>Job created</b>",
            "files": "📄 Files",
            "ready": "I will let you know when the course is ready. ⏳",
        },
        "ru": {
            "start": "🚀 Начинаю генерацию курса!",
            "position": "📊 Позиция в очереди: <b>{pending}</b>",
            "created": "✅ <b>Задание создано</b>",
            "files": "📄 Файлы",
            "ready": "Я сообщу, когда курс будет готов. ⏳",
        },
        "kk": {
            "start": "🚀 Курсты жасауды бастаймын!",
            "position": "📊 Кезектегі орын: <b>{pending}</b>",
            "created": "✅ <b>Тапсырма жасалды</b>",
            "files": "📄 Файлдар",
            "ready": "Курс дайын болғанда хабарлаймын. ⏳",
        },
    }.get(lang, {
        "start": "🚀 Starting course generation!",
        "position": "📊 Queue position: <b>{pending}</b>",
        "created": "✅ <b>Job created</b>",
        "files": "📄 Files",
        "ready": "I will let you know when the course is ready. ⏳",
    })

    if pending <= 1:
        pos_msg = queue_labels["start"]
    else:
        pos_msg = queue_labels["position"].format(pending=pending)

    enqueue_text = (
        f"{queue_labels['created']}\n\n"
        f"{queue_labels['files']}: {', '.join(file_names)}\n"
        f"{pos_msg}\n\n"
        f"{queue_labels['ready']}"
    )

    try:
        result_msg = await message.edit_text(enqueue_text)  # type: ignore[union-attr]
    except (TelegramBadRequest, Exception):
        result_msg = await message.answer(enqueue_text)  # type: ignore[arg-type]

    # Save setup message_id so pipeline_runner can reuse this message for progress
    if result_msg and hasattr(result_msg, "message_id"):
        from scorm_agents.bot.db import update_job_setup_message_id
        await update_job_setup_message_id(db, job.id, result_msg.message_id)

    await state.clear()


# ── Review and Modification Handlers ────────────────────────────────


async def show_proposed_structure(
    message_or_callback: types.Message | types.CallbackQuery,
    structure: Any,  # CourseStructure
    job_id: int,
    iteration: int,
    lang: str,
) -> None:
    """Display compact summary of proposed structure with review keyboard.

    Per D-10: Shows high-level stats only — "Course 'Title' (N modules, M lessons)"
    Includes approve/modify/cancel buttons per D-12.

    Args:
        message_or_callback: Message or callback to reply/edit.
        structure: CourseStructure from Architect Agent.
        job_id: Job ID for callback data reference.
        iteration: Current modification round (0-3).
        lang: Language code for translations.
    """
    # Build compact summary per D-10
    num_modules = len(structure.modules) if hasattr(structure, "modules") else 0
    num_lessons = sum(
        len(m.lessons) if hasattr(m, "lessons") else 0
        for m in (structure.modules if hasattr(structure, "modules") else [])
    )
    title = structure.title if hasattr(structure, "title") else "Untitled"

    # Module/lesson terminology based on language
    terms = {
        "en": ("module" if num_modules == 1 else "modules", "lesson" if num_lessons == 1 else "lessons"),
        "ru": ("модуль" if num_modules == 1 else "модулей", "урок" if num_lessons == 1 else "уроков"),
        "kk": ("модуль", "сабақ"),
    }.get(lang, ("module" if num_modules == 1 else "modules", "lesson" if num_lessons == 1 else "lessons"))
    module_word, lesson_word = terms

    summary = (
        f"📋 <b>{get_text('bot.structure_review_title', lang)}</b>\n\n"
        f"📚 <b>{title}</b>\n"
        f"📊 {num_modules} {module_word}, {num_lessons} {lesson_word}"
    )

    kb = structure_review_keyboard(lang, iteration)

    # Send or edit message
    if isinstance(message_or_callback, types.CallbackQuery):
        msg = message_or_callback.message
        try:
            await msg.edit_text(summary, reply_markup=kb)  # type: ignore[union-attr]
        except TelegramBadRequest:
            await msg.answer(summary, reply_markup=kb)  # type: ignore[union-attr]
    else:
        await message_or_callback.answer(summary, reply_markup=kb)


@structure_router.callback_query(
    StructureGuidanceStates.reviewing,
    F.data == "struct_approve",
)
async def cb_approve_structure(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Handle approve button — finalize structure and enqueue job."""
    db = callback.bot.__dict__.get("_dp_db")
    queue = callback.bot.__dict__.get("_dp_queue")
    if not db or not queue:
        await safe_callback_answer(callback)
        return

    lang = await get_language_config(db, callback.from_user.id)

    # Get job_id from state
    state_data = await state.get_data()
    job_id = state_data.get("structure_job_id")

    if job_id:
        # Mark as approved in database and update status to queued
        await update_job_proposed_structure(db, int(job_id), structure_approved=True)
        from scorm_agents.bot.db import update_job_status

        await update_job_status(db, int(job_id), "queued")

        # Enqueue the job for processing
        await queue.enqueue(int(job_id))
        pending = await get_queued_jobs_count(db)

    # Clear FSM state
    await state.clear()

    # Show approval message with queue position
    text = get_text("bot.structure_approved", lang)
    if pending > 1:
        positions = {
            "en": "📊 Queue position: <b>{pending}</b>",
            "ru": "📊 Позиция в очереди: <b>{pending}</b>",
            "kk": "📊 Кезектегі орын: <b>{pending}</b>",
        }
        text += f"\n\n{positions.get(lang, positions['en']).format(pending=pending)}"
    elif job_id:
        starts = {
            "en": "🚀 Starting course generation!",
            "ru": "🚀 Начинаю генерацию курса!",
            "kk": "🚀 Курсты жасауды бастаймын!",
        }
        text += f"\n\n{starts.get(lang, starts['en'])}"

    try:
        await callback.message.edit_text(text)  # type: ignore[union-attr]
    except TelegramBadRequest:
        await callback.message.answer(text)  # type: ignore[union-attr]

    await safe_callback_answer(callback)


@structure_router.callback_query(
    StructureGuidanceStates.reviewing,
    F.data == "struct_modify",
)
async def cb_modify_structure(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Handle modify button — enter modification state."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return

    lang = await get_language_config(db, callback.from_user.id)

    # Transition to modifying state
    await state.set_state(StructureGuidanceStates.modifying)

    # Show modification interface with action buttons
    text = get_text("bot.structure_modifying_prompt", lang)
    kb = structure_modification_keyboard(lang)

    try:
        await callback.message.edit_text(text, reply_markup=kb)  # type: ignore[union-attr]
    except TelegramBadRequest:
        await callback.message.answer(text, reply_markup=kb)  # type: ignore[union-attr]

    await safe_callback_answer(callback)


@structure_router.callback_query(
    StructureGuidanceStates.modifying,
    F.data.startswith("struct_action_"),
)
async def cb_structure_action(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Handle quick action buttons in modification state.

    For now, directs users to free text option for all actions.
    Full action implementations can be added later.
    """
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return

    lang = await get_language_config(db, callback.from_user.id)

    # Extract action from callback data
    action = callback.data.replace("struct_action_", "") if callback.data else ""

    # For now, show "coming soon" and direct to free text
    action_names = {
        "add_module": "Add module",
        "remove_module": "Remove module",
        "rename": "Rename",
        "add_lesson": "Add lesson",
    }

    if action == "free_text":
        # User selected free text option — prompt for input
        text = (
            "💬 Describe what you want to change:\n\n"
            "<i>Example: Add a module about emergency procedures, remove section 2</i>"
        )
        try:
            await callback.message.edit_text(text)  # type: ignore[union-attr]
        except TelegramBadRequest:
            await callback.message.answer(text)  # type: ignore[union-attr]
    elif action == "back":
        # Go back to reviewing state
        await state.set_state(StructureGuidanceStates.reviewing)

        # Get current structure from state
        state_data = await state.get_data()
        structure_json = state_data.get("current_structure")
        job_id = state_data.get("structure_job_id", 0)
        iteration = state_data.get("structure_iteration", 0)

        if structure_json:
            from scorm_agents.architect.schema import CourseStructure

            try:
                structure = CourseStructure.from_json(structure_json)
                await show_proposed_structure(
                    callback, structure, job_id, iteration, lang
                )
            except Exception:
                # Fallback: just show message
                text = get_text("bot.structure_review_title", lang)
                try:
                    await callback.message.edit_text(text)  # type: ignore[union-attr]
                except TelegramBadRequest:
                    await callback.message.answer(text)  # type: ignore[union-attr]
        else:
            text = get_text("bot.structure_review_title", lang)
            try:
                await callback.message.edit_text(text)  # type: ignore[union-attr]
            except TelegramBadRequest:
                await callback.message.answer(text)  # type: ignore[union-attr]
    else:
        # Quick action selected — inform user to use free text for now
        action_name = action_names.get(action, action)
        text = (
            f"⚙️ <b>{action_name}</b>\n\n"
            "For now, use "
            "<b>💬 Describe change...</b>\n\n"
            "Example: "
            f"<i>{action_name.lower()}</i>"
        )
        kb = structure_modification_keyboard(lang)

        try:
            await callback.message.edit_text(text, reply_markup=kb)  # type: ignore[union-attr]
        except TelegramBadRequest:
            await callback.message.answer(text, reply_markup=kb)  # type: ignore[union-attr]

    await safe_callback_answer(callback)


@structure_router.message(
    StructureGuidanceStates.modifying,
    F.text,
)
async def on_modification_text(
    message: types.Message,
    state: FSMContext,
) -> None:
    """Handle free text modification request from user.

    Calls LLM-powered modification agent and shows updated structure.
    Enforces max 3 modification rounds per D-17.
    """
    db = message.bot.__dict__.get("_dp_db")  # type: ignore[union-attr]
    if not db:
        await message.answer("❌ Service unavailable.")
        return

    lang = await get_language_config(db, message.from_user.id)  # type: ignore[union-attr]
    from scorm_agents.config import get_settings

    settings = get_settings()

    # Get current state
    state_data = await state.get_data()
    iteration = state_data.get("structure_iteration", 0)
    job_id = state_data.get("structure_job_id")
    current_structure_json = state_data.get("current_structure")

    if not current_structure_json or not job_id:
        await message.answer(
            "❌ Error: course structure not found. Start again: /start"
        )
        await state.clear()
        return

    # Check iteration limit per D-17
    if iteration >= _MAX_MODIFICATION_ROUNDS:
        await message.answer(
            "⚠️ Modification limit reached (3 rounds). The structure will be approved automatically."
        )
        # Auto-approve and proceed
        await update_job_proposed_structure(db, int(job_id), structure_approved=True)
        await state.clear()
        await message.answer(get_text("bot.structure_approved", lang))
        return

    # Get modification request text
    modification_request = message.text or ""  # type: ignore[union-attr]

    # Parse current structure
    from scorm_agents.architect.schema import CourseStructure

    try:
        current_structure = CourseStructure.from_json(current_structure_json)
    except Exception as e:
        logger.exception("Failed to parse current structure: %s", e)
        await message.answer(get_text("bot.structure_modification_failed", lang))
        return

    # Show processing message
    processing_msg = await message.answer(
        "🤖 Processing changes..."
    )

    # Call modification agent
    try:
        modified_structure = await modify_structure(
            settings, current_structure, modification_request
        )

        # Increment iteration counter
        new_iteration = iteration + 1

        # Store modified structure
        modified_json = modified_structure.to_json()
        await state.update_data(
            current_structure=modified_json,
            structure_iteration=new_iteration,
        )
        await update_job_proposed_structure(
            db,
            int(job_id),
            proposed_structure=modified_json,
            structure_iteration=new_iteration,
        )

        # Delete processing message
        await processing_msg.delete()

        # Transition back to reviewing state
        await state.set_state(StructureGuidanceStates.reviewing)

        # Show updated structure
        await show_proposed_structure(
            message, modified_structure, int(job_id), new_iteration, lang
        )

    except Exception as e:
        logger.exception("Structure modification failed: %s", e)
        await processing_msg.delete()
        await message.answer(get_text("bot.structure_modification_failed", lang))


@structure_router.callback_query(
    StructureGuidanceStates.reviewing,
    F.data == "struct_cancel",
)
async def cb_cancel_structure(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Handle cancel button — abort course creation and return to main menu."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return

    lang = await get_language_config(db, callback.from_user.id)

    # Get job_id from state and clean up if exists
    state_data = await state.get_data()
    job_id = state_data.get("structure_job_id")

    # TODO: Delete proposed structure from DB if needed

    # Clear FSM state
    await state.clear()

    # Show cancellation message
    text = get_text("bot.structure_cancelled", lang)
    try:
        await callback.message.edit_text(text)  # type: ignore[union-attr]
    except TelegramBadRequest:
        await callback.message.answer(text)  # type: ignore[union-attr]

    # Return to main menu
    await callback.message.answer(  # type: ignore[union-attr]
        get_text("bot.completed", lang),
        reply_markup=main_menu_keyboard(),
    )

    await safe_callback_answer(callback)


# ── Interactive Module View Handlers ─────────────────────────────────


@structure_router.callback_query(
    StructureGuidanceStates.reviewing,
    F.data == "struct_view_modules",
)
async def cb_view_modules(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Handle 'View details' button — show modules overview."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return

    lang = await get_language_config(db, callback.from_user.id)

    # Get current structure from state
    state_data = await state.get_data()
    structure_json = state_data.get("current_structure")
    job_id = state_data.get("structure_job_id", 0)

    if not structure_json:
        await safe_callback_answer(callback)
        return

    from scorm_agents.architect.schema import CourseStructure

    try:
        structure = CourseStructure.from_json(structure_json)
    except Exception:
        await safe_callback_answer(callback)
        return

    # Build modules overview text
    num_modules = len(structure.modules) if hasattr(structure, "modules") else 0
    num_lessons = sum(
        len(m.lessons) if hasattr(m, "lessons") else 0
        for m in (structure.modules if hasattr(structure, "modules") else [])
    )

    terms = {
        "en": ("module" if num_modules == 1 else "modules", "lesson" if num_lessons == 1 else "lessons"),
        "ru": ("модуль" if num_modules == 1 else "модулей", "урок" if num_lessons == 1 else "уроков"),
        "kk": ("модуль", "сабақ"),
    }.get(lang, ("module" if num_modules == 1 else "modules", "lesson" if num_lessons == 1 else "lessons"))
    module_word, lesson_word = terms
    choose_text = {
        "en": "Choose a module to view details:",
        "ru": "Выберите модуль для просмотра деталей:",
        "kk": "Толық мәлімет көру үшін модульді таңдаңыз:",
    }.get(lang, "Choose a module to view details:")

    text = (
        f"📋 <b>{structure.title}</b>\n\n"
        f"📊 {num_modules} {module_word}, {num_lessons} {lesson_word}\n\n"
        f"{choose_text}"
    )

    kb = structure_modules_overview_keyboard(lang, structure.modules, job_id)

    try:
        await callback.message.edit_text(text, reply_markup=kb)  # type: ignore[union-attr]
    except TelegramBadRequest:
        await callback.message.answer(text, reply_markup=kb)  # type: ignore[union-attr]

    await safe_callback_answer(callback)


@structure_router.callback_query(
    StructureGuidanceStates.reviewing,
    F.data.startswith("struct_module_"),
)
async def cb_view_module_detail(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Handle module button click — show detailed module info with lessons."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return

    lang = await get_language_config(db, callback.from_user.id)

    # Parse callback data: struct_module_{job_id}_{module_idx}
    parts = callback.data.split("_") if callback.data else []
    if len(parts) < 4:
        await safe_callback_answer(callback)
        return

    try:
        module_idx = int(parts[-1])  # 1-based index
    except ValueError:
        await safe_callback_answer(callback)
        return

    # Get structure from state
    state_data = await state.get_data()
    structure_json = state_data.get("current_structure")
    job_id = state_data.get("structure_job_id", 0)

    if not structure_json:
        await safe_callback_answer(callback)
        return

    from scorm_agents.architect.schema import CourseStructure

    try:
        structure = CourseStructure.from_json(structure_json)
    except Exception:
        await safe_callback_answer(callback)
        return

    # Get module by index
    if not structure.modules or module_idx < 1 or module_idx > len(structure.modules):
        await safe_callback_answer(callback)
        return

    module = structure.modules[module_idx - 1]

    # Build detailed module text
    lesson_word = {
        "en": "lesson" if len(module.lessons) == 1 else "lessons",
        "ru": "урок" if len(module.lessons) == 1 else "уроков",
        "kk": "сабақ",
    }.get(lang, "lesson" if len(module.lessons) == 1 else "lessons")
    module_label = {"en": "Module", "ru": "Модуль", "kk": "Модуль"}.get(lang, "Module")
    text_parts = [
        f"📚 <b>{module_label} {module_idx}: {module.title}</b>",
        "",
        f"📊 {len(module.lessons)} {lesson_word}",
        "",
    ]

    # Add lessons with objectives
    if module.lessons:
        lessons_label = {"en": "Lessons:", "ru": "Уроки:", "kk": "Сабақтар:"}.get(lang, "Lessons:")
        text_parts.append(f"<b>{lessons_label}</b>")
        for lesson_idx, lesson in enumerate(module.lessons, 1):
            text_parts.append(f"\n{lesson_idx}. <b>{lesson.title}</b>")
            if lesson.objectives:
                obj_word = {"en": "Objectives:", "ru": "Цели:", "kk": "Мақсаттары:"}.get(lang, "Objectives:")
                text_parts.append(f"   <i>{obj_word}</i>")
                for obj in lesson.objectives:
                    text_parts.append(f"   • {obj.text}")
            if lesson.description:
                text_parts.append(
                    f"   <i>{lesson.description[:100]}{'...' if len(lesson.description) > 100 else ''}</i>"
                )

    text = "\n".join(text_parts)

    # Truncate if too long for Telegram (max 4096)
    if len(text) > 4000:
        text = text[:3997] + "..."

    kb = module_detail_keyboard(lang, job_id, module_idx)

    try:
        await callback.message.edit_text(text, reply_markup=kb)  # type: ignore[union-attr]
    except TelegramBadRequest:
        await callback.message.answer(text, reply_markup=kb)  # type: ignore[union-attr]

    await safe_callback_answer(callback)


@structure_router.callback_query(
    StructureGuidanceStates.reviewing,
    F.data == "struct_back_to_summary",
)
async def cb_back_to_summary(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Handle back button from modules view — return to compact summary."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return

    lang = await get_language_config(db, callback.from_user.id)

    # Get current structure from state
    state_data = await state.get_data()
    structure_json = state_data.get("current_structure")
    job_id = state_data.get("structure_job_id", 0)
    iteration = state_data.get("structure_iteration", 0)

    if not structure_json:
        await safe_callback_answer(callback)
        return

    from scorm_agents.architect.schema import CourseStructure

    try:
        structure = CourseStructure.from_json(structure_json)
    except Exception:
        await safe_callback_answer(callback)
        return

    # Re-show the compact summary
    await show_proposed_structure(callback, structure, job_id, iteration, lang)
    await safe_callback_answer(callback)


# Import needed for the entry point decorator (must be at bottom to avoid circular import)
# NOTE: This import is handled in upload.py where cb_sections_with_guidance is registered
# to avoid circular dependency between structure.py and upload.py
