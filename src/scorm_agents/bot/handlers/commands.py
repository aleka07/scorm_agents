"""Core command handlers — /help, /menu + inline button callbacks."""

from __future__ import annotations

import logging
import os

from aiogram import F, Router, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command

logger = logging.getLogger(__name__)

from scorm_agents.bot.db import get_job, get_language_config, get_user_jobs
from scorm_agents.bot.keyboards import main_menu_keyboard
from scorm_agents.bot.utils import safe_callback_answer

commands_router = Router(name="commands")

_HELP_TEXT = (
    "ℹ️ <b>SCORM Agent Bot - Help</b>\n\n"
    "This bot helps create professional SCORM training courses "
    "from your documents.\n\n"
    "<b>How it works:</b>\n"
    "1️⃣ Upload a document (PDF, DOCX, PPTX)\n"
    "2️⃣ Describe learning goals\n"
    "3️⃣ Get a ready SCORM course with assessments\n\n"
    "<b>Free plan:</b>\n"
    "🎁 1 free course generation\n"
    "📞 Contact us for additional courses\n\n"
    "<b>Commands:</b>\n"
    "/start - Start / registration\n"
    "/menu - Main menu\n"
    "/help - This help"
)

_HELP_TEXTS = {
    "en": _HELP_TEXT,
    "ru": (
        "ℹ️ <b>SCORM Agent Bot - Помощь</b>\n\n"
        "Этот бот помогает создавать профессиональные учебные курсы SCORM "
        "из ваших документов.\n\n"
        "<b>Как это работает:</b>\n"
        "1️⃣ Загрузите документ (PDF, DOCX, PPTX)\n"
        "2️⃣ Опишите цели обучения\n"
        "3️⃣ Получите готовый SCORM-курс с тестами\n\n"
        "<b>Бесплатный тариф:</b>\n"
        "🎁 1 бесплатная генерация курса\n"
        "📞 Для дополнительных курсов свяжитесь с нами\n\n"
        "<b>Команды:</b>\n"
        "/start - Начать / регистрация\n"
        "/menu - Главное меню\n"
        "/help - Эта справка"
    ),
    "kk": (
        "ℹ️ <b>SCORM Agent Bot - Көмек</b>\n\n"
        "Бұл бот құжаттарыңыздан кәсіби SCORM оқу курстарын жасауға көмектеседі.\n\n"
        "<b>Қалай жұмыс істейді:</b>\n"
        "1️⃣ Құжатты жүктеңіз (PDF, DOCX, PPTX)\n"
        "2️⃣ Оқу мақсаттарын сипаттаңыз\n"
        "3️⃣ Тесттері бар дайын SCORM курсын алыңыз\n\n"
        "<b>Тегін тариф:</b>\n"
        "🎁 1 курсты тегін жасау\n"
        "📞 Қосымша курстар үшін бізге хабарласыңыз\n\n"
        "<b>Командалар:</b>\n"
        "/start - Бастау / тіркелу\n"
        "/menu - Негізгі мәзір\n"
        "/help - Осы анықтама"
    ),
}

_STATUS_EMOJI = {
    "completed": "✅",
    "processing": "⏳",
    "queued": "🕐",
    "failed": "❌",
}

_STATUS_LABEL = {
    "completed": "Ready",
    "processing": "Generating...",
    "queued": "Queued",
    "failed": "Failed",
}

_STATUS_LABELS = {
    "en": _STATUS_LABEL,
    "ru": {
        "completed": "Готов",
        "processing": "Генерация...",
        "queued": "В очереди",
        "failed": "Ошибка",
    },
    "kk": {
        "completed": "Дайын",
        "processing": "Жасалып жатыр...",
        "queued": "Кезекте",
        "failed": "Қате",
    },
}

