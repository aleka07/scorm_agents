"""Document upload handler — accepts PDF/DOCX/PPTX, accumulates multi-file uploads."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from aiogram import Bot, F, Router, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext

from scorm_agents.bot.config import get_bot_settings
from scorm_agents.bot.utils import safe_callback_answer
from scorm_agents.bot.db import (
    create_job,
    get_free_runs_used,
    get_queued_jobs_count,
    get_user,
)
from scorm_agents.bot.keyboards import main_menu_keyboard
from scorm_agents.bot.states import UploadStates

logger = logging.getLogger(__name__)

upload_router = Router(name="upload")

_ALLOWED_EXTENSIONS = {".pdf", ".docx", ".pptx"}
_MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB (Telegram limit)


def _upload_keyboard() -> types.InlineKeyboardMarkup:
    """Inline keyboard for upload flow."""
    return types.InlineKeyboardMarkup(
        inline_keyboard=[
            [
                types.InlineKeyboardButton(
                    text="✅ Готово — создать курс",
                    callback_data="upload_done",
                ),
            ],
            [
                types.InlineKeyboardButton(
                    text="📎 Добавить ещё файл",
                    callback_data="upload_more",
                ),
            ],
        ]
    )


@upload_router.callback_query(F.data == "create_course")
async def cb_start_upload(callback: types.CallbackQuery, state: FSMContext) -> None:
    """Start the upload flow when user taps '📚 Создать курс'."""
    db = callback.bot.__dict__.get("_dp_db")  # set in main.py on_startup
    if not db:
        # Fallback: get from dispatcher workflow_data
        pass

    # ── Free-tier gating (admins bypass) ────────────────────────────────────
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

    upload_text = (
        "📄 <b>Загрузите документы</b>\n\n"
        "Отправьте файлы (PDF, DOCX или PPTX) в чат.\n"
        "Когда закончите, нажмите «Готово»."
    )
    try:
        await callback.message.edit_text(  # type: ignore[union-attr]
            upload_text, reply_markup=_upload_keyboard(),
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(  # type: ignore[union-attr]
                upload_text, reply_markup=_upload_keyboard(),
            )
    except Exception:
        await callback.message.answer(  # type: ignore[union-attr]
            upload_text, reply_markup=_upload_keyboard(),
        )
    await state.set_state(UploadStates.collecting)
    await state.update_data(uploaded_files=[])
    await safe_callback_answer(callback)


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

    # Download file to temp dir
    data = await state.get_data()
    uploaded: list[str] = data.get("uploaded_files", [])

    # ── Upload file limit ─────────────────────────────────────────────
    if len(uploaded) >= 10:
        await message.answer(
            "⚠️ Максимум 10 файлов на один курс. Нажмите «Готово».",
            reply_markup=_upload_keyboard(),
        )
        return

    # Create upload directory if first file
    upload_dir = data.get("upload_dir")
    if not upload_dir:
        from scorm_agents.bot.config import get_bot_settings

        settings = get_bot_settings()
        upload_dir = os.path.join(
            settings.upload_dir,
            str(message.from_user.id),
            f"upload_{message.message_id}",
        )
        os.makedirs(upload_dir, exist_ok=True)
        await state.update_data(upload_dir=upload_dir)

    dest_path = os.path.join(upload_dir, doc.file_name)
    try:
        await bot.download(doc, destination=dest_path)
    except Exception:
        logger.exception("Failed to download file %s", doc.file_name)
        await message.answer(
            "⚠️ Не удалось загрузить файл. Попробуйте ещё раз."
        )
        return
    uploaded.append(dest_path)
    await state.update_data(uploaded_files=uploaded)

    await message.answer(
        f"✅ <b>{doc.file_name}</b> загружен ({len(uploaded)} файл(ов))\n\n"
        "Отправьте ещё файлы или нажмите «Готово».",
        reply_markup=_upload_keyboard(),
    )


@upload_router.callback_query(
    UploadStates.collecting,
    F.data == "upload_done",
)
async def cb_upload_done(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Finalize upload — create job and enqueue."""
    data = await state.get_data()
    uploaded: list[str] = data.get("uploaded_files", [])
    upload_dir: str | None = data.get("upload_dir")

    if not uploaded or not upload_dir:
        try:
            await callback.message.edit_text(  # type: ignore[union-attr]
                "⚠️ Вы ещё не загрузили ни одного файла.\n"
                "Отправьте PDF, DOCX или PPTX документ.",
                reply_markup=_upload_keyboard(),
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

    # Get DB and queue from bot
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

    # Create job
    file_names = [Path(f).name for f in uploaded]
    title = file_names[0].rsplit(".", 1)[0] if len(file_names) == 1 else None
    job = await create_job(db, user.id, upload_dir, title=title)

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
        await callback.message.edit_text(  # type: ignore[union-attr]
            enqueue_text,
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(enqueue_text)  # type: ignore[union-attr]
    except Exception:
        await callback.message.answer(enqueue_text)  # type: ignore[union-attr]
    await state.clear()
    await safe_callback_answer(callback)


@upload_router.callback_query(
    UploadStates.collecting,
    F.data == "upload_more",
)
async def cb_upload_more(callback: types.CallbackQuery) -> None:
    """Acknowledge 'add more files' button — user just continues sending docs."""
    await safe_callback_answer(callback, "📎 Отправьте следующий файл")


@upload_router.message(UploadStates.collecting)
async def on_non_document(message: types.Message) -> None:
    """Handle non-document messages during upload collection."""
    await message.answer(
        "📄 Пожалуйста, отправьте документ (PDF, DOCX или PPTX)\n"
        "или нажмите «Готово» для создания курса.",
        reply_markup=_upload_keyboard(),
    )
