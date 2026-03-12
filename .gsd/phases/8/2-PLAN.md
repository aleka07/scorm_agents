---
phase: 8
plan: 2
wave: 1
---

# Plan 8.2: Upload Flow Rewrite — Persistent Storage, File List & Delete UI

## Objective
Rewrite the upload flow to use the `pending_uploads` DB table (from Plan 8.1) instead of volatile `FSMContext.data["uploaded_files"]`. Add a file list display showing uploaded file names+sizes, and a two-step delete flow (🗑 Удалить → file picker → confirm).

## Context
- .gsd/phases/8/RESEARCH.md
- .gsd/phases/8/1-PLAN.md (depends on — must be done first)
- src/scorm_agents/bot/handlers/upload.py
- src/scorm_agents/bot/db.py
- src/scorm_agents/bot/keyboards.py
- src/scorm_agents/bot/states.py

## Tasks

<task type="auto">
  <name>Rewrite upload handlers to use pending_uploads DB</name>
  <files>
    src/scorm_agents/bot/handlers/upload.py
  </files>
  <action>
    1. **`cb_start_upload`** — When user taps "📚 Создать курс":
       - Set `UploadStates.collecting` (keep)
       - Query `get_pending_uploads(db, user_id)` to check for existing files
       - If files exist, show them with the file list UI (resuming previous session)
       - If no files, show fresh upload prompt
       - Remove `await state.update_data(uploaded_files=[])` — no longer needed
       - Store only `upload_dir` in FSMContext (user-specific: `./data/uploads/{user_id}/`)
         Use a STABLE directory per user, NOT per-message: `settings.upload_dir / str(user_id)`
    
    2. **`on_document`** — When file received during collecting:
       - Download file to `./data/uploads/{user_id}/` (stable per-user dir, not per-message)
       - Call `add_pending_upload(db, user_id, file_name, file_path)` to persist
       - Show updated file list with count
       - Remove FSMContext `uploaded_files` list usage — use DB instead
    
    3. **`cb_upload_done`** — When user taps "✅ Готово":
       - Query `get_pending_uploads(db, user_id)` to get file list
       - If empty, show "no files" warning
       - Create job with docs_dir = `./data/uploads/{user_id}/`
       - Call `clear_pending_uploads(db, user_id)` AFTER job creation
       - Clear FSM state
    
    4. **New `_upload_keyboard(file_count)`** — Update to include:
       - `✅ Готово — создать курс` (upload_done)
       - `📎 Добавить ещё файл` (upload_more) — only if < 10 files
       - `🗑 Удалить файл` (upload_delete) — only if file_count > 0
       - `🏠 Меню` (upload_cancel) — returns to main menu, clears FSM state
    
    5. **New `_build_file_list_text(uploads)`** — Helper to format:
       ```
       📄 Загруженные файлы:
       1. safety_manual.pdf
       2. procedures.docx
       
       Отправьте ещё файлы или выберите действие:
       ```
    
    - Keep `_ALLOWED_EXTENSIONS`, `_MAX_FILE_SIZE` unchanged
    - Use `safe_callback_answer` everywhere (established pattern)
    - Use edit-in-place with TelegramBadRequest fallback (established pattern)
  </action>
  <verify>uv run python -c "from scorm_agents.bot.handlers.upload import upload_router; print('upload router OK')"</verify>
  <done>Upload flow uses pending_uploads DB. Files persist across navigation. File list shown on upload screen. Upload keyboard includes menu button.</done>
</task>

<task type="auto">
  <name>Add file delete UI flow</name>
  <files>
    src/scorm_agents/bot/handlers/upload.py
  </files>
  <action>
    1. **New handler `cb_upload_delete`** — callback `upload_delete`:
       - Query `get_pending_uploads(db, user_id)` 
       - Show file picker with individual delete buttons:
         ```
         Выберите файл для удаления:
         [🗑 safety_manual.pdf]    → callback_data="del_upload_123"
         [🗑 procedures.docx]     → callback_data="del_upload_124"
         [◀️ Назад]              → callback_data="upload_back"
         ```
       - callback_data format: `del_upload_{pending_upload_id}` (well under 64-byte limit)
    
    2. **New handler `cb_delete_file`** — callback `del_upload_{id}`:
       - Parse upload ID from callback_data
       - Call `delete_pending_upload(db, upload_id, user_id)` — verify ownership
       - Unlink physical file with `os.unlink()` (try/except for already deleted)
       - Show updated file list or "no files left" with option to add more
       - If files remain, show the delete picker again
       - If no files remain, return to upload prompt
    
    3. **New handler `cb_upload_back`** — callback `upload_back`:
       - Return to main upload view with file list
    
    4. **New handler `cb_upload_cancel`** — callback `upload_cancel`:
       - Clear FSM state
       - Show main menu
       - Do NOT delete pending files — user may want to come back later
    
    - Follow edit-in-place pattern throughout
    - Ensure `safe_callback_answer` called in every callback
  </action>
  <verify>uv run python -c "from scorm_agents.bot.handlers.upload import cb_upload_delete; print('delete handler OK')"</verify>
  <done>Two-step delete UI works: delete button → file picker → individual delete. Files removed from DB + disk. Upload cancel returns to menu without deleting files.</done>
</task>

## Success Criteria
- [ ] Upload flow uses `pending_uploads` DB, not FSMContext
- [ ] Files persist when user navigates away and comes back
- [ ] File list displayed with names after each upload
- [ ] Delete UI shows file picker with per-file delete buttons
- [ ] Physical files deleted from disk when deleted from UI
- [ ] Menu button on upload keyboard returns to main menu
- [ ] All existing tests pass
