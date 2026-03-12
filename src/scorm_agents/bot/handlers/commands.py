"""Core command handlers — /help, /menu + inline button callbacks."""

from __future__ import annotations

import logging
import os

from aiogram import F, Router, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command

logger = logging.getLogger(__name__)

from scorm_agents.bot.db import get_job, get_user_jobs
from scorm_agents.bot.keyboards import main_menu_keyboard
from scorm_agents.bot.utils import safe_callback_answer

commands_router = Router(name="commands")

_HELP_TEXT = (
    "ℹ️ <b>SCORM Agent Bot — Помощь</b>\n\n"
    "Этот бот помогает создавать профессиональные обучающие курсы "
    "в формате SCORM из ваших документов.\n\n"
    "<b>Как это работает:</b>\n"
    "1️⃣ Загрузите документ (PDF, DOCX, PPTX)\n"
    "2️⃣ Опишите цели обучения\n"
    "3️⃣ Получите готовый SCORM-курс с тестами\n\n"
    "<b>Бесплатный тариф:</b>\n"
    "🎁 1 бесплатное создание курса\n"
    "📞 Для дополнительных курсов свяжитесь с нами\n\n"
    "<b>Команды:</b>\n"
    "/start — Начать / регистрация\n"
    "/menu — Главное меню\n"
    "/help — Эта справка"
)

_STATUS_EMOJI = {
    "completed": "✅",
    "processing": "⏳",
    "queued": "🕐",
    "failed": "❌",
}

_STATUS_LABEL = {
    "completed": "Готов",
    "processing": "Генерация...",
    "queued": "В очереди",
    "failed": "Ошибка",
}


# ── Inline button callbacks ──────────────────────────────────────────
# NOTE: /menu and /help command handlers moved to global_commands.py
# (registered first to break out of FSM states).
# _HELP_TEXT, _STATUS_EMOJI, _STATUS_LABEL remain here — imported by global_commands.py.


