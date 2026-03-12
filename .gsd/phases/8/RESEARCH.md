---
phase: 8
level: 2
researched_at: 2026-03-12
---

# Phase 8 Research: Navigation, Upload Flow & State Management

## Questions Investigated

1. How to make commands (`/start`, `/help`, `/menu`, `/admin`) break out of any active FSM state?
2. How to persist uploaded files across navigation so they survive state changes?
3. How to add consistent "◀ Назад" / "🏠 Меню" buttons to all screens?
4. How to let users see and delete uploaded files before course creation?

## Findings

### 1. Command Breakout from FSM States

**Problem**: When a user is in `UploadStates.collecting`, the `on_non_document` handler (line 304 of `upload.py`) catches ALL non-document messages — including `/help`, `/menu`, `/admin` commands. The handler responds with "send a document or tap Done" instead of processing the command.

**Root cause**: aiogram 3 routes messages through the **first matching router**. The `upload_router` is registered **before** `commands_router` in `main.py` (line 66). During `UploadStates.collecting`, the catch-all `on_non_document` handler at line 304 matches any text message, so commands never reach `commands_router`.

**Solution — Global command handlers with `StateFilter("*")`**:

aiogram 3 supports `StateFilter("*")` which matches handlers regardless of current FSM state. The pattern from official docs:

```python
@router.message(StateFilter("*"), Command("cancel"))
async def cancel_handler(message: Message, state: FSMContext):
    await state.clear()
    await message.reply("Cancelled.")
```

**Recommended approach**: Create a **global commands router** registered **first** in `main.py` that handles `/start`, `/menu`, `/help`, `/admin` with `StateFilter("*")`. These handlers should:
1. Call `await state.clear()` to exit any active FSM state
2. Execute the command normally (show menu, help text, etc.)

This is cleaner than modifying each state-specific handler to not catch commands.

**Alternative considered**: Middleware-based state reset — rejected because it's overkill and harder to test. The `StateFilter("*")` approach is the idiomatic aiogram pattern.

**Recommendation:** Use `StateFilter("*")` on a dedicated global router, registered first in the dispatcher.

---

### 2. Persistent File Storage (Survive Navigation)

**Problem**: Uploaded files are tracked only in `FSMContext.data["uploaded_files"]` (line 111, 183 of `upload.py`). When the user navigates away (taps a command, opens admin), `state.clear()` wipes the file list. The physical files remain on disk but the bot "forget" about them.

**Current flow**:
```
User uploads file → bot.download() saves to disk → path added to state.uploaded_files
User taps /menu → state.clear() → uploaded_files gone
User taps "Create Course" again → fresh upload session, old files invisible
```

**Options evaluated**:

| Option | Pros | Cons |
|--------|------|------|
| A: SQLite `pending_uploads` table | Survives bot restarts, queryable | Schema migration, more code |
| B: SQLite row in `jobs` with status `draft` | Reuses existing `jobs` infra | Pollutes jobs table semantics |
| C: Per-user directory scan on disk | Zero DB changes | No metadata, fragile |

**Recommendation: Option A — New `pending_uploads` table.**

```sql
CREATE TABLE IF NOT EXISTS pending_uploads (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id   INTEGER NOT NULL REFERENCES users(id),
    file_name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    uploaded_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_pending_uploads_user ON pending_uploads(user_id);
```

- On file upload: insert row into `pending_uploads`
- On "Create Course": select all pending uploads for user, create job, then delete pending rows
- On file delete: delete specific row + unlink file from disk
- On state clear/navigation: files persist — user can come back later
- Physical files still stored in `./data/uploads/{user_id}/` but tracked in DB

**DB functions needed**:
- `add_pending_upload(db, user_id, file_name, file_path) → PendingUpload`
- `get_pending_uploads(db, user_id) → list[PendingUpload]`
- `delete_pending_upload(db, upload_id, user_id) → bool`
- `clear_pending_uploads(db, user_id) → None`

---

### 3. Back/Menu Buttons on All Screens

**Current state audit**:

