# ROADMAP.md

> **Current Milestone**: v2.0 — Telegram Bot Client
> **Goal**: Deliver a Telegram bot that lets users register, upload documents, generate SCORM courses via LLM-guided conversation, and receive the ZIP — 1 free run, then "contact us" for more.
> **Previous Milestone**: v1.1 — Observability & UX ✅ Complete (2026-03-11)

## Must-Haves
- [ ] Docker containerization (Dockerfile + docker compose for the bot service)
- [ ] Telegram bot (`@digitalegiz_lms_bot`) with Rus/Kaz interface
- [ ] User registration with phone number via Telegram contact sharing
- [ ] SQLite database for users, sessions, course history
- [ ] LLM-powered conversational layer (onboarding, goal elicitation, structure review, FAQ)
- [ ] Token streaming responses via Qwen3.5-122B
- [ ] Persistent conversation memory across sessions
- [ ] Document upload directly in Telegram chat (multi-file → one course)
- [ ] Task queue for sequential pipeline execution (no parallel SCORM generation — prevents vLLM/resource collapse)
- [ ] Async queue processing with progress updates in chat
- [ ] Configurable concurrency limit (default: 1 — sequential queue)
- [ ] SCORM ZIP delivery directly in Telegram
- [ ] Free tier: 1 successful pipeline run, then "contact us" (phone/email)
- [ ] Inline keyboard navigation (📚 Create Course, 📊 My Courses, ❓ Help)
- [ ] Notification when course is ready
- [ ] Admin commands (user listing, usage stats, course logs)

## Nice-to-Haves
- [ ] Kazakh language interface (can start with Russian, add Kaz later)
- [ ] Inline course preview before full generation
- [ ] Course quality rating after delivery

## Phases

### Phase 1: Bot Foundation & Registration
**Status**: ✅ Complete
**Objective**: Set up the Telegram bot skeleton using `aiogram 3` inside a Docker container (Dockerfile + docker compose). SQLite database schema (users, courses, conversations), registration flow with contact sharing, and basic command handlers (/start, /help, /menu). Inline keyboard navigation scaffold. The bot connects to the host's vLLM and ChromaDB services via Docker networking.

### Phase 2: LLM Conversational Layer
**Status**: ✅ Complete
**Objective**: Build a LangGraph-powered conversational agent for the bot. Integrate Qwen3.5-122B with token streaming to Telegram. Implement persistent conversation memory (SQLite-backed). Support onboarding wizard, goal elicitation, course structure review, and FAQ — all in Russian/Kazakh. Route commands vs. free-text to the appropriate handler.

### Phase 3: Document Upload & Pipeline Integration
**Status**: ✅ Complete
**Objective**: Handle multi-file document uploads in Telegram chat (PDF, DOCX, PPTX). Download files, enqueue SCORM pipeline jobs into a **task queue** (asyncio.Queue or similar). Jobs execute **sequentially** (one at a time) to prevent vLLM/ChromaDB resource collapse under concurrent load. Send real-time progress updates to the user's chat via queue position and pipeline stage callbacks. Track course generation jobs and queue status in SQLite.

### Phase 4: Course Delivery & Free Tier
**Status**: ✅ Complete
**Objective**: Deliver the generated SCORM ZIP directly in Telegram when the pipeline completes. Implement free-tier tracking (1 successful run per user). After the free run, show "contact us" info (phone/email) instead of generating. Build "My Courses" history view. Notify users when their course is ready.

### Phase 5: Admin Commands & Polish
**Status**: ✅ Complete
**Objective**: Implement admin-only Telegram commands: user listing, usage stats, course generation logs, user management. Polish inline keyboards, error handling, edge cases, and UX. Ensure graceful handling of Telegram file size limits, failed pipelines, and concurrent users.

### Phase 5-hotfix: Admin Limits, Edit-in-Place, Contacts
**Status**: ✅ Complete
**Objective**: Admin bypass for free-tier limits. Per-user limit reset from admin panel. Contact info update to @alikhan_amirkhan. Fix edit-in-place bug (TelegramBadRequest "message is not modified" handling).

### Phase 6: E2E Testing & Launch
**Status**: ✅ Complete
**Objective**: Full end-to-end testing of the complete flow: registration → onboarding → upload → generation → delivery. Multi-user concurrency testing. Edge case testing (large files, bad formats, mid-generation cancellation). Final polish and deploy.

---