_COURSE_LABELS = {
    "en": {
        "title": "📊 <b>My courses</b>",
        "empty": "You have not created any courses yet.\n\nTap \"📚 Create course\" to start!",
        "untitled": "Untitled",
        "download": "📥 Download",
        "menu": "◀️ Menu",
        "load_error": "❌ Failed to load courses.",
    },
    "ru": {
        "title": "📊 <b>Мои курсы</b>",
        "empty": "Вы ещё не создавали курсов.\n\nНажмите «📚 Создать курс», чтобы начать!",
        "untitled": "Без названия",
        "download": "📥 Скачать",
        "menu": "◀️ Меню",
        "load_error": "❌ Ошибка загрузки курсов.",
    },
    "kk": {
        "title": "📊 <b>Менің курстарым</b>",
        "empty": "Сіз әлі курс жасаған жоқсыз.\n\nБастау үшін «📚 Курс жасау» түймесін басыңыз!",
        "untitled": "Атаусыз",
        "download": "📥 Жүктеу",
        "menu": "◀️ Мәзір",
        "load_error": "❌ Курстарды жүктеу қатесі.",
    },
}


def get_help_text(lang: str = "en") -> str:
    return _HELP_TEXTS.get(lang, _HELP_TEXTS["en"])


def _course_labels(lang: str = "en") -> dict[str, str]:
    return _COURSE_LABELS.get(lang, _COURSE_LABELS["en"])


async def _get_callback_lang(callback: types.CallbackQuery) -> str:
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        return "en"
    return await get_language_config(db, callback.from_user.id)


# ── Inline button callbacks ──────────────────────────────────────────
# NOTE: /menu and /help command handlers moved to global_commands.py
# (registered first to break out of FSM states).
# _HELP_TEXT, _STATUS_EMOJI, _STATUS_LABEL remain here — imported by global_commands.py.


