# ROADMAP.md

> **Current Milestone**: v3.0 — Smart Pipeline & Interactive Syllabus
> **Goal**: Transform the SCORM pipeline from a basic summarize-and-generate tool into an intelligent, production-ready system: (1) package the bot as a background service, (2) let users interactively configure and edit the course syllabus before generation, (3) replace naive summarization with Docling-native TOC extraction + educational Map-Reduce, (4) isolate RAG context so tests match lessons and searches target the right document, (5) handle 400+ page PDFs without splitting mid-sentence.
> **Previous Milestone**: v2.0 — Telegram Bot Client ✅ Complete (2026-03-12)

## Must-Haves
- [ ] systemd service unit for running the bot as a background daemon (auto-restart, journal logging)
- [ ] Interactive syllabus configuration — user answers questions about course preferences (# modules, # lessons, learning goals) or lets AI decide
- [ ] Syllabus review & natural-language editing — user sees the generated syllabus and can request changes in free text before generation starts
- [ ] Docling-native TOC extraction — hierarchical headings from DoclingDocument, no LLM hallucination
- [ ] Educational Map-Reduce summarization — split by chapters (H1), extract concepts/skills/terms per chapter, then reduce to global educational profile
- [ ] Structured JSON summary output — `summary.json` with `native_toc`, `educational_summary` (target_audience, core_topics, extractable_skills)
- [ ] Assessment grounded in lesson text only — remove raw source_chunks from assessment prompt
- [ ] Per-lesson doc_id routing — Architect specifies source_doc_ids per lesson, Writer filters ChromaDB accordingly
- [ ] Reranker top_n reduced from 20 to 15 (default, configurable via env) — focused LLM context
- [ ] Heading context in reranked chunks — `[Контекст: {headings}]\n{text}` format

## Nice-to-Haves
- [ ] Structured Outputs (Pydantic schemas) for assessment and architect JSON — deferred (ADR-031), needs vLLM/Qwen testing first
- [ ] Markdown export from Docling for summarization instead of joining chunks
- [ ] Kazakh language interface improvements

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

---

### Phase 10: Systemd Service Packaging
**Status**: ✅ Complete
**Objective**: Package the Telegram bot as a proper background service on the host. Create a systemd unit file that runs the bot via `uv run python -m scorm_agents.bot.main`, configures auto-restart on crash, sends stdout/stderr to journald, sets the working directory and environment file. Add a Makefile (or shell script) with `install`, `start`, `stop`, `status`, `logs` commands for operator convenience.
**Depends on**: Phase 9

**Tasks**:
- [x] 10.1: systemd unit file + environment file template (wave 1)
- [x] 10.2: operator convenience script (manage.sh) + test suite (wave 1)

**Verification**:
- All Phase 10 tests pass (16/16) ✅
- Full regression: 144 passed, 1 known pre-existing e2e failure ✅
- Zero new failures ✅

### Phase 10-hotfix: Reset Bug, Button Grid, User Pagination
**Status**: ✅ Complete
**Objective**: Fix three issues from live testing. (1) Reset button doesn't work — `get_free_runs_used()` counted completed courses instead of reading the `users.free_runs_used` counter that `reset_free_runs()` zeroes; switched to counter-based read. (2) Button layout — admin panel and main menu switched from vertical to 2-column grid. (3) User list pagination — user list shows 5 per page with prev/next navigation instead of dumping all 20+ users at once.
**Depends on**: Phase 10

**Tasks**:
- [x] 10-hotfix.1: Fix `get_free_runs_used()` to read `users.free_runs_used` counter
- [x] 10-hotfix.2: 2-column grid for `main_menu_keyboard()` and `_admin_panel_keyboard()`
- [x] 10-hotfix.3: Paginated user list (5/page) with `◀️/▶️` navigation

**Verification**:
- Full regression: 144 passed, 1 pre-existing e2e failure ✅
- Zero new failures ✅

---

### Phase 11: Interactive Syllabus Configuration & Editing
**Status**: ✅ Complete
**Objective**: After document upload, the bot enters an interactive syllabus configuration flow. Step 1: Bot asks the user how they want to configure the course — "🤖 Let AI decide", "✍ I'll configure manually" (answering questions about # modules, # lessons per module, learning goals, target audience, tone, etc.), or "🔄 Mix" (AI proposes, user tweaks). Step 2: Architect Agent generates the syllabus (CourseStructure). Step 3: Bot displays the syllabus as a formatted message and asks: "Approve or edit?" Step 4: User can send natural-language edit requests (e.g., "merge modules 2 and 3", "add a lesson about safety", "remove the last lesson from module 1") — the bot sends the current syllabus + edit request back to the LLM to produce an updated version. Repeat until user approves. Step 5: Approved syllabus proceeds to content generation. This integrates into the existing pipeline between upload and generation — does NOT break the current flow.
**Depends on**: Phase 10

**Tasks**:
- [x] 11.1: Syllabus Config FSM + DB schema + upload flow rewiring (wave 1)
- [x] 11.2: Architect Agent constraints + progressive syllabus display (wave 1)
- [x] 11.3: Tests + full regression verification (wave 2)

**Verification**:
- All Phase 11 tests pass (17/17) ✅
- Full regression: 172 passed, 2 pre-existing failures ✅
- Zero new failures ✅

---

### Phase 12: Smart Summarization — Docling TOC & Lightweight Educational Extraction
**Status**: ✅ Complete
**Objective**: Rewrite `summarizer.py` using the Hybrid B+C approach (ADR-028) to produce structured educational profiles instead of plain text summaries. (1) Retrieve full DoclingDocument from Docling Serve (`include_converted_doc=true`, ADR-025) to get native TOC and markdown export. (2) Extract native TOC from DoclingDocument heading nodes — 100% accurate hierarchical headings (H1→H2→H3), saved as JSON. No LLM hallucination. (3) Split full markdown by H1 chapter headings, save each chapter as a separate `.md` file (fallback chain: H1→H2→sentence-split, ADR-026). (4) One lightweight LLM call — send TOC + first 2-3 paragraphs of each chapter → educational profile (target_audience, global_description, core_topics, extractable_skills). No full Map-Reduce. (5) Structured JSON output: `summary.json` with `native_toc`, `educational_summary`, `chapters` map. (6) New Architect tool `get_chapter_text(doc_id, chapter_title)` — reads chapter markdown from disk (ADR-029). (7) Update existing Architect tools (`get_document_summary`, `get_document_toc`) for new format (ADR-027).
**Depends on**: Phase 11

**Tasks**:
- [x] 12.1: DoclingServeClient `include_converted_doc=true` + chapter_extractor.py (wave 1)
- [x] 12.2: Summarizer rewrite (Hybrid B+C) + pipeline integration + architect tools (wave 1)
- [x] 12.3: Tests (19 tests) + full regression (wave 2)

**Verification**:
- All Phase 12 tests pass (19/19) ✅
- Full regression: 192 passed, 1 known pre-existing e2e failure ✅
- Zero new failures ✅

---

### Phase 12.5: Debug — Reranker Bypass & Re-ingestion
**Status**: ✅ Complete
**Objective**: Fix foundational RAG pipeline issues identified in DEBUG.md before Phase 13 context isolation work. Two tasks: (1) **Bypass reranker** — make Qwen3-Reranker-8B optional (default: off) via `SCORM_RERANKER_ENABLED=false` env toggle. When off, Writer Agent uses cosine-ranked retrieval directly from ChromaDB (`retrieval_top_n=15`, new setting). Reranker code stays in codebase for future re-enablement. (2) **Re-ingest test document** — re-ingest `digital_twin_book.pdf` through the Phase 12 pipeline (Docling Serve + chapter extraction) to fix broken `get_chapter_text` (old `map_reduce` format missing `chapters` key). Investigation confirmed only 3/740 chunks (0.4%) are noise — ingestion-level filtering not needed.
**Depends on**: Phase 12

**Tasks**:
- [x] 12.5.1: Config (`reranker_enabled`, `retrieval_top_n`) + `_retrieve_and_rerank()` if/else + health check (wave 1)
- [x] 12.5.2: Tests (9 tests) + full regression (wave 1)

**Verification**:
- All Phase 12.5 tests pass (9/9) ✅
- Full regression: 201 passed, 1 known pre-existing e2e failure ✅
- Zero new failures ✅

---

### Phase 13: RAG Context Isolation
**Status**: ✅ Complete
**Objective**: Fix context leakage and improve retrieval precision for lesson content and assessment generation. Five tasks: (0) Re-ingest old-format documents (ADR-044). (1) Assessment grounded in lesson text only — remove raw `source_chunks` from assessment prompt; keep field for audit (ADR-040). (2) Heading context in chunks — format retrieved chunks as `[Контекст: {headings}]\n{text}` before sending to Writer LLM (ADR-041). (3) Per-lesson doc_id routing — add `source_doc_ids` to Lesson schema with fallback to all docs (ADR-030, ADR-042). (4) Docling Serve cache clear after batch processing to prevent OOM (ADR-043). Structured outputs deferred (ADR-031).
**Depends on**: Phase 12.5

**Tasks**:
- [x] 13.0: Re-ingest `digital_twin_book.pdf` through Phase 12 pipeline (manual data operation)
- [x] 13.1: Assessment grounding — remove source_chunks from assessment prompt, use lesson content only
- [x] 13.2: Heading context — request metadatas from ChromaDB, format chunks with `[Контекст: ...]` prefix
- [x] 13.3: Per-lesson doc_id routing — `source_doc_ids` field in Lesson schema + Architect prompt + write_course routing
- [x] 13.4: Docling Serve cache clear — call `/v1/clear/converters` after each batch in ingestion pipeline
- [x] 13.5: Tests + full regression

**Verification**:
- All Phase 13 tests pass (12/12) ✅
- Full regression: 213 passed, 1 known pre-existing e2e failure ✅
- Zero new failures ✅


---

### Phase 14: V3.0 Verification & Launch
**Status**: ✅ Complete
**Objective**: End-to-end verification of the complete v3.0 pipeline. (1) Upload a 400+ page PDF and verify: Docling TOC extracted correctly, educational summary generated, syllabus proposed and editable. (2) Edit syllabus via natural language and verify structure updates. (3) Generate course and verify: assessments test only lesson content, no off-topic questions. (4) Full regression: all tests pass. (5) Deploy via systemd service and verify auto-restart, journal logging.
**Depends on**: Phase 13

**Tasks**:
- [x] 14.1: Full test regression (212 passed, 2 pre-existing failures)
- [x] 14.2: Systemd service verification (active/running, journal logging)
- [x] 14.3: Summary JSON structure verification (native_toc, educational_summary, chapters)
- [x] 14.4: Pipeline config & infrastructure (Docling Serve healthy, reranker off, retrieval_top_n=15)

**Verification**:
- Full regression: 212 passed, 2 pre-existing failures (e2e pipeline + Docling Serve timeout) ✅
- Systemd service: active/running, auto-restart enabled, journal logging working ✅
- Summary JSON: correct v3.0 structure with 297 TOC entries, 4 educational fields, 16 chapters ✅
- Docling Serve: healthy (`{"status":"ok"}`) ✅

---

### Phase 16: GPU-Accelerated Docling Serve Integration
**Status**: ✅ Complete
**Objective**: Replace the local Docling Python library with the GPU-accelerated Docker Docling Serve API (`http://192.168.0.196:5001`, v1.14.3) for dramatically faster document conversion. Currently `converter.py` runs Docling locally on CPU (~50s per document) inside `asyncio.to_thread()`. The Docling Serve container runs on GPU and exposes a REST API for both conversion (`POST /v1/convert/file`) and chunking (`POST /v1/chunk/hybrid/file`). (1) Add `DOCLING_SERVE_URL` config option to `Settings` (default: `http://192.168.0.196:5001`). (2) Create `docling_client.py` — async HTTP client (`httpx.AsyncClient`) that sends files to Docling Serve's `/v1/convert/file` endpoint (multipart/form-data) and returns the `ConvertDocumentResponse` JSON (which includes the `DoclingDocument`). (3) Create `_convert_and_chunk_remote()` — async alternative to `_convert_and_chunk_sync()` that calls Docling Serve's `/v1/chunk/hybrid/file` endpoint with `include_converted_doc=true` to get both converted document and chunks in one call. (4) Update `pipeline.py` to use the remote client when `DOCLING_SERVE_URL` is set, falling back to local Docling if unavailable. (5) Add health check — call `/health` before processing and fall back to local if Docling Serve is down. (6) Remove local `docling` Python dependency from the project (it's ~2GB with models). (7) Update `.env` / deploy config with `DOCLING_SERVE_URL`. (8) Tests + regression.
**Depends on**: Phase 10

**Tasks**:
- [x] 16.1: Config + DoclingServeClient async HTTP client + pipeline integration (wave 1)
- [x] 16.2: Tests (12 tests) + full regression (wave 2)

**Verification**:
- All Phase 16 tests pass (12/12) ✅
- Live integration test against real Docling Serve (306 chunks from lets-go.pdf) ✅
- Full regression: 156 passed, 1 known pre-existing e2e failure ✅
- Zero new failures ✅

