"""Document upload handler — persists files in DB, supports delete UI."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from aiogram import Bot, F, Router, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext

from scorm_agents.bot.config import get_bot_settings
from scorm_agents.bot.db import (
    add_pending_upload,
    clear_pending_uploads,
    create_job,
    delete_pending_upload,
    delete_syllabus_config,
    get_free_runs_used,
    get_language_config,
    get_pending_uploads,
    get_queued_jobs_count,
    get_syllabus_config,
    get_user,
    upsert_language_config,
    upsert_syllabus_config,
)
from scorm_agents.bot.keyboards import language_selection_keyboard, main_menu_keyboard
from scorm_agents.bot.states import (
    LanguageStates,
    StructureGuidanceStates,
    SyllabusConfigStates,
    UploadStates,
)
from scorm_agents.bot.utils import safe_callback_answer
from scorm_agents.translations import get_text

logger = logging.getLogger(__name__)

upload_router = Router(name="upload")

_ALLOWED_EXTENSIONS = {".pdf", ".docx", ".pptx"}
_MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB (Telegram limit)
_MAX_FILES = 10


# ── Helpers ──────────────────────────────────────────────────────────


def _upload_keyboard(file_count: int) -> types.InlineKeyboardMarkup:
    """Inline keyboard for upload flow, adapts to current file count."""
    rows: list[list[types.InlineKeyboardButton]] = []

    if file_count > 0:
        rows.append(
            [
                types.InlineKeyboardButton(
                    text="✅ Готово — создать курс",
                    callback_data="upload_done",
                ),
            ]
        )

    if file_count < _MAX_FILES:
        rows.append(
            [
                types.InlineKeyboardButton(
                    text="📎 Добавить ещё файл",
                    callback_data="upload_more",
                ),
            ]
        )

    if file_count > 0:
        rows.append(
            [
                types.InlineKeyboardButton(
                    text="🗑 Удалить файл",
                    callback_data="upload_delete",
                ),
            ]
        )

    rows.append(
        [
            types.InlineKeyboardButton(
                text="🏠 Меню",
                callback_data="upload_cancel",
            ),
        ]
    )

    return types.InlineKeyboardMarkup(inline_keyboard=rows)


def _build_file_list_text(uploads: list) -> str:
    """Format the uploaded file list for display."""
    if not uploads:
        return (
            "📄 <b>Загрузите документы</b>\n\n"
            "Отправьте файлы (PDF, DOCX или PPTX) в чат.\n"
            "Когда закончите, нажмите «Готово»."
        )
    lines = ["📄 <b>Загруженные файлы:</b>\n"]
    for i, upload in enumerate(uploads, 1):
        lines.append(f"{i}. {upload.file_name}")
    lines.append("\nОтправьте ещё файлы или выберите действие:")
    return "\n".join(lines)


def _get_upload_dir(user_id: int) -> str:
    """Return stable per-user upload directory."""
    settings = get_bot_settings()
    upload_dir = os.path.join(settings.upload_dir, str(user_id))
    os.makedirs(upload_dir, exist_ok=True)
    return upload_dir


async def _show_upload_view(
    target: types.Message,
    uploads: list,
    *,
    edit: bool = True,
) -> None:
    """Show the current upload view (file list + keyboard)."""
    text = _build_file_list_text(uploads)
    kb = _upload_keyboard(len(uploads))
    if edit:
        try:
            await target.edit_text(text, reply_markup=kb)
            return
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                pass
            else:
                return
        except Exception:
            pass
    await target.answer(text, reply_markup=kb)


# ── Start upload ─────────────────────────────────────────────────────


@upload_router.callback_query(F.data == "create_course")
async def cb_start_upload(callback: types.CallbackQuery, state: FSMContext) -> None:
    """Start the upload flow when user taps '📚 Создать курс'."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return

    # ── Free-tier gating (admins bypass) ─────────────────────────────
    from scorm_agents.bot.handlers.admin import _get_admin_ids

    is_admin = callback.from_user.id in _get_admin_ids()
    if not is_admin:
        settings = get_bot_settings()
        free_runs_used = await get_free_runs_used(db, callback.from_user.id)
        if free_runs_used >= settings.max_free_runs:
            limit_text = (
                "🔒 <b>Лимит бесплатных курсов исчерпан</b>\n\n"
                f"Вы использовали {free_runs_used} из {settings.max_free_runs} "
                "бесплатных генераций.\n\n"
                "Для создания дополнительных курсов свяжитесь с нами:\n"
                "📱 Telegram: @alikhan_amirkhan\n\n"
                "Мы поможем подобрать подходящий тариф! 🤝"
            )
            try:
                await callback.message.edit_text(  # type: ignore[union-attr]
                    limit_text,
                    reply_markup=main_menu_keyboard(),
                )
            except TelegramBadRequest as e:
                if "message is not modified" not in str(e):
                    await callback.message.answer(  # type: ignore[union-attr]
                        limit_text,
                        reply_markup=main_menu_keyboard(),
                    )
            except Exception:
                await callback.message.answer(  # type: ignore[union-attr]
                    limit_text,
                    reply_markup=main_menu_keyboard(),
                )
            await safe_callback_answer(callback)
            return

    # ── Concurrency guard — block if job already active ─────────
    from scorm_agents.bot.db import cleanup_stale_jobs, get_user_active_jobs

    # Auto-cleanup stale jobs that may have been left by crashed pipelines
    cleaned = await cleanup_stale_jobs(db, max_age_hours=2.0)
    if cleaned:
        logger.info("Auto-cleaned %d stale jobs for user %d", cleaned, callback.from_user.id)

    active_jobs = await get_user_active_jobs(db, callback.from_user.id)
    if active_jobs:
        busy_text = (
            "⏳ <b>Курс уже генерируется</b>\n\n"
            "Дождитесь завершения текущей генерации, "
            "прежде чем создавать новый курс."
        )
        close_kb = types.InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    types.InlineKeyboardButton(
                        text="❌ Закрыть", callback_data="close_menu"
                    )
                ],
            ]
        )
        try:
            await callback.message.edit_text(busy_text, reply_markup=close_kb)  # type: ignore[union-attr]
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer(busy_text, reply_markup=close_kb)  # type: ignore[union-attr]
        except Exception:
            await callback.message.answer(busy_text, reply_markup=close_kb)  # type: ignore[union-attr]
        await safe_callback_answer(callback)
        return

    # Check for existing pending uploads (user returning to upload)
    uploads = await get_pending_uploads(db, callback.from_user.id)
    await state.set_state(UploadStates.collecting)

    await _show_upload_view(callback.message, uploads, edit=True)  # type: ignore[arg-type]
    await safe_callback_answer(callback)