@commands_router.callback_query(F.data == "my_courses")
async def cb_my_courses(callback: types.CallbackQuery) -> None:
    """Show the user's course history with download buttons for completed courses."""
    db = callback.bot.__dict__.get("_dp_db")
    lang = await _get_callback_lang(callback)
    labels = _course_labels(lang)
    if not db:
        try:
            await callback.message.edit_text("❌ Service unavailable.")  # type: ignore[union-attr]
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer("❌ Service unavailable.")  # type: ignore[union-attr]
        except Exception:
            await callback.message.answer("❌ Service unavailable.")  # type: ignore[union-attr]
        await safe_callback_answer(callback)
        return

    try:
        jobs = await get_user_jobs(db, callback.from_user.id)

        if not jobs:
            empty_text = f"{labels['title']}\n\n{labels['empty']}"
            try:
                await callback.message.edit_text(  # type: ignore[union-attr]
                    empty_text,
                    reply_markup=main_menu_keyboard(lang),
                )
            except TelegramBadRequest as e:
                if "message is not modified" not in str(e):
                    await callback.message.answer(  # type: ignore[union-attr]
                        empty_text,
                        reply_markup=main_menu_keyboard(lang),
                    )
            except Exception:
                await callback.message.answer(  # type: ignore[union-attr]
                    empty_text,
                    reply_markup=main_menu_keyboard(lang),
                )
            await safe_callback_answer(callback)
            return

        # Build formatted list (max 10 recent)
        lines = [f"{labels['title']}\n"]
        buttons = []
        status_labels = _STATUS_LABELS.get(lang, _STATUS_LABEL)
        for job in jobs[:10]:
            emoji = _STATUS_EMOJI.get(job.status, "❓")
            label = status_labels.get(job.status, job.status)
            title = job.title or labels["untitled"]
            date_str = job.created_at.strftime("%d.%m.%Y")
            lines.append(f"{emoji} <b>{title}</b> — {label} ({date_str})")

            # Add download button for completed jobs with zip_path
            if job.status == "completed" and job.zip_path:
                buttons.append([
                    types.InlineKeyboardButton(
                        text=f"{labels['download']}: {title[:30]}",
                        callback_data=f"download_{job.id}",
                    )
                ])

        # Add back-to-menu button
        buttons.append([
            types.InlineKeyboardButton(text=labels["menu"], callback_data="back_menu"),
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
                labels["load_error"],
                reply_markup=main_menu_keyboard(lang),
            )
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer(  # type: ignore[union-attr]
                    labels["load_error"],
                    reply_markup=main_menu_keyboard(lang),
                )
        except Exception:
            await callback.message.answer(  # type: ignore[union-attr]
                labels["load_error"],
                reply_markup=main_menu_keyboard(lang),
            )
    await safe_callback_answer(callback)


@commands_router.callback_query(F.data.startswith("download_"))
async def cb_download_course(callback: types.CallbackQuery) -> None:
    """Re-download a completed course ZIP."""
    db = callback.bot.__dict__.get("_dp_db")
    lang = await _get_callback_lang(callback)
    if not db:
        try:
            await callback.message.edit_text("❌ Service unavailable.")  # type: ignore[union-attr]
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer("❌ Service unavailable.")  # type: ignore[union-attr]
        except Exception:
            await callback.message.answer("❌ Service unavailable.")  # type: ignore[union-attr]
        await safe_callback_answer(callback)
        return

    try:
        job_id = int(callback.data.split("_", 1)[1])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await safe_callback_answer(callback, "❌ Invalid request")
        return

    job = await get_job(db, job_id)
    if not job or job.user_id != callback.from_user.id:
        await safe_callback_answer(callback, "❌ Course not found")
        return

    if not job.zip_path or not os.path.exists(job.zip_path):
        try:
            await callback.message.edit_text(  # type: ignore[union-attr]
                "⚠️ Course file not found.\n"
                "It may have been deleted during cleanup. Create the course again.",
                reply_markup=main_menu_keyboard(lang),
            )
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer(  # type: ignore[union-attr]
                    "⚠️ Course file not found.\n"
                    "It may have been deleted during cleanup. Create the course again.",
                    reply_markup=main_menu_keyboard(lang),
                )
        except Exception:
            await callback.message.answer(  # type: ignore[union-attr]
                "⚠️ Course file not found.\n"
                "It may have been deleted during cleanup. Create the course again.",
                reply_markup=main_menu_keyboard(lang),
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
                "⚠️ Could not send the file. Please try again later.",
                reply_markup=main_menu_keyboard(lang),
            )
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer(  # type: ignore[union-attr]
                    "⚠️ Could not send the file. Please try again later.",
                    reply_markup=main_menu_keyboard(lang),
                )
        except Exception:
            await callback.message.answer(  # type: ignore[union-attr]
                "⚠️ Could not send the file. Please try again later.",
                reply_markup=main_menu_keyboard(lang),
            )
    await safe_callback_answer(callback)


@commands_router.callback_query(F.data == "back_menu")
async def cb_back_menu(callback: types.CallbackQuery) -> None:
    """Return to main menu from sub-views."""
    lang = await _get_callback_lang(callback)
    menu_titles = {
        "en": "📋 <b>Main menu</b>",
        "ru": "📋 <b>Главное меню</b>",
        "kk": "📋 <b>Негізгі мәзір</b>",
    }
    text = menu_titles.get(lang, menu_titles["en"])
    try:
        await callback.message.edit_text(  # type: ignore[union-attr]
            text,
            reply_markup=main_menu_keyboard(lang),
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(  # type: ignore[union-attr]
                text,
                reply_markup=main_menu_keyboard(lang),
            )
    except Exception:
        await callback.message.answer(  # type: ignore[union-attr]
            text,
            reply_markup=main_menu_keyboard(lang),
        )
    await safe_callback_answer(callback)


@commands_router.callback_query(F.data == "help")
async def cb_help(callback: types.CallbackQuery) -> None:
    """Show help text via inline button."""
    lang = await _get_callback_lang(callback)
    back_labels = {"en": "◀️ Menu", "ru": "◀️ Меню", "kk": "◀️ Мәзір"}
    back_kb = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text=back_labels.get(lang, "◀️ Menu"), callback_data="back_menu")],
    ])
    try:
        await callback.message.edit_text(  # type: ignore[union-attr]
            get_help_text(lang), reply_markup=back_kb,
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(  # type: ignore[union-attr]
                get_help_text(lang), reply_markup=back_kb,
            )
    except Exception:
        await callback.message.answer(  # type: ignore[union-attr]
            get_help_text(lang), reply_markup=back_kb,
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
