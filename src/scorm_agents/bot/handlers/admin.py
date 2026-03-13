"""Admin command handlers — /admin + inline callbacks for admin panel."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path

from aiogram import F, Router, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import BaseFilter, Command

from scorm_agents.bot.config import get_bot_settings
from scorm_agents.bot.db import (
    create_job,
    get_all_active_jobs,
    get_failed_jobs,
    get_job,
    get_job_with_user,
    get_recent_jobs,
    get_usage_stats,
    list_all_users,
    reset_free_runs,
    update_job_status,
)
from scorm_agents.bot.job_tracker import JobTracker
from scorm_agents.bot.keyboards import main_menu_keyboard
from scorm_agents.bot.utils import safe_callback_answer
from scorm_agents.progress import _format_elapsed
admin_router = Router(name="admin")

# Cache at module level — only loaded once per process
_admin_ids: list[int] | None = None


def _get_admin_ids() -> list[int]:
    global _admin_ids
    if _admin_ids is None:
        _admin_ids = get_bot_settings().admin_ids
    return _admin_ids


class AdminFilter(BaseFilter):
    """Allow only users whose Telegram ID is in admin_ids."""

    async def __call__(self, message: types.Message | types.CallbackQuery) -> bool:
        admin_ids = _get_admin_ids()
        if not admin_ids:
            return False
        user = message.from_user
        return user is not None and user.id in admin_ids


# Apply admin filter to ALL handlers in this router
admin_router.message.filter(AdminFilter())
admin_router.callback_query.filter(AdminFilter())


def _admin_panel_keyboard() -> types.InlineKeyboardMarkup:
    return types.InlineKeyboardMarkup(inline_keyboard=[
        [
            types.InlineKeyboardButton(text="📡 Очередь", callback_data="admin_queue"),
            types.InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_users"),
        ],
        [
            types.InlineKeyboardButton(text="📈 Статистика", callback_data="admin_stats"),
            types.InlineKeyboardButton(text="📋 Логи генераций", callback_data="admin_logs"),
        ],
        [types.InlineKeyboardButton(text="🏠 Меню", callback_data="back_menu")],
    ])


@admin_router.message(Command("admin"))
async def cmd_admin(message: types.Message) -> None:
    """Show admin panel with action buttons."""
    await message.answer(
        "🔑 <b>Панель администратора</b>",
        reply_markup=_admin_panel_keyboard(),
    )


_USERS_PER_PAGE = 5


@admin_router.callback_query(F.data.regexp(r"^admin_users(?:_p\d+)?$"))
async def cb_admin_users(callback: types.CallbackQuery) -> None:
    """Show registered users with pagination (5 per page)."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await callback.message.edit_text("❌ БД недоступна.")  # type: ignore[union-attr]
        await safe_callback_answer(callback)
        return

    users = await list_all_users(db)
    if not users:
        await callback.message.edit_text(  # type: ignore[union-attr]
            "👥 Нет зарегистрированных пользователей.",
            reply_markup=_admin_panel_keyboard(),
        )
        await safe_callback_answer(callback)
        return

    # Parse page number from callback data
    data = callback.data or ""
    if "_p" in data:
        try:
            page = int(data.split("_p")[1])
        except (ValueError, IndexError):
            page = 0
    else:
        page = 0

    total_pages = max(1, (len(users) + _USERS_PER_PAGE - 1) // _USERS_PER_PAGE)
    page = max(0, min(page, total_pages - 1))

    start = page * _USERS_PER_PAGE
    page_users = users[start : start + _USERS_PER_PAGE]

    lines = [f"👥 <b>Пользователи</b> ({page + 1}/{total_pages})\n"]
    buttons: list[list[types.InlineKeyboardButton]] = []
    for u in page_users:
        phone = u.phone or "нет"
        date_str = u.registered_at.strftime("%d.%m.%Y")
        lines.append(
            f"• <b>{u.full_name}</b> (id: {u.id})\n"
            f"  📞 {phone} | 📅 {date_str} | 🔄 {u.free_runs_used} генераций"
        )
        # Per-user reset button
        buttons.append([
            types.InlineKeyboardButton(
                text=f"🔄 Сбросить: {u.full_name[:20]}",
                callback_data=f"admin_reset_{u.id}",
            )
        ])

    # Pagination row
    if total_pages > 1:
        nav_row: list[types.InlineKeyboardButton] = []
        if page > 0:
            nav_row.append(types.InlineKeyboardButton(
                text="◀️", callback_data=f"admin_users_p{page - 1}",
            ))
        nav_row.append(types.InlineKeyboardButton(
            text=f"{page + 1}/{total_pages}", callback_data="noop",
        ))
        if page < total_pages - 1:
            nav_row.append(types.InlineKeyboardButton(
                text="▶️", callback_data=f"admin_users_p{page + 1}",
            ))
        buttons.append(nav_row)

    # Back buttons
    buttons.append([
        types.InlineKeyboardButton(text="◀️ Админ-панель", callback_data="admin_back"),
    ])
    buttons.append([
        types.InlineKeyboardButton(text="🏠 Меню", callback_data="back_menu"),
    ])

    back_kb = types.InlineKeyboardMarkup(inline_keyboard=buttons)

    await callback.message.edit_text(  # type: ignore[union-attr]
        "\n".join(lines),
        reply_markup=back_kb,
    )
    await safe_callback_answer(callback)


@admin_router.callback_query(F.data == "admin_stats")
async def cb_admin_stats(callback: types.CallbackQuery) -> None:
    """Show aggregate usage statistics."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await callback.message.edit_text("❌ БД недоступна.")  # type: ignore[union-attr]
        await safe_callback_answer(callback)
        return

    stats = await get_usage_stats(db)
    avg_time = stats["avg_completion_time_seconds"]
    if avg_time:
        minutes = int(avg_time // 60)
        seconds = int(avg_time % 60)
        time_str = f"{minutes}м {seconds}с"
    else:
        time_str = "—"

    text = (
        "📈 <b>Статистика использования</b>\n\n"
        f"👥 Пользователей: <b>{stats['total_users']}</b>\n"
        f"📚 Курсов: <b>{stats['total_courses']}</b>\n"
        f"📋 Всего заданий: <b>{stats['total_jobs']}</b>\n"
        f"  ✅ Завершено: <b>{stats['completed_jobs']}</b>\n"
        f"  ❌ Ошибок: <b>{stats['failed_jobs']}</b>\n"
        f"⏱ Среднее время: <b>{time_str}</b>"
    )

    back_kb = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="◀️ Админ-панель", callback_data="admin_back")],
        [types.InlineKeyboardButton(text="🏠 Меню", callback_data="back_menu")],
    ])
    await callback.message.edit_text(text, reply_markup=back_kb)  # type: ignore[union-attr]
    await safe_callback_answer(callback)


@admin_router.callback_query(F.data == "admin_logs")
async def cb_admin_logs(callback: types.CallbackQuery) -> None:
    """Show recent job generation logs."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await callback.message.edit_text("❌ БД недоступна.")  # type: ignore[union-attr]
        await safe_callback_answer(callback)
        return

    jobs = await get_recent_jobs(db, limit=20)
    if not jobs:
        await callback.message.edit_text(  # type: ignore[union-attr]
            "📋 Нет записей о генерации.",
            reply_markup=_admin_panel_keyboard(),
        )
        await safe_callback_answer(callback)
        return

    status_emoji = {"completed": "✅", "processing": "⏳", "queued": "🕐", "failed": "❌"}

    lines = ["📋 <b>Логи генераций</b>\n"]
    for j in jobs:
        emoji = status_emoji.get(j.status, "❓")
        title = j.title or "Без названия"
        date_str = j.created_at.strftime("%d.%m %H:%M")

        elapsed = ""
        if j.completed_at and j.started_at:
            delta = (j.completed_at - j.started_at).total_seconds()
            elapsed = f" ({int(delta // 60)}м {int(delta % 60)}с)"

        lines.append(
            f"{emoji} #{j.id} | user:{j.user_id} | {title}\n"
            f"   {date_str}{elapsed} — {j.status}"
        )

    back_kb = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="📡 Очередь", callback_data="admin_queue")],
        [types.InlineKeyboardButton(text="◀️ Админ-панель", callback_data="admin_back")],
        [types.InlineKeyboardButton(text="🏠 Меню", callback_data="back_menu")],
    ])
    await callback.message.edit_text(  # type: ignore[union-attr]
        "\n".join(lines),
        reply_markup=back_kb,
    )
    await safe_callback_answer(callback)