# ── Document upload ──────────────────────────────────────────────────


@upload_router.message(
    UploadStates.collecting,
    F.content_type == types.ContentType.DOCUMENT,
)
async def on_document(
    message: types.Message,
    state: FSMContext,
    bot: Bot,
) -> None:
    """Handle incoming document during upload collection."""
    doc = message.document
    if not doc or not doc.file_name:
        await message.answer("⚠️ Не удалось получить файл. Попробуйте ещё раз.")
        return

    # Validate extension
    ext = Path(doc.file_name).suffix.lower()
    if ext not in _ALLOWED_EXTENSIONS:
        await message.answer(
            f"❌ Формат <b>{ext}</b> не поддерживается.\n"
            f"Допустимые форматы: PDF, DOCX, PPTX"
        )
        return

    # Validate file size
    if doc.file_size and doc.file_size > _MAX_FILE_SIZE:
        await message.answer(
            f"❌ Файл слишком большой ({doc.file_size / 1024 / 1024:.1f} МБ).\n"
            f"Максимальный размер: 20 МБ"
        )
        return

    db = bot.__dict__.get("_dp_db")
    if not db:
        await message.answer("❌ Сервис недоступен.")
        return

    # Check upload limit
    uploads = await get_pending_uploads(db, message.from_user.id)  # type: ignore[union-attr]
    if len(uploads) >= _MAX_FILES:
        await message.answer(
            f"⚠️ Максимум {_MAX_FILES} файлов на один курс. Нажмите «Готово».",
            reply_markup=_upload_keyboard(len(uploads)),
        )
        return

    # Download file to stable per-user directory
    upload_dir = _get_upload_dir(message.from_user.id)  # type: ignore[union-attr]
    dest_path = os.path.join(upload_dir, doc.file_name)
    try:
        await bot.download(doc, destination=dest_path)
    except Exception:
        logger.exception("Failed to download file %s", doc.file_name)
        await message.answer("⚠️ Не удалось загрузить файл. Попробуйте ещё раз.")
        return

    # Persist to DB
    await add_pending_upload(db, message.from_user.id, doc.file_name, dest_path)  # type: ignore[union-attr]

    # Show updated file list
    uploads = await get_pending_uploads(db, message.from_user.id)  # type: ignore[union-attr]
    text = _build_file_list_text(uploads)
    await message.answer(text, reply_markup=_upload_keyboard(len(uploads)))


