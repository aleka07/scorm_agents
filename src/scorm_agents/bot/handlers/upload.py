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
    get_free_runs_used,
    get_pending_uploads,
    get_queued_jobs_count,
    get_user,
)
from scorm_agents.bot.keyboards import main_menu_keyboard
from scorm_agents.bot.states import UploadStates
from scorm_agents.bot.utils import safe_callback_answer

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
        rows.append([
            types.InlineKeyboardButton(
                text="✅ Готово — создать курс",
                callback_data="upload_done",
            ),
        ])

    if file_count < _MAX_FILES:
        rows.append([
            types.InlineKeyboardButton(
                text="📎 Добавить ещё файл",
                callback_data="upload_more",
            ),
        ])

    if file_count > 0:
        rows.append([
            types.InlineKeyboardButton(
                text="🗑 Удалить файл",
                callback_data="upload_delete",
            ),
        ])

    rows.append([
        types.InlineKeyboardButton(
            text="🏠 Меню",
            callback_data="upload_cancel",
        ),
    ])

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
                    limit_text, reply_markup=main_menu_keyboard(),
                )
            except TelegramBadRequest as e:
                if "message is not modified" not in str(e):
                    await callback.message.answer(  # type: ignore[union-attr]
                        limit_text, reply_markup=main_menu_keyboard(),
                    )
            except Exception:
                await callback.message.answer(  # type: ignore[union-attr]
                    limit_text, reply_markup=main_menu_keyboard(),
                )
            await safe_callback_answer(callback)
            return

    # ── Concurrency guard — block if job already active ─────────
    from scorm_agents.bot.db import get_user_active_jobs

    active_jobs = await get_user_active_jobs(db, callback.from_user.id)
    if active_jobs:
        busy_text = (
            "⏳ <b>Курс уже генерируется</b>\n\n"
            "Дождитесь завершения текущей генерации, "
            "прежде чем создавать новый курс."
        )
        close_kb = types.InlineKeyboardMarkup(
            inline_keyboard=[
                [types.InlineKeyboardButton(text="❌ Закрыть", callback_data="close_menu")],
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
        await message.answer(
            "⚠️ Не удалось загрузить файл. Попробуйте ещё раз."
        )
        return

    # Persist to DB
    await add_pending_upload(db, message.from_user.id, doc.file_name, dest_path)  # type: ignore[union-attr]

    # Show updated file list
    uploads = await get_pending_uploads(db, message.from_user.id)  # type: ignore[union-attr]
    text = _build_file_list_text(uploads)
    await message.answer(text, reply_markup=_upload_keyboard(len(uploads)))


# ── Upload done ──────────────────────────────────────────────────────


@upload_router.callback_query(
    UploadStates.collecting,
    F.data == "upload_done",
)
async def cb_upload_done(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Finalize upload — create job and enqueue."""
    db = callback.bot.__dict__.get("_dp_db")
    queue = callback.bot.__dict__.get("_dp_queue")
    if not db or not queue:
        try:
            await callback.message.edit_text(  # type: ignore[union-attr]
                "❌ Ошибка: сервис очереди недоступен.",
                reply_markup=main_menu_keyboard(),
            )
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer("❌ Ошибка: сервис очереди недоступен.")  # type: ignore[union-attr]
        except Exception:
            await callback.message.answer("❌ Ошибка: сервис очереди недоступен.")  # type: ignore[union-attr]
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

    # Create job using the stable per-user upload dir
    upload_dir = _get_upload_dir(callback.from_user.id)

    # ── Clean upload dir: remove anything NOT in pending_uploads ──────
    # Prevents stale files/subdirs from previous sessions being processed.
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
    job = await create_job(db, user.id, upload_dir, title=title)

    # Clear pending uploads from DB (files stay on disk for the pipeline)
    await clear_pending_uploads(db, user.id)

    # Enqueue
    queue_size = await queue.enqueue(job.id)
    pending = await get_queued_jobs_count(db)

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
        await callback.message.edit_text(enqueue_text)  # type: ignore[union-attr]
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(enqueue_text)  # type: ignore[union-attr]
    except Exception:
        await callback.message.answer(enqueue_text)  # type: ignore[union-attr]
    await state.clear()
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
        rows.append([
            types.InlineKeyboardButton(
                text=f"🗑 {upload.file_name}",
                callback_data=f"del_upload_{upload.id}",
            )
        ])
    rows.append([
        types.InlineKeyboardButton(text="◀️ Назад", callback_data="upload_back"),
    ])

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
            rows.append([
                types.InlineKeyboardButton(
                    text=f"🗑 {upload.file_name}",
                    callback_data=f"del_upload_{upload.id}",
                )
            ])
        rows.append([
            types.InlineKeyboardButton(text="◀️ Назад", callback_data="upload_back"),
        ])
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
async def cb_upload_cancel(
    callback: types.CallbackQuery, state: FSMContext
) -> None:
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