| Screen | Has Back Button? | Has Menu Button? |
|--------|-----------------|-----------------|
| Main Menu | N/A | N/A (is the menu) |
| Help (inline) | ✅ `◀️ Меню` | — |
| My Courses | ✅ `◀️ Меню` | — |
| Upload flow | ❌ | ❌ |
| Admin Panel | ❌ (no menu) | ❌ |
| Admin → Users | ✅ `◀️ Админ-панель` | ❌ |
| Admin → Stats | ✅ `◀️ Админ-панель` | ❌ |
| Admin → Logs | ✅ `◀️ Админ-панель` | ❌ |
| Free tier limit | ✅ (shows main menu) | — |

**Gaps to fix**:
1. **Upload flow** (`_upload_keyboard`) — needs "🏠 Меню" button to cancel upload and return
2. **Admin panel root** (`_admin_panel_keyboard`) — needs "🏠 Меню" button  
3. **Admin sub-screens** — already have `◀️ Админ-панель`, could also add `🏠 Меню`

**Recommendation**: Add a `🏠 Меню` button as the **last row** on every keyboard. The `back_menu` callback already exists in `commands.py` (line 254) and works. For upload flow, the menu button should additionally clear the upload FSM state.

---

### 4. File List & Delete UI

**Problem**: During upload flow, user sees file count but not file names. No way to remove an unwanted file.

**Proposed UX**:
```
📄 Загруженные файлы:
1. safety_manual.pdf (2.1 МБ)
2. procedures.docx (0.8 МБ)

Отправьте ещё файлы или выберите действие:
[🗑 Удалить файл]
[✅ Готово — создать курс]
[🏠 Меню]
```

When user taps "🗑 Удалить файл", show a list of files with individual delete buttons:
```
Выберите файл для удаления:
[🗑 safety_manual.pdf]
[🗑 procedures.docx]
[◀️ Назад]
```

**Implementation**: Use callback_data like `del_upload_{id}` where `id` is the `pending_uploads.id`. After deletion, refresh the file list view. Callback data limit in Telegram is 64 bytes — `del_upload_123` easily fits.

---

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Command breakout mechanism | `StateFilter("*")` global router | Idiomatic aiogram 3 pattern, clean separation |
| File persistence storage | SQLite `pending_uploads` table | Survives restarts, queryable, supports delete |
| Upload directory structure | Keep `./data/uploads/{user_id}/` | Already exists, no migration needed |
| Navigation pattern | `🏠 Меню` button on all screens | Consistent, uses existing `back_menu` callback |
| File delete UI | Two-step: "🗑 Удалить" → file picker | Prevents accidental deletion |

## Patterns to Follow

- **Edit-in-place**: All inline button responses should use `message.edit_text()` with `TelegramBadRequest` fallback (established in Phase 5-hotfix)
- **`safe_callback_answer`**: Always call after handling callbacks (established in Phase 7)
- **Router ordering**: Global commands router → registration → upload → admin → commands → conversation
- **DB function style**: Async + `aiosqlite`, same pattern as existing `db.py` functions

## Anti-Patterns to Avoid

- **Catch-all message handlers in state-scoped routers**: The `on_non_document` handler swallows commands — must be restricted to only catch actual text messages that aren't commands
- **Storing session data only in FSMContext**: Volatile — lost on state clear, navigation, or bot restart
- **Monolithic keyboard functions**: Each screen should compose its keyboard from reusable parts (e.g., always-present menu button row)

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| aiogram | 3.x (existing) | `StateFilter` for command breakout |
| aiosqlite | existing | `pending_uploads` table |

No new dependencies required.

## Risks

- **Telegram callback_data 64-byte limit**: `del_upload_{id}` is safe (< 20 chars) but worth keeping in mind for compound actions
- **Orphaned files on disk**: If user uploads files but never creates a course, files accumulate. Mitigation: add a periodic cleanup task (Phase 9 or later) or TTL-based expiry
- **Race condition on concurrent uploads**: SQLite WAL mode handles concurrent reads/writes safely. `aiosqlite` serializes writes. Low risk.

## Ready for Planning

- [x] Questions answered
- [x] Approach selected  
- [x] Dependencies identified