# ── Syllabus config keyboards ────────────────────────────────────────


def _hours_keyboard() -> types.InlineKeyboardMarkup:
    """Quick-pick keyboard for course duration."""
    return types.InlineKeyboardMarkup(
        inline_keyboard=[
            [
                types.InlineKeyboardButton(
                    text="1 час", callback_data="config_hours_1"
                ),
                types.InlineKeyboardButton(
                    text="2 часа", callback_data="config_hours_2"
                ),
                types.InlineKeyboardButton(
                    text="4 часа", callback_data="config_hours_4"
                ),
                types.InlineKeyboardButton(
                    text="8 часов", callback_data="config_hours_8"
                ),
            ],
            [
                types.InlineKeyboardButton(
                    text="🏠 Меню", callback_data="config_cancel"
                ),
            ],
        ]
    )


def _sections_keyboard() -> types.InlineKeyboardMarkup:
    """Quick-pick keyboard for section count."""
    return types.InlineKeyboardMarkup(
        inline_keyboard=[
            [
                types.InlineKeyboardButton(text="2", callback_data="config_sections_2"),
                types.InlineKeyboardButton(text="3", callback_data="config_sections_3"),
                types.InlineKeyboardButton(text="5", callback_data="config_sections_5"),
                types.InlineKeyboardButton(text="7", callback_data="config_sections_7"),
            ],
            [
                types.InlineKeyboardButton(
                    text="🏠 Меню",
                    callback_data="config_cancel",
                ),
            ],
        ]
    )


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


# ── Upload done → syllabus config ────────────────────────────────────


