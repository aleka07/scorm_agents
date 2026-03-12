"""Admin command handlers — /admin + inline callbacks for admin panel."""

from __future__ import annotations

from datetime import datetime, timezone

from aiogram import F, Router, types
from aiogram.filters import BaseFilter, Command

from scorm_agents.bot.config import get_bot_settings
from scorm_agents.bot.db import get_recent_jobs, get_usage_stats, list_all_users, reset_free_runs
from scorm_agents.bot.keyboards import main_menu_keyboard
from scorm_agents.bot.utils import safe_callback_answer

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
        [types.InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_users")],
        [types.InlineKeyboardButton(text="📈 Статистика", callback_data="admin_stats")],
        [types.InlineKeyboardButton(text="📋 Логи генераций", callback_data="admin_logs")],
        [types.InlineKeyboardButton(text="🏠 Меню", callback_data="back_menu")],
    ])


@admin_router.message(Command("admin"))
async def cmd_admin(message: types.Message) -> None:
    """Show admin panel with action buttons."""
    await message.answer(
        "🔑 <b>Панель администратора</b>",
        reply_markup=_admin_panel_keyboard(),
    )


@admin_router.callback_query(F.data == "admin_users")
async def cb_admin_users(callback: types.CallbackQuery) -> None:
    """Show all registered users."""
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

    lines = ["👥 <b>Пользователи</b>\n"]
    buttons = []
    for u in users[:20]:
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

    # Add back buttons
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
        [types.InlineKeyboardButton(text="◀️ Админ-панель", callback_data="admin_back")],
        [types.InlineKeyboardButton(text="🏠 Меню", callback_data="back_menu")],
    ])
    await callback.message.edit_text(  # type: ignore[union-attr]
        "\n".join(lines),
        reply_markup=back_kb,
    )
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