@admin_router.callback_query(F.data == "noop")
async def cb_noop(callback: types.CallbackQuery) -> None:
    """No-op callback for non-interactive buttons (e.g. page indicator)."""
    await safe_callback_answer(callback)


@admin_router.callback_query(F.data == "admin_back")
async def cb_admin_back(callback: types.CallbackQuery) -> None:
    """Return to admin panel."""
    await callback.message.edit_text(  # type: ignore[union-attr]
        "🔑 <b>Панель администратора</b>",
        reply_markup=_admin_panel_keyboard(),
    )
    await safe_callback_answer(callback)


@admin_router.callback_query(F.data.startswith("admin_reset_"))
async def cb_admin_reset_user(callback: types.CallbackQuery) -> None:
    """Reset a user's free_runs_used counter."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback, "❌ БД недоступна.")
        return

    try:
        user_id = int(callback.data.split("admin_reset_", 1)[1])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await safe_callback_answer(callback, "❌ Некорректный запрос")
        return

    await reset_free_runs(db, user_id)
    await safe_callback_answer(callback, "✅ Лимит сброшен")
    # Refresh the user list
    await cb_admin_users(callback)


# ── Dashboard screens ────────────────────────────────────────────────


async def _safe_edit(
    message: types.Message | None,
    text: str,
    reply_markup: types.InlineKeyboardMarkup | None = None,
) -> None:
    """Edit message text, silently ignoring 'message is not modified' errors."""
    if not message:
        return
    try:
        await message.edit_text(text, reply_markup=reply_markup, parse_mode="HTML")
    except TelegramBadRequest as e:
        if "message is not modified" not in str(e):
            raise


@admin_router.callback_query(F.data == "admin_queue")
async def cb_admin_queue(callback: types.CallbackQuery) -> None:
    """Show live queue status: processing + queued jobs."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await callback.message.edit_text("❌ БД недоступна.")  # type: ignore[union-attr]
        await safe_callback_answer(callback)
        return

    active_jobs = await get_all_active_jobs(db)
    tracker = JobTracker.get()

    if not active_jobs:
        await _safe_edit(
            callback.message,  # type: ignore[arg-type]
            "📡 <b>Очередь</b>\n\n✅ Очередь пуста — нет активных заданий.",
            reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
                [types.InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_queue")],
                [types.InlineKeyboardButton(text="◀️ Админ-панель", callback_data="admin_back")],
            ]),
        )
        await safe_callback_answer(callback)
        return

    lines = ["📡 <b>Очередь</b>\n"]
    buttons: list[list[types.InlineKeyboardButton]] = []

    for i, job in enumerate(active_jobs):
        entry = tracker.get_entry(job.id)
        title = (job.title or "Без названия")[:30]

        if job.status == "processing":
            if entry and entry.current_stage:
                stage_label = entry.current_stage.value
                elapsed = time.monotonic() - entry.stage_started_at
                lines.append(
                    f"⚡ <b>#{job.id}</b> — {title}\n"
                    f"   🔧 {stage_label} ({_format_elapsed(elapsed)})"
                )
            else:
                lines.append(f"⚡ <b>#{job.id}</b> — {title}\n   🔧 обработка...")
        else:  # queued
            lines.append(f"🕐 <b>#{job.id}</b> — {title} (в очереди)")

        buttons.append([
            types.InlineKeyboardButton(
                text=f"📋 #{job.id}: {title}",
                callback_data=f"admin_job_{job.id}",
            )
        ])

    buttons.append([types.InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_queue")])
    buttons.append([types.InlineKeyboardButton(text="◀️ Админ-панель", callback_data="admin_back")])

    await _safe_edit(
        callback.message,  # type: ignore[arg-type]
        "\n".join(lines),
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons),
    )
    await safe_callback_answer(callback)


@admin_router.callback_query(F.data.startswith("admin_job_"))
async def cb_admin_job_detail(callback: types.CallbackQuery) -> None:
    """Show detailed view of a single job with cancel/restart actions."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback, "❌ БД недоступна.")
        return

    try:
        job_id = int(callback.data.split("admin_job_", 1)[1])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await safe_callback_answer(callback, "❌ Некорректный запрос")
        return

    result = await get_job_with_user(db, job_id)
    if not result:
        await _safe_edit(
            callback.message,  # type: ignore[arg-type]
            f"❌ Задание #{job_id} не найдено.",
            reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
                [types.InlineKeyboardButton(text="◀️ Очередь", callback_data="admin_queue")],
            ]),
        )
        await safe_callback_answer(callback)
        return

    job, user = result
    title = job.title or "Без названия"
    created = job.created_at.strftime("%d.%m.%Y %H:%M")
    started = job.started_at.strftime("%d.%m.%Y %H:%M") if job.started_at else "—"

    status_emoji = {"completed": "✅", "processing": "⚡", "queued": "🕐", "failed": "❌", "cancelled": "🚫"}
    emoji = status_emoji.get(job.status, "❓")

    lines = [
        f"📋 <b>Задание #{job.id}</b>\n",
        f"{emoji} Статус: <b>{job.status}</b>",
        f"📚 {title}",
        f"👤 {user.full_name} (id: {user.id})",
        f"📅 Создано: {created}",
        f"▶️ Начато: {started}",
    ]

    # Live stage info from tracker
    tracker = JobTracker.get()
    entry = tracker.get_entry(job.id)
    if entry and entry.current_stage:
        elapsed = time.monotonic() - entry.stage_started_at
        lines.append(f"\n🔧 Текущий этап: <b>{entry.current_stage.value}</b> ({_format_elapsed(elapsed)})")
    if entry and entry.stages_done:
        for stage, el in entry.stages_done:
            lines.append(f"  ✅ {stage.value} ({_format_elapsed(el)})")

    # Error info
    if job.error_message:
        lines.append(f"\n⚠️ Ошибка: <code>{job.error_message[:500]}</code>")

    # Elapsed time
    if job.completed_at and job.started_at:
        delta = (job.completed_at - job.started_at).total_seconds()
        lines.append(f"⏱ Время: {_format_elapsed(delta)}")

    # Action buttons based on status
    buttons: list[list[types.InlineKeyboardButton]] = []
    if job.status in ("processing", "queued"):
        buttons.append([types.InlineKeyboardButton(
            text="🚫 Отменить", callback_data=f"admin_cancel_{job.id}",
        )])
    if job.status == "failed":
        buttons.append([types.InlineKeyboardButton(
            text="🔄 Перезапуск", callback_data=f"admin_restart_{job.id}",
        )])

    buttons.append([types.InlineKeyboardButton(text="◀️ Очередь", callback_data="admin_queue")])
    buttons.append([types.InlineKeyboardButton(text="◀️ Админ-панель", callback_data="admin_back")])

    await _safe_edit(
        callback.message,  # type: ignore[arg-type]
        "\n".join(lines),
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons),
    )
    await safe_callback_answer(callback)


@admin_router.callback_query(F.data.startswith("admin_cancel_"))
async def cb_admin_cancel(callback: types.CallbackQuery) -> None:
    """Cancel a job (queued → direct DB update, processing → cooperative cancel)."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback, "❌ БД недоступна.")
        return

    try:
        job_id = int(callback.data.split("admin_cancel_", 1)[1])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await safe_callback_answer(callback, "❌ Некорректный запрос")
        return

    job = await get_job(db, job_id)
    if not job:
        await safe_callback_answer(callback, f"❌ Задание #{job_id} не найдено")
        return

    if job.status == "queued":
        # Direct DB cancel — job hasn't started yet
        from scorm_agents.bot.pipeline_runner import _now_iso

        await update_job_status(db, job_id, "cancelled", completed_at=_now_iso())
        await safe_callback_answer(callback, f"🚫 Задание #{job_id} отменено")
    elif job.status == "processing":
        # Cooperative cancel — request via JobQueue
        job_queue = callback.bot.__dict__.get("_dp_job_queue")
        if job_queue:
            job_queue.request_cancel(job_id)
        await safe_callback_answer(callback, f"🚫 Задание #{job_id} отменяется...")
    else:
        await safe_callback_answer(callback, f"ℹ️ Задание #{job_id} уже {job.status}")
        return

    # Refresh queue screen
    await cb_admin_queue(callback)


@admin_router.callback_query(F.data.startswith("admin_restart_"))
async def cb_admin_restart(callback: types.CallbackQuery) -> None:
    """Restart a failed job by creating a new one from the same docs_dir."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback, "❌ БД недоступна.")
        return

    try:
        job_id = int(callback.data.split("admin_restart_", 1)[1])  # type: ignore[union-attr]
    except (ValueError, IndexError):
        await safe_callback_answer(callback, "❌ Некорректный запрос")
        return

    job = await get_job(db, job_id)
    if not job:
        await safe_callback_answer(callback, f"❌ Задание #{job_id} не найдено")
        return

    if job.status != "failed":
        await safe_callback_answer(callback, f"ℹ️ Перезапуск доступен только для failed-заданий")
        return

    # Verify docs still exist
    if not Path(job.docs_dir).exists():
        await safe_callback_answer(callback, "❌ Файлы не найдены, перезапуск невозможен")
        return

    # Create new job and enqueue
    new_job = await create_job(db, job.user_id, job.docs_dir, job.title)
    job_queue = callback.bot.__dict__.get("_dp_job_queue")
    if job_queue:
        await job_queue.enqueue(new_job.id)

    await safe_callback_answer(callback, f"🔄 Перезапущено → #{new_job.id}")
    # Refresh queue screen
    await cb_admin_queue(callback)
