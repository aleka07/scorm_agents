"""Syllabus display handlers — module detail drill-down during generation."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from aiogram import F, Router, types
from aiogram.exceptions import TelegramBadRequest

from scorm_agents.architect.schema import CourseStructure
from scorm_agents.bot.pipeline_runner import _build_module_detail, _build_syllabus_compact
from scorm_agents.bot.utils import safe_callback_answer

logger = logging.getLogger(__name__)

syllabus_router = Router(name="syllabus")


@syllabus_router.callback_query(F.data.startswith("syllabus_mod_"))
async def cb_syllabus_module_detail(callback: types.CallbackQuery) -> None:
    """Show detailed lesson list for a specific module."""
    try:
        parts = callback.data.split("_")  # type: ignore[union-attr]
        # syllabus_mod_{job_id}_{module_index}
        job_id = int(parts[2])
        mod_index = int(parts[3])
    except (ValueError, IndexError):
        await safe_callback_answer(callback, "❌ Некорректный запрос")
        return

    # Load structure from saved JSON
    user_id = callback.from_user.id
    structure_path = Path(f"./data/output/{user_id}/{job_id}/course_structure.json")
    if not structure_path.exists():
        await safe_callback_answer(callback, "⚠️ Структура курса не найдена")
        return

    try:
        structure = CourseStructure.from_json(structure_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, Exception):
        await safe_callback_answer(callback, "⚠️ Ошибка чтения структуры")
        return

    if mod_index < 0 or mod_index >= len(structure.modules):
        await safe_callback_answer(callback, "⚠️ Модуль не найден")
        return

    mod = structure.modules[mod_index]
    detail_text = _build_module_detail(mod, mod_index + 1)

    # Back button to compact view
    back_kb = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(
            text="◀️ Назад к структуре",
            callback_data=f"syllabus_back_{job_id}",
        )],
    ])

    try:
        await callback.message.edit_text(  # type: ignore[union-attr]
            detail_text,
            parse_mode="HTML",
            reply_markup=back_kb,
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(  # type: ignore[union-attr]
                detail_text,
                parse_mode="HTML",
                reply_markup=back_kb,
            )
    except Exception:
        await callback.message.answer(  # type: ignore[union-attr]
            detail_text,
            parse_mode="HTML",
            reply_markup=back_kb,
        )
    await safe_callback_answer(callback)


@syllabus_router.callback_query(F.data.startswith("syllabus_back_"))
async def cb_syllabus_back(callback: types.CallbackQuery) -> None:
    """Return to compact syllabus view."""
    try:
        job_id = int(callback.data.split("syllabus_back_")[1])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await safe_callback_answer(callback, "❌ Некорректный запрос")
        return

    user_id = callback.from_user.id
    structure_path = Path(f"./data/output/{user_id}/{job_id}/course_structure.json")
    if not structure_path.exists():
        await safe_callback_answer(callback, "⚠️ Структура курса не найдена")
        return

    try:
        structure = CourseStructure.from_json(structure_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, Exception):
        await safe_callback_answer(callback, "⚠️ Ошибка чтения структуры")
        return

    syllabus_text = _build_syllabus_compact(structure)
    detail_rows = []
    for i, mod in enumerate(structure.modules):
        truncated_title = mod.title[:30]
        detail_rows.append([types.InlineKeyboardButton(
            text=f"📕 Модуль {i+1}: {truncated_title}",
            callback_data=f"syllabus_mod_{job_id}_{i}",
        )])
    syllabus_kb = types.InlineKeyboardMarkup(inline_keyboard=detail_rows)

    try:
        await callback.message.edit_text(  # type: ignore[union-attr]
            syllabus_text,
            parse_mode="HTML",
            reply_markup=syllabus_kb,
        )
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            await callback.message.answer(  # type: ignore[union-attr]
                syllabus_text,
                parse_mode="HTML",
                reply_markup=syllabus_kb,
            )
    except Exception:
        await callback.message.answer(  # type: ignore[union-attr]
            syllabus_text,
            parse_mode="HTML",
            reply_markup=syllabus_kb,
        )
    await safe_callback_answer(callback)