@commands_router.callback_query(F.data == "my_courses")
async def cb_my_courses(callback: types.CallbackQuery) -> None:
    """Show the user's course history with download buttons for completed courses."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        try:
            await callback.message.edit_text("❌ Сервис недоступен.")  # type: ignore[union-attr]
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer("❌ Сервис недоступен.")  # type: ignore[union-attr]
        except Exception:
            await callback.message.answer("❌ Сервис недоступен.")  # type: ignore[union-attr]
        await safe_callback_answer(callback)
        return

    try:
        jobs = await get_user_jobs(db, callback.from_user.id)

        if not jobs:
            try:
                await callback.message.edit_text(  # type: ignore[union-attr]
                    "📊 <b>Мои курсы</b>\n\n"
                    "Вы ещё не создавали курсов.\n\n"
                    "Нажмите «📚 Создать курс», чтобы начать!",
                    reply_markup=main_menu_keyboard(),
                )
            except TelegramBadRequest as e:
                if "message is not modified" not in str(e):
                    await callback.message.answer(  # type: ignore[union-attr]
                        "📊 <b>Мои курсы</b>\n\n"
                        "Вы ещё не создавали курсов.\n\n"
                        "Нажмите «📚 Создать курс», чтобы начать!",
                        reply_markup=main_menu_keyboard(),
                    )
            except Exception:
                await callback.message.answer(  # type: ignore[union-attr]
                    "📊 <b>Мои курсы</b>\n\n"
                    "Вы ещё не создавали курсов.\n\n"
                    "Нажмите «📚 Создать курс», чтобы начать!",
                    reply_markup=main_menu_keyboard(),
                )
            await safe_callback_answer(callback)
            return

        # Build formatted list (max 10 recent)
        lines = ["📊 <b>Мои курсы</b>\n"]
        buttons = []
        for job in jobs[:10]:
            emoji = _STATUS_EMOJI.get(job.status, "❓")
            label = _STATUS_LABEL.get(job.status, job.status)
            title = job.title or "Без названия"
            date_str = job.created_at.strftime("%d.%m.%Y")
            lines.append(f"{emoji} <b>{title}</b> — {label} ({date_str})")

            # Add download button for completed jobs with zip_path
            if job.status == "completed" and job.zip_path:
                buttons.append([
                    types.InlineKeyboardButton(
                        text=f"📥 Скачать: {title[:30]}",
                        callback_data=f"download_{job.id}",
                    )
                ])

        # Add back-to-menu button
        buttons.append([
            types.InlineKeyboardButton(text="◀️ Меню", callback_data="back_menu"),
        ])

        keyboard = types.InlineKeyboardMarkup(inline_keyboard=buttons)
        try:
            await callback.message.edit_text(  # type: ignore[union-attr]
                "\n".join(lines),
                reply_markup=keyboard,
            )
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer(  # type: ignore[union-attr]
                    "\n".join(lines),
                    reply_markup=keyboard,
                )
        except Exception:
            await callback.message.answer(  # type: ignore[union-attr]
                "\n".join(lines),
                reply_markup=keyboard,
            )
    except Exception:
        logger.exception("Error in cb_my_courses")
        try:
            await callback.message.edit_text(  # type: ignore[union-attr]
                "❌ Ошибка загрузки курсов.",
                reply_markup=main_menu_keyboard(),
            )
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer(  # type: ignore[union-attr]
                    "❌ Ошибка загрузки курсов.",
                    reply_markup=main_menu_keyboard(),
                )
        except Exception:
            await callback.message.answer(  # type: ignore[union-attr]
                "❌ Ошибка загрузки курсов.",
                reply_markup=main_menu_keyboard(),
            )
    await safe_callback_answer(callback)


@commands_router.callback_query(F.data.startswith("download_"))
async def cb_download_course(callback: types.CallbackQuery) -> None:
    """Re-download a completed course ZIP."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        try:
            await callback.message.edit_text("❌ Сервис недоступен.")  # type: ignore[union-attr]
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer("❌ Сервис недоступен.")  # type: ignore[union-attr]
        except Exception:
            await callback.message.answer("❌ Сервис недоступен.")  # type: ignore[union-attr]
        await safe_callback_answer(callback)
        return

    try:
        job_id = int(callback.data.split("_", 1)[1])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await safe_callback_answer(callback, "❌ Некорректный запрос")
        return

    job = await get_job(db, job_id)
    if not job or job.user_id != callback.from_user.id:
        await safe_callback_answer(callback, "❌ Курс не найден")
        return

    if not job.zip_path or not os.path.exists(job.zip_path):
        try:
            await callback.message.edit_text(  # type: ignore[union-attr]
                "⚠️ Файл курса не найден.\n"
                "Возможно, он был удалён при очистке. Создайте курс заново.",
                reply_markup=main_menu_keyboard(),
            )
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer(  # type: ignore[union-attr]
                    "⚠️ Файл курса не найден.\n"
                    "Возможно, он был удалён при очистке. Создайте курс заново.",
                    reply_markup=main_menu_keyboard(),
                )
        except Exception:
            await callback.message.answer(  # type: ignore[union-attr]
                "⚠️ Файл курса не найден.\n"
                "Возможно, он был удалён при очистке. Создайте курс заново.",
                reply_markup=main_menu_keyboard(),
            )
        await safe_callback_answer(callback)
        return

    from aiogram.types import FSInputFile

    title = job.title or "course"
    zip_file = FSInputFile(job.zip_path, filename=f"{title}.zip")
    try:
        await callback.bot.send_document(  # type: ignore[union-attr]
            chat_id=callback.from_user.id,
            document=zip_file,
            caption=f"📥 <b>{title}</b>",
            parse_mode="HTML",
        )
    except Exception:
        logger.exception("Failed to send document for job %d", job_id)
        try:
            await callback.message.edit_text(  # type: ignore[union-attr]
                "⚠️ Не удалось отправить файл. Попробуйте позже.",
                reply_markup=main_menu_keyboard(),
            )
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer(  # type: ignore[union-attr]
                    "⚠️ Не удалось отправить файл. Попробуйте позже.",
                    reply_markup=main_menu_keyboard(),
                )
        except Exception:
            await callback.message.answer(  # type: ignore[union-attr]
                "⚠️ Не удалось отправить файл. Попробуйте позже.",
                reply_markup=main_menu_keyboard(),
            )
    await safe_callback_answer(callback)


@commands_router.callback_query(F.data == "back_menu")
async def cb_back_menu(callback: types.CallbackQuery) -> None:
    """Return to main menu from sub-views."""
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


@commands_router.callback_query(F.data == "help")
async def cb_help(callback: types.CallbackQuery) -> None:
    """Show help text via inline button."""
    back_kb = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="◀️ Меню", callback_data="back_menu")],
    ])
    try:
        await callback.message.edit_text(  # type: ignore[union-attr]
            _HELP_TEXT, reply_markup=back_kb,
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(  # type: ignore[union-attr]
                _HELP_TEXT, reply_markup=back_kb,
            )
    except Exception:
        await callback.message.answer(  # type: ignore[union-attr]
            _HELP_TEXT, reply_markup=back_kb,
        )
    await safe_callback_answer(callback)


@commands_router.callback_query(F.data == "close_menu")
async def cb_close_menu(callback: types.CallbackQuery) -> None:
    """Delete the menu message to declutter the chat."""
    try:
        await callback.message.delete()  # type: ignore[union-attr]
    except TelegramBadRequest:
        pass  # Message too old or already deleted
    await safe_callback_answer(callback)
