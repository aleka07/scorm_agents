---
phase: 8-hotfix
level: 1
researched_at: 2026-03-12
---

# Phase 8-hotfix Research

## Questions Investigated
1. Why does `discover_documents()` pick up stale files from subdirectories?
2. How to prevent concurrent course generation per user?
3. How to add a close/dismiss button to the main menu?

## Findings

### 1. Duplicate File Processing — Recursive Glob

**Root cause:** [`converter.py:45`](file:///home/gx10-5/projects/scorm_agents/src/scorm_agents/ingestion/converter.py#L45) uses `**/*{ext}` (recursive).

```python
files.extend(docs_dir.glob(f"**/*{ext}"))
```

After a pipeline run, Docling/output artifacts (e.g. `.docx` intermediates) may land in subdirectories of `docs_dir`. The recursive glob picks up these stale files alongside the originals, causing double processing.

**Fix:** Switch to `*{ext}` (non-recursive, top-level only). Users upload flat files into `data/uploads/{user_id}/` — no legitimate subdirectory structure.

**Callers** (all will benefit from the fix automatically):
- [`pipeline.py:68`](file:///home/gx10-5/projects/scorm_agents/src/scorm_agents/ingestion/pipeline.py#L68) — `ingest_documents()`
- [`pipeline_runner.py:268`](file:///home/gx10-5/projects/scorm_agents/src/scorm_agents/bot/pipeline_runner.py#L268) — `run_pipeline_job()`
- [`cli.py:97`](file:///home/gx10-5/projects/scorm_agents/src/scorm_agents/cli.py#L97) — CLI entrypoint

**Risk:** If CLI users store docs in nested folders, non-recursive glob will miss them. But the bot (primary user) uploads flat files, and the CLI is a dev tool. Low risk.

---

### 2. Concurrent Course Generation Guard

**Root cause:** [`cb_start_upload`](file:///home/gx10-5/projects/scorm_agents/src/scorm_agents/bot/handlers/upload.py#L127-172) has **no check** for an existing active job. A user can tap "📚 Создать курс" while a job is already `queued` or `processing`, creating duplicate queue entries.

**Fix approach:**
1. Add `get_user_active_jobs(db, user_id)` function to [`db.py`](file:///home/gx10-5/projects/scorm_agents/src/scorm_agents/bot/db.py) — queries jobs with `status IN ('queued', 'processing')` for the user.
2. Call it at the top of `cb_start_upload` (after free-tier check, before entering upload state).
3. If active jobs exist → show "⏳ У вас уже есть курс в процессе генерации" message with a close button, don't enter upload state.

**DB query:**
```sql
SELECT * FROM jobs WHERE user_id = ? AND status IN ('queued', 'processing')
ORDER BY created_at DESC
```

No schema changes needed — `jobs` table already tracks `status`.

---

### 3. Main Menu Exit Button

**Root cause:** [`keyboards.py`](file:///home/gx10-5/projects/scorm_agents/src/scorm_agents/bot/keyboards.py) `main_menu_keyboard()` has 3 buttons (Создать курс, Мои курсы, Помощь) but **no dismiss/close option**. The main menu message persists in chat, cluttering the conversation.

**Fix:** Add a `❌ Закрыть` button with `callback_data="close_menu"`. Handler in [`commands.py`](file:///home/gx10-5/projects/scorm_agents/src/scorm_agents/bot/handlers/commands.py) that calls `callback.message.delete()` to remove the message.

**Existing pattern:** `cb_back_menu` at line 245 already handles `back_menu` callback data. The `close_menu` handler follows the same pattern but deletes instead of editing.

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Glob depth | Non-recursive `*{ext}` | Bot uploads are flat; prevents stale subdirectory artifacts |
| Concurrency guard location | `cb_start_upload` in `upload.py` | Earliest point where user enters upload flow |
| Active-job query | New `get_user_active_jobs()` in `db.py` | Reusable for Phase 9 admin dashboard |
| Close button callback | `close_menu` → `message.delete()` | Clean UX — removes menu clutter from chat |

## Patterns to Follow
- Edit-in-place pattern with `TelegramBadRequest` fallback (used throughout `commands.py`, `upload.py`)
- `safe_callback_answer()` utility for stale callback handling
- DB function pattern: async, returns typed model, ownership-checked where applicable

## Anti-Patterns to Avoid
- **Recursive glob in upload dirs**: Never use `**/` when the directory structure is flat by design
- **Missing concurrency checks**: Always verify preconditions (active jobs, free-tier limits) before starting a flow
- **Orphaned messages**: Interactive menus should always have a way to dismiss

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| aiogram | 3.x (existing) | Telegram bot framework, `message.delete()` API |
| aiosqlite | existing | DB query for active jobs |

No new dependencies required.

## Risks
- `message.delete()` may fail if message is too old (Telegram 48h limit) → wrap in try/except, fail silently
- Non-recursive glob breaks CLI users with nested doc folders → document the change; CLI is secondary

## Ready for Planning
- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
