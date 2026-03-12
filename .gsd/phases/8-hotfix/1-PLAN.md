---
phase: 8-hotfix
plan: 1
wave: 1
---

# Plan 8-hotfix.1: Glob Fix, Concurrency Guard, Close Button

## Objective
Fix three bugs from live testing: duplicate file processing via recursive glob, missing concurrency guard allowing double course generation, and no way to dismiss the main menu message.

## Context
- .gsd/SPEC.md
- .gsd/phases/8-hotfix/RESEARCH.md
- src/scorm_agents/ingestion/converter.py (discover_documents at L34-46)
- src/scorm_agents/bot/db.py (jobs queries at L204-275)
- src/scorm_agents/bot/handlers/upload.py (cb_start_upload at L127-172)
- src/scorm_agents/bot/keyboards.py (main_menu_keyboard at L6-14)
- src/scorm_agents/bot/handlers/commands.py (cb_back_menu at L245-264)

## Tasks

<task type="auto">
  <name>Non-recursive discover_documents()</name>
  <files>src/scorm_agents/ingestion/converter.py</files>
  <action>
    In `discover_documents()` (line 45), change the glob pattern from recursive `**/*{ext}` to non-recursive `*{ext}`:

    ```python
    # BEFORE
    files.extend(docs_dir.glob(f"**/*{ext}"))

    # AFTER
    files.extend(docs_dir.glob(f"*{ext}"))
    ```

    Also update the docstring from "Find all supported document files in a directory (recursive)" to "Find all supported document files in a directory (top-level only)".

    - Why: Recursive glob picks up Docling artifacts in subdirectories, causing duplicate processing.
    - What to avoid: Do NOT remove SUPPORTED_EXTENSIONS or change any other function. The change is a single-character removal (`**/` prefix).
  </action>
  <verify>cd /home/gx10-5/projects/scorm_agents && grep -n 'glob(f' src/scorm_agents/ingestion/converter.py</verify>
  <done>The glob pattern is `*{ext}` (no `**/` prefix). Docstring says "top-level only".</done>
</task>

<task type="auto">
  <name>Active-job DB query + concurrency guard</name>
  <files>
    src/scorm_agents/bot/db.py
    src/scorm_agents/bot/handlers/upload.py
  </files>
  <action>
    **Step 1 — db.py**: Add `get_user_active_jobs()` function in the Jobs section (after `get_queued_jobs_count`, around line 275):

    ```python
    async def get_user_active_jobs(
        db: aiosqlite.Connection, user_id: int
    ) -> list[Job]:
        """Return active (queued or processing) jobs for a user."""
        async with db.execute(
            "SELECT * FROM jobs WHERE user_id = ? AND status IN ('queued', 'processing') "
            "ORDER BY created_at DESC",
            (user_id,),
        ) as cur:
            rows = await cur.fetchall()
            return [Job(*r) for r in rows]
    ```

    **Step 2 — upload.py**: In `cb_start_upload`, add the concurrency guard AFTER the free-tier check and BEFORE checking for existing pending uploads (insert before line 169 `uploads = await get_pending_uploads(...)`):

    ```python
    # ── Concurrency guard — block if job already active ─────────
    from scorm_agents.bot.db import get_user_active_jobs

    active_jobs = await get_user_active_jobs(db, callback.from_user.id)
    if active_jobs:
        busy_text = (
            "⏳ <b>Курс уже генерируется</b>\n\n"
            "Дождитесь завершения текущей генерации, "
            "прежде чем создавать новый курс."
        )
        close_kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="❌ Закрыть", callback_data="close_menu")],
            ]
        )
        try:
            await callback.message.edit_text(busy_text, reply_markup=close_kb)
        except TelegramBadRequest as e:
            if "message is not modified" not in str(e):
                await callback.message.answer(busy_text, reply_markup=close_kb)
        except Exception:
            await callback.message.answer(busy_text, reply_markup=close_kb)
        await safe_callback_answer(callback)
        return
    ```

    Add `InlineKeyboardButton, InlineKeyboardMarkup` to the import from `aiogram.types` at the top of upload.py if not already present.

    - Why: Without this guard, users can tap "Создать курс" while a job is running, creating duplicate queue entries.
    - What to avoid: Do NOT move or restructure the free-tier check. The guard is a new block inserted between the free-tier check and the pending uploads retrieval.
  </action>
  <verify>cd /home/gx10-5/projects/scorm_agents && grep -n 'get_user_active_jobs' src/scorm_agents/bot/db.py src/scorm_agents/bot/handlers/upload.py</verify>
  <done>`get_user_active_jobs` exists in db.py and is called in cb_start_upload before entering upload state.</done>
</task>

<task type="auto">
  <name>Close button on main menu + handler</name>
  <files>
    src/scorm_agents/bot/keyboards.py
    src/scorm_agents/bot/handlers/commands.py
  </files>
  <action>
    **Step 1 — keyboards.py**: Add a 4th row to `main_menu_keyboard()`:

    ```python
    [InlineKeyboardButton(text="❌ Закрыть", callback_data="close_menu")],
    ```

    After the `❓ Помощь` row.

    **Step 2 — commands.py**: Add `cb_close_menu` handler after `cb_help` (around line 286):

    ```python
    @cmd_router.callback_query(F.data == "close_menu")
    async def cb_close_menu(callback: types.CallbackQuery) -> None:
        """Delete the menu message to declutter the chat."""
        try:
            await callback.message.delete()
        except TelegramBadRequest:
            pass  # Message too old or already deleted
        await safe_callback_answer(callback)
    ```

    Import `safe_callback_answer` from `scorm_agents.bot.utils` at the top of commands.py if not already imported.

    - Why: The main menu persists in chat with no way to dismiss it, cluttering the conversation.
    - What to avoid: Do NOT change the `back_menu` handler or any other existing callback handlers. The `close_menu` handler deletes the message entirely (not edits it).
  </action>
  <verify>cd /home/gx10-5/projects/scorm_agents && python -c "from scorm_agents.bot.keyboards import main_menu_keyboard; kb = main_menu_keyboard(); buttons = [b.text for row in kb.inline_keyboard for b in row]; print(buttons); assert '❌ Закрыть' in buttons"</verify>
  <done>Main menu has "❌ Закрыть" button. `cb_close_menu` handler exists in commands.py and deletes the message.</done>
</task>

## Success Criteria
- [ ] `discover_documents()` uses non-recursive glob `*{ext}`
- [ ] `get_user_active_jobs()` function exists in db.py
- [ ] `cb_start_upload` blocks when user has active jobs
- [ ] `main_menu_keyboard()` includes "❌ Закрыть" button
- [ ] `cb_close_menu` handler deletes menu message