### Phase 7: Critical — Event Loop Blocking & Pipeline UX
**Status**: ✅ Complete
**Objective**: Fix critical bug: `convert_document()` (Docling) runs synchronously inside `ingest_documents()`, blocking the entire asyncio event loop for ~50 seconds per document. This freezes the bot for ALL users — no messages, callbacks, or updates are processed. Causes `TelegramBadRequest: query is too old` when stale callback queries are finally handled. Fix: (1) wrap CPU-bound Docling calls in `asyncio.to_thread()` to unblock the event loop, (2) send an immediate "⏳ Подготовка..." progress message from pipeline_runner before ingestion starts, (3) add try/except for stale `callback.answer()` calls in upload handler. Suppress noisy docling INFO logs.
**Depends on**: Phase 6

**Tasks**:
- [x] 7.1: asyncio.to_thread() for Docling convert+chunk + immediate progress message (wave 1)
- [x] 7.2: safe_callback_answer utility + Docling log suppression (wave 1)
- [x] 7.3: Tests + full regression verification (wave 2)

**Verification**:
- All existing tests pass, new Phase 7 tests pass, no regressions

---

### Phase 8: Navigation, Upload Flow & State Management
**Status**: ✅ Complete
**Objective**: Major UX overhaul based on live testing. Issues: (1) No exit/back buttons — admin panel, Мои курсы, upload flow all lack a way to return to main menu, cluttering the chat. (2) Upload files are lost when user navigates away and comes back — files should persist until course is created. (3) No file list/delete UI — user can't see which files are loaded or remove unwanted ones. (4) Commands (/help, /admin) don't work properly during upload state — bot stays in upload mode and shows upload prompts instead of the command result. Fix: add "◀ Назад" / "🏠 Меню" buttons to ALL screens (admin, courses, upload), implement persistent file storage per user session (survive navigation), add uploaded file list with delete buttons, make commands (/start, /help, /admin, /menu) break out of any FSM state and respond correctly.
**Depends on**: Phase 7

**Tasks**:
- [x] 8.1: Persistent uploads DB + global command breakout (wave 1)
- [x] 8.2: Upload flow rewrite — file list, delete UI, persistent storage (wave 1)
- [x] 8.3: Admin menu buttons + Phase 8 test suite (wave 2)

**Verification**:
- All existing tests pass, new Phase 8 tests pass, zero regressions

---

### Phase 8-hotfix: Duplicate Processing, Concurrency Guard, Exit Button
**Status**: ✅ Complete
**Objective**: Fix three bugs from live testing. (1) Duplicate file processing — `discover_documents()` uses recursive glob `**/*{ext}`, picking up stale files in subdirectories; switch to non-recursive `*{ext}`. (2) Concurrent course generation — user can start a new course while one is already generating; add active-job guard in `cb_start_upload` with "⏳ already generating" message + close button. (3) No exit button — main menu has no dismiss option; add "❌ Закрыть" button that deletes the message.
**Depends on**: Phase 8

**Tasks**:
- [x] 8-hotfix.1: Non-recursive `discover_documents()` in `converter.py`
- [x] 8-hotfix.2: `get_user_active_jobs()` DB function + guard in `upload.py`
- [x] 8-hotfix.3: "❌ Закрыть" button in `keyboards.py` + handler in `commands.py`
- [x] 8-hotfix.4: Tests + regression verification

**Verification**:
- Upload 1 file → only 1 `detected formats` log entry ✅
- Tap "Создать курс" while generating → blocked with message ✅
- Main menu "❌ Закрыть" → message deleted ✅
- All existing tests pass ✅ (113 passed, 1 pre-existing failure)

---

### Phase 9: Admin Real-time Dashboard
**Status**: ✅ Complete
**Objective**: Give admins visibility into what's happening right now. Current admin panel only shows static user lists and stats. Needed: (1) Live queue status — who's generating, what's in queue, queue position. (2) Active job progress — current pipeline stage, elapsed time. (3) Job history with error details. (4) Ability to cancel/restart stuck jobs. Admin panel should auto-refresh or update on demand.
**Depends on**: Phase 8

**Tasks**:
- [x] 9.1: JobTracker singleton + cooperative cancellation + DB queries + docs_dir cleanup fix (wave 1)
- [x] 9.2: Dashboard admin screens — live queue, job detail, cancel/restart (wave 1)
- [x] 9.3: Tests + full regression verification (wave 2)

**Verification**:
- All Phase 9 tests pass (15/15) ✅
- Full regression: 128 passed, 1 known pre-existing e2e failure ✅
- Zero new failures ✅
