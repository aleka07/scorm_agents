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
    structure_modification_keyboard,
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
        await safe_callback_answer(callback, "❌ Некорректное значение")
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

    # Store empty guidance (None) in state
    await state.update_data(user_guidance=None)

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
    """Handle free-text guidance input from user."""
    db = message.bot.__dict__.get("_dp_db")  # type: ignore[union-attr]
    queue = message.bot.__dict__.get("_dp_queue")  # type: ignore[union-attr]
    if not db or not queue:
        await message.answer("❌ Сервис недоступен.")
        return

    lang = await get_language_config(db, message.from_user.id)  # type: ignore[union-attr]

    # Validate text length
    text_content = message.text or ""  # type: ignore[union-attr]
    if len(text_content) > _MAX_GUIDANCE_LENGTH:
        await message.answer(
            f"⚠️ Текст слишком длинный ({len(text_content)} символов). "
            f"Максимум: {_MAX_GUIDANCE_LENGTH} символов.\n"
            f"Пожалуйста, сократите описание."
        )
        return

    # Store guidance in state
    await state.update_data(user_guidance=text_content)

    # Show confirmation
    confirmation = get_text("bot.guidance_received", lang)
    await message.answer(confirmation)

    # Proceed to create job
    await _create_and_enqueue_job_from_state(
        message,
        state,
        db,
        queue,
        message.from_user.id,
        message.bot,  # type: ignore[union-attr]
    )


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
        await message.answer("❌ Сервис недоступен.")
        return

    doc = message.document
    if not doc or not doc.file_name:
        await message.answer("⚠️ Не удалось получить файл. Попробуйте ещё раз.")
        return

    # Validate file extension
    ext = Path(doc.file_name).suffix.lower()
    if ext not in _GUIDANCE_ALLOWED_EXTENSIONS:
        await message.answer(
            f"❌ Формат <b>{ext}</b> не поддерживается для описания структуры.\n"
            f"Допустимые форматы: TXT, Markdown (MD), DOCX"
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
                    "⚠️ DOCX файлы пока не поддерживаются для описания структуры. "
                    "Пожалуйста, отправьте текстовое описание или TXT файл."
                )
                return
            else:
                text_content = ""
        else:
            text_content = ""
    except Exception as e:
        logger.exception("Failed to read guidance file: %s", e)
        await message.answer(
            "⚠️ Не удалось прочитать файл. Попробуйте отправить текстовое описание."
        )
        return

    # Validate text length
    if len(text_content) > _MAX_GUIDANCE_LENGTH:
        await message.answer(
            f"⚠️ Содержимое файла слишком длинное ({len(text_content)} символов). "
            f"Максимум: {_MAX_GUIDANCE_LENGTH} символов.\n"
            f"Пожалуйста, сократите описание."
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
        await message.answer("⚠️ Нет загруженных файлов. Начните сначала: /start")
        await state.clear()
        return

    # Get state data
    state_data = await state.get_data()
    user_guidance = state_data.get("user_guidance")

    # Get upload directory (reuse pattern from upload.py)
    settings = get_bot_settings()
    import os

    upload_dir = os.path.join(settings.upload_dir, str(user_id))
    os.makedirs(upload_dir, exist_ok=True)

    # Clean upload dir: remove anything NOT in pending_uploads
    tracked_paths = {u.file_path for u in uploads}
    if os.path.exists(upload_dir):
        for entry in os.listdir(upload_dir):
            full_path = os.path.join(upload_dir, entry)
            if full_path not in tracked_paths:
                try:
                    if os.path.isdir(full_path):
                        import shutil

                        shutil.rmtree(full_path)
                    else:
                        os.unlink(full_path)
                    logger.info("Cleaned stale upload: %s", full_path)
                except OSError:
                    pass

    file_names = [u.file_name for u in uploads]
    title = file_names[0].rsplit(".", 1)[0] if len(file_names) == 1 else None

    # Create job
    job = await create_job(db, user.id, upload_dir, title=title)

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

    if pending <= 1:
        pos_msg = "🚀 Ваш курс первый в очереди — начинаю генерацию!"
    else:
        pos_msg = f"📊 Позиция в очереди: <b>{pending}</b>"

    lang = await get_language_config(db, user_id)
    completed = get_text("bot.completed", lang)

    enqueue_text = (
        f"✅ <b>Задание создано</b>\n\n"
        f"📄 Файлы: {', '.join(file_names)}\n"
        f"{pos_msg}\n\n"
        f"Я сообщу, когда курс будет готов! ⏳"
    )

    try:
        await message.edit_text(enqueue_text)  # type: ignore[union-attr]
    except (TelegramBadRequest, Exception):
        await message.answer(enqueue_text)  # type: ignore[arg-type]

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
    module_word = "модулей" if lang == "ru" else "модуль"
    lesson_word = "уроков" if lang == "ru" else "сабақ"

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
    """Handle approve button — finalize structure and create job."""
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
        # Mark as approved in database
        await update_job_proposed_structure(db, int(job_id), structure_approved=True)

    # Clear FSM state
    await state.clear()

    # Show approval message
    text = get_text("bot.structure_approved", lang)
    try:
        await callback.message.edit_text(text)  # type: ignore[union-attr]
    except TelegramBadRequest:
        await callback.message.answer(text)  # type: ignore[union-attr]

    # TODO: Start course generation (deferred to 04-04)
    # For now, show main menu
    await callback.message.answer(  # type: ignore[union-attr]
        get_text("bot.completed", lang),
        reply_markup=main_menu_keyboard(),
    )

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
        "add_module": "Добавить модуль" if lang == "ru" else "Модуль қосу",
        "remove_module": "Удалить модуль" if lang == "ru" else "Модульді жою",
        "rename": "Переименовать" if lang == "ru" else "Атын өзгерту",
        "add_lesson": "Добавить урок" if lang == "ru" else "Сабақ қосу",
    }

    if action == "free_text":
        # User selected free text option — prompt for input
        text = (
            f"💬 {'Опишите, что хотите изменить:' if lang == 'ru' else 'Нені өзгерткіңіз келетінін сипаттаңыз:'}\n\n"
            f"<i>{'Например: Добавьте модуль о чрезвычайных ситуациях, удалите раздел 2' if lang == 'ru' else 'Мысалы: Төтенше жағдайлар туралы модуль қосыңыз, 2-бөлімді жойыңыз'}</i>"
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
            f"{'Пока используйте опцию' if lang == 'ru' else 'Азірше опцияны қолданыңыз'} "
            f"<b>💬 {'Описать изменение...' if lang == 'ru' else 'Өзгертіп сипаттау...'}</b>\n\n"
            f"{'Например:' if lang == 'ru' else 'Мысалы:'} "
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
        await message.answer("❌ Сервис недоступен.")
        return

    lang = await get_language_config(db, message.from_user.id)  # type: ignore[union-attr]
    settings = get_bot_settings()

    # Get current state
    state_data = await state.get_data()
    iteration = state_data.get("structure_iteration", 0)
    job_id = state_data.get("structure_job_id")
    current_structure_json = state_data.get("current_structure")

    if not current_structure_json or not job_id:
        await message.answer(
            "❌ Ошибка: структура курса не найдена. Начните сначала: /start"
        )
        await state.clear()
        return

    # Check iteration limit per D-17
    if iteration >= _MAX_MODIFICATION_ROUNDS:
        await message.answer(
            f"⚠️ {'Достигнут лимит модификаций (3 раунда). Структура будет утверждена автоматически.' if lang == 'ru' else 'Өзгерістер шегі (3 кезең) жетті. Құрылым автоматты түрде бекітіледі.'}"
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
        f"🤖 {'Обрабатываю изменения...' if lang == 'ru' else 'Өзгерістерді өңдеудемін...'}"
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


# Import needed for the entry point decorator (must be at bottom to avoid circular import)
# NOTE: This import is handled in upload.py where cb_sections_with_guidance is registered
# to avoid circular dependency between structure.py and upload.py