@upload_router.callback_query(
    UploadStates.collecting,
    F.data == "upload_done",
)
async def cb_upload_done(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Finalize upload — transition to syllabus config flow."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return

    uploads = await get_pending_uploads(db, callback.from_user.id)
    if not uploads:
        try:
            await callback.message.edit_text(  # type: ignore[union-attr]
                "⚠️ Вы ещё не загрузили ни одного файла.\n"
                "Отправьте PDF, DOCX или PPTX документ.",
                reply_markup=_upload_keyboard(0),
            )
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer(  # type: ignore[union-attr]
                    "⚠️ Вы ещё не загрузили ни одного файла.\n"
                    "Отправьте PDF, DOCX или PPTX документ.",
                )
        except Exception:
            await callback.message.answer(  # type: ignore[union-attr]
                "⚠️ Вы ещё не загрузили ни одного файла.\n"
                "Отправьте PDF, DOCX или PPTX документ.",
            )
        await safe_callback_answer(callback)
        return

    user = await get_user(db, callback.from_user.id)
    if not user:
        try:
            await callback.message.edit_text(  # type: ignore[union-attr]
                "⚠️ Сначала зарегистрируйтесь: /start",
                reply_markup=main_menu_keyboard(),
            )
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer(  # type: ignore[union-attr]
                    "⚠️ Сначала зарегистрируйтесь: /start"
                )
        except Exception:
            await callback.message.answer(  # type: ignore[union-attr]
                "⚠️ Сначала зарегистрируйтесь: /start"
            )
        await safe_callback_answer(callback)
        return

    # Save default language config
    await upsert_language_config(db, user.id, "ru")
    # Only initialize syllabus config if user has no saved config (don't overwrite their choices)
    existing_config = await get_syllabus_config(db, user.id)
    if not existing_config:
        await upsert_syllabus_config(db, user.id, 2.0, 3)

    # Transition to language selection (before syllabus config)
    await state.set_state(LanguageStates.selecting)

    # Show language selection prompt
    lang_text = get_text("bot.language_prompt", "ru")
    lang_kb = language_selection_keyboard()

    try:
        await callback.message.edit_text(  # type: ignore[union-attr]
            lang_text,
            reply_markup=lang_kb,
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(  # type: ignore[union-attr]
                lang_text,
                reply_markup=lang_kb,
            )
    except Exception:
        await callback.message.answer(  # type: ignore[union-attr]
            lang_text,
            reply_markup=lang_kb,
        )
    await safe_callback_answer(callback)


# ── Config hours handlers ────────────────────────────────────────────


async def _handle_hours_selected(
    target_msg: types.Message,
    state: FSMContext,
    db: object,
    user_id: int,
    hours: float,
) -> None:
    """Shared logic for hours selection (button or text)."""
    # Update config
    config = await get_syllabus_config(db, user_id)  # type: ignore[arg-type]
    num_sections = config.num_sections if config else 3
    await upsert_syllabus_config(db, user_id, hours, num_sections)  # type: ignore[arg-type]

    # Transition to asking_sections
    await state.set_state(SyllabusConfigStates.asking_sections)

    sections_text = (
        f"✅ Длительность: {hours:g} ч.\n\n"
        "Сколько разделов (модулей) в курсе?\n\n"
        "Отправьте число или нажмите кнопку:"
    )
    try:
        await target_msg.edit_text(sections_text, reply_markup=_sections_keyboard())
    except (TelegramBadRequest, Exception):
        await target_msg.answer(sections_text, reply_markup=_sections_keyboard())


@upload_router.callback_query(
    SyllabusConfigStates.asking_hours,
    F.data.startswith("config_hours_"),
)
async def cb_config_hours(callback: types.CallbackQuery, state: FSMContext) -> None:
    """Handle hours quick-pick button."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return

    try:
        hours = float(callback.data.split("config_hours_")[1])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await safe_callback_answer(callback, "❌ Некорректное значение")
        return

    await _handle_hours_selected(
        callback.message,
        state,
        db,
        callback.from_user.id,
        hours,  # type: ignore[arg-type]
    )
    await safe_callback_answer(callback)


@upload_router.message(SyllabusConfigStates.asking_hours)
async def on_config_hours_text(message: types.Message, state: FSMContext) -> None:
    """Handle free-text numeric input for hours."""
    db = message.bot.__dict__.get("_dp_db")  # type: ignore[union-attr]
    if not db:
        await message.answer("❌ Сервис недоступен.")
        return

    try:
        hours = float(message.text.strip())  # type: ignore[union-attr]
        if hours <= 0:
            raise ValueError
    except (ValueError, TypeError):
        await message.answer(
            "⚠️ Введите положительное число (например: 2, 4, 8).",
            reply_markup=_hours_keyboard(),
        )
        return

    await _handle_hours_selected(
        message,
        state,
        db,
        message.from_user.id,
        hours,  # type: ignore[union-attr]
    )


# ── Config sections handlers ─────────────────────────────────────────


async def _handle_sections_selected(
    callback_or_message: types.CallbackQuery | types.Message,
    state: FSMContext,
    db: object,
    user_id: int,
    num_sections: int,
    queue: object,
) -> None:
    """Shared logic for sections selection — finalize and create job."""
    # Update config
    config = await get_syllabus_config(db, user_id)  # type: ignore[arg-type]
    course_hours = config.course_hours if config else 2.0
    await upsert_syllabus_config(db, user_id, course_hours, num_sections)  # type: ignore[arg-type]

    # Now create and enqueue the job
    # Determine the message target
    if isinstance(callback_or_message, types.CallbackQuery):
        msg = callback_or_message.message
        bot = callback_or_message.bot
    else:
        msg = callback_or_message
        bot = callback_or_message.bot

    await _create_and_enqueue_job(msg, state, db, queue, user_id, bot)  # type: ignore[arg-type]


async def _create_and_enqueue_job(
    message: types.Message,
    state: FSMContext,
    db: object,
    queue: object,
    user_id: int,
    bot: Bot,
) -> None:
    """Create job from pending uploads and enqueue for processing."""
    uploads = await get_pending_uploads(db, user_id)  # type: ignore[arg-type]
    user = await get_user(db, user_id)  # type: ignore[arg-type]
    if not uploads or not user:
        return

    # Create job using the stable per-user upload dir
    upload_dir = _get_upload_dir(user_id)

    # ── Clean upload dir: remove anything NOT in pending_uploads ──────
    tracked_paths = {u.file_path for u in uploads}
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
    job = await create_job(db, user.id, upload_dir, title=title)  # type: ignore[arg-type]

    # Clear pending uploads from DB (files stay on disk for the pipeline)
    await clear_pending_uploads(db, user.id)  # type: ignore[arg-type]

    # Enqueue
    await queue.enqueue(job.id)  # type: ignore[union-attr]
    pending = await get_queued_jobs_count(db)  # type: ignore[arg-type]

    if pending <= 1:
        pos_msg = "🚀 Ваш курс первый в очереди — начинаю генерацию!"
    else:
        pos_msg = f"📊 Позиция в очереди: <b>{pending}</b>"

    enqueue_text = (
        f"✅ <b>Задание создано</b>\n\n"
        f"📄 Файлы: {', '.join(file_names)}\n"
        f"{pos_msg}\n\n"
        f"Я сообщу, когда курс будет готов! ⏳"
    )
    try:
        result_msg = await message.edit_text(enqueue_text)  # type: ignore[union-attr]
    except (TelegramBadRequest, Exception):
        result_msg = await message.answer(enqueue_text)  # type: ignore[union-attr]

    # Save setup message_id so pipeline_runner can reuse this message for progress
    if result_msg and hasattr(result_msg, "message_id"):
        from scorm_agents.bot.db import update_job_setup_message_id
        await update_job_setup_message_id(db, job.id, result_msg.message_id)  # type: ignore[arg-type]

    await state.clear()


@upload_router.callback_query(
    SyllabusConfigStates.asking_sections,
    F.data.startswith("config_sections_"),
)
async def cb_config_sections(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Handle sections selection and redirect to guidance collection flow.

    Per D-04: Structure guidance is OPTIONAL step after syllabus config.
    This redirects to guidance collection instead of immediately creating job.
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

    # Store num_sections in FSM state for later use (per Task 4)
    await state.update_data(num_sections=num_sections)

    # Store syllabus config in DB
    config = await get_syllabus_config(db, callback.from_user.id)
    course_hours = config.course_hours if config else 2.0
    await upsert_syllabus_config(db, callback.from_user.id, course_hours, num_sections)

    # Get language for translations
    lang = await get_language_config(db, callback.from_user.id)

    # Set state to StructureGuidanceStates.collecting (per D-04, D-21)
    await state.set_state(StructureGuidanceStates.collecting)

    # Show guidance prompt with Yes/No keyboard (per D-05)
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


@upload_router.message(SyllabusConfigStates.asking_sections)
async def on_config_sections_text(message: types.Message, state: FSMContext) -> None:
    """Handle free-text numeric input for sections."""
    db = message.bot.__dict__.get("_dp_db")  # type: ignore[union-attr]
    queue = message.bot.__dict__.get("_dp_queue")  # type: ignore[union-attr]
    if not db or not queue:
        await message.answer("❌ Сервис недоступен.")
        return

    try:
        num_sections = int(message.text.strip())  # type: ignore[union-attr]
        if num_sections < 1:
            raise ValueError
    except (ValueError, TypeError):
        await message.answer(
            "⚠️ Введите целое положительное число (например: 3, 5, 7).",
            reply_markup=_sections_keyboard(),
        )
        return

    await _handle_sections_selected(
        message,
        state,
        db,
        message.from_user.id,
        num_sections,
        queue,  # type: ignore[union-attr]
    )


# ── Config cancel → main menu ────────────────────────────────────────


@upload_router.callback_query(
    SyllabusConfigStates.asking_hours,
    F.data == "config_cancel",
)
@upload_router.callback_query(
    SyllabusConfigStates.asking_sections,
    F.data == "config_cancel",
)
async def cb_config_cancel(callback: types.CallbackQuery, state: FSMContext) -> None:
    """Return to main menu from config flow — preserve config in DB."""
    await state.clear()
    try:
        await callback.message.edit_text(  # type: ignore[union-attr]
            "📋 <b>Главное меню</b>",
            reply_markup=main_menu_keyboard(),
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(  # type: ignore[union-attr]
                "📋 <b>Главное меню</b>",
                reply_markup=main_menu_keyboard(),
            )
    except Exception:
        await callback.message.answer(  # type: ignore[union-attr]
            "📋 <b>Главное меню</b>",
            reply_markup=main_menu_keyboard(),
        )
    await safe_callback_answer(callback)


# ── Upload more ──────────────────────────────────────────────────────


@upload_router.callback_query(
    UploadStates.collecting,
    F.data == "upload_more",
)
async def cb_upload_more(callback: types.CallbackQuery) -> None:
    """Acknowledge 'add more files' button — user just continues sending docs."""
    await safe_callback_answer(callback, "📎 Отправьте следующий файл")


# ── Delete flow ──────────────────────────────────────────────────────


@upload_router.callback_query(
    UploadStates.collecting,
    F.data == "upload_delete",
)
async def cb_upload_delete(callback: types.CallbackQuery) -> None:
    """Show file picker for deletion."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return

    uploads = await get_pending_uploads(db, callback.from_user.id)
    if not uploads:
        await safe_callback_answer(callback, "Нет файлов для удаления")
        return

    rows: list[list[types.InlineKeyboardButton]] = []
    for upload in uploads:
        rows.append(
            [
                types.InlineKeyboardButton(
                    text=f"🗑 {upload.file_name}",
                    callback_data=f"del_upload_{upload.id}",
                )
            ]
        )
    rows.append(
        [
            types.InlineKeyboardButton(text="◀️ Назад", callback_data="upload_back"),
        ]
    )

    text = "Выберите файл для удаления:"
    kb = types.InlineKeyboardMarkup(inline_keyboard=rows)
    try:
        await callback.message.edit_text(text, reply_markup=kb)  # type: ignore[union-attr]
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(text, reply_markup=kb)  # type: ignore[union-attr]
    except Exception:
        await callback.message.answer(text, reply_markup=kb)  # type: ignore[union-attr]
    await safe_callback_answer(callback)


@upload_router.callback_query(
    UploadStates.collecting,
    F.data.startswith("del_upload_"),
)
async def cb_delete_file(callback: types.CallbackQuery) -> None:
    """Delete a specific uploaded file."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return

    try:
        upload_id = int(callback.data.split("del_upload_")[1])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await safe_callback_answer(callback, "❌ Некорректный запрос")
        return

    # Get the upload to find file path before deletion
    uploads_before = await get_pending_uploads(db, callback.from_user.id)
    file_to_delete = next((u for u in uploads_before if u.id == upload_id), None)

    deleted = await delete_pending_upload(db, upload_id, callback.from_user.id)
    if deleted and file_to_delete:
        # Remove physical file
        try:
            os.unlink(file_to_delete.file_path)
        except OSError:
            pass  # already deleted

    # Get updated list
    uploads = await get_pending_uploads(db, callback.from_user.id)

    if uploads:
        # Show delete picker again with remaining files
        rows: list[list[types.InlineKeyboardButton]] = []
        for upload in uploads:
            rows.append(
                [
                    types.InlineKeyboardButton(
                        text=f"🗑 {upload.file_name}",
                        callback_data=f"del_upload_{upload.id}",
                    )
                ]
            )
        rows.append(
            [
                types.InlineKeyboardButton(text="◀️ Назад", callback_data="upload_back"),
            ]
        )
        text = f"✅ Файл удалён.\n\nВыберите файл для удаления:"
        kb = types.InlineKeyboardMarkup(inline_keyboard=rows)
    else:
        # No files left — return to upload prompt
        text = _build_file_list_text([])
        kb = _upload_keyboard(0)

    try:
        await callback.message.edit_text(text, reply_markup=kb)  # type: ignore[union-attr]
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(text, reply_markup=kb)  # type: ignore[union-attr]
    except Exception:
        await callback.message.answer(text, reply_markup=kb)  # type: ignore[union-attr]
    await safe_callback_answer(callback)


@upload_router.callback_query(
    UploadStates.collecting,
    F.data == "upload_back",
)
async def cb_upload_back(callback: types.CallbackQuery) -> None:
    """Return to main upload view with file list."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return

    uploads = await get_pending_uploads(db, callback.from_user.id)
    await _show_upload_view(callback.message, uploads, edit=True)  # type: ignore[arg-type]
    await safe_callback_answer(callback)


@upload_router.callback_query(
    UploadStates.collecting,
    F.data == "upload_cancel",
)
async def cb_upload_cancel(callback: types.CallbackQuery, state: FSMContext) -> None:
    """Return to main menu — keep pending files for later."""
    await state.clear()
    try:
        await callback.message.edit_text(  # type: ignore[union-attr]
            "📋 <b>Главное меню</b>",
            reply_markup=main_menu_keyboard(),
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(  # type: ignore[union-attr]
                "📋 <b>Главное меню</b>",
                reply_markup=main_menu_keyboard(),
            )
    except Exception:
        await callback.message.answer(  # type: ignore[union-attr]
            "📋 <b>Главное меню</b>",
            reply_markup=main_menu_keyboard(),
        )
    await safe_callback_answer(callback)


# ── Catch-all for non-document messages during upload ────────────────


@upload_router.message(UploadStates.collecting)
async def on_non_document(message: types.Message) -> None:
    """Handle non-document messages during upload collection."""
    db = message.bot.__dict__.get("_dp_db")  # type: ignore[union-attr]
    file_count = 0
    if db:
        uploads = await get_pending_uploads(db, message.from_user.id)  # type: ignore[union-attr]
        file_count = len(uploads)

    await message.answer(
        "📄 Пожалуйста, отправьте документ (PDF, DOCX или PPTX)\n"
        "или нажмите «Готово» для создания курса.",
        reply_markup=_upload_keyboard(file_count),
    )
