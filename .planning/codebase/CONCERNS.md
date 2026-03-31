# Codebase Concerns

**Analysis Date:** 2026-03-31

## Tech Debt

**Broad Exception Handling:**
- Issue: Multiple instances of bare `except Exception:` or overly broad exception catching that can mask bugs
- Files:
  - `src/scorm_agents/cli.py:182` - `except Exception as e` in main CLI error handling
  - `src/scorm_agents/ingestion/pipeline.py:152` - Heading classification fallback
  - `src/scorm_agents/ingestion/pipeline.py:245` - Docling Serve health check fallback
  - `src/scorm_agents/ingestion/chapter_extractor.py:78` - TOC extraction fallback
  - `src/scorm_agents/tracing.py:44` - Langfuse handler initialization
  - `src/scorm_agents/bot/pipeline_runner.py:406` - Syllabus display error suppression
- Impact: Silent failures make debugging difficult; errors may go unnoticed
- Fix approach: Use specific exception types; log at appropriate levels; fail fast where possible

**Type Suppression:**
- Issue: Extensive use of `# type: ignore` comments (35+ instances) indicating type safety gaps
- Files: 
  - `src/scorm_agents/bot/db.py` - Multiple `lastrowid` type ignores
  - `src/scorm_agents/bot/handlers/*.py` - Telegram message type ignores
  - `src/scorm_agents/bot/main.py:85-86` - Dynamic attribute assignment
- Impact: Reduced type safety; potential runtime errors not caught by mypy
- Fix approach: Add proper type annotations; use TypedDict or dataclasses for dynamic attributes

**Mixed Output Patterns:**
- Issue: Print statements used alongside logging in evaluation modules
- Files:
  - `src/scorm_agents/evaluation/golden.py:149,195,225,272-306` - Direct print statements
  - `src/scorm_agents/evaluation/baseline.py:179-208` - Direct print statements
  - `src/scorm_agents/progress.py:174-221` - Print in console reporter
- Impact: Inconsistent output handling; breaks structured logging
- Fix approach: Use logging framework exclusively; add structured formatters

**Empty Return Patterns:**
- Issue: Functions return empty collections/None on failure instead of raising
- Files:
  - `src/scorm_agents/writer/agent.py:116,165` - Returns `[]` on retrieval failure
  - `src/scorm_agents/evaluation/golden.py:76,150` - Returns `[]` on validation failure  
  - `src/scorm_agents/evaluation/harness.py:195` - Returns `{}` on harness failure
  - `src/scorm_agents/tracing.py:24,30,46,55,60,70` - Returns `None` on trace failures
- Impact: Silent failures; downstream code must handle empty results defensively
- Fix approach: Raise domain-specific exceptions; let callers decide on handling

**Large Module Sizes:**
- Issue: Several modules exceed recommended 400 lines, indicating potential SRP violations
- Files:
  - `src/scorm_agents/bot/handlers/upload.py` - 830 lines (handles upload flow + config + job creation)
  - `src/scorm_agents/bot/db.py` - 628 lines (multiple domain models in one file)
  - `src/scorm_agents/ingestion/summarizer.py` - 495 lines (single-shot + map-reduce logic)
  - `src/scorm_agents/ingestion/pipeline.py` - 426 lines (orchestration + classification)
  - `src/scorm_agents/ingestion/chapter_extractor.py` - 363 lines (extraction + markdown splitting)
- Impact: Reduced maintainability; harder to test; merge conflicts
- Fix approach: Extract cohesive modules; use composition over large classes

**Unawaited Async Tasks:**
- Issue: `asyncio.create_task` used for fire-and-forget operations without task tracking
- Files:
  - `src/scorm_agents/bot/pipeline_runner.py:192,197,218,225` - Telegram message updates
- Impact: Tasks may fail silently; potential memory leaks from uncollected exceptions
- Fix approach: Use `TaskGroup` or track tasks for proper cleanup; add error handlers

## Known Bugs

**BUG-2 Reference:**
- Issue: Referenced in `src/scorm_agents/ingestion/pipeline.py:76` - chapter building from chunks
- Current Fix: `_chapters_from_chunks()` function implements workaround
- Files: `src/scorm_agents/ingestion/pipeline.py:75-95`
- Risk: Low - appears resolved but historical issue

**TelegramBadRequest Handling:**
- Issue: Repetitive try/except blocks for "message is not modified" error across bot handlers
- Files: 
  - `src/scorm_agents/bot/handlers/upload.py:114-124,326-342,376-390, etc.` (20+ instances)
- Pattern: Same 6-line pattern repeated throughout
- Fix approach: Extract utility function for safe message editing

**Architect Recursion Limit:**
- Issue: Agent can hit recursion limit when reading documents exhaustively
- Files: `src/scorm_agents/architect/agent.py:196-209`
- Current mitigation: Configurable `architect_recursion_limit` (default 30)
- Risk: Medium - user can increase limit, but root cause is agent behavior

## Security Considerations

**File Path Injection:**
- Risk: User-controlled filenames used in filesystem operations
- Files:
  - `src/scorm_agents/bot/handlers/upload.py:253-255` - Download path construction
  - `src/scorm_agents/bot/handlers/upload.py:521-534` - File cleanup logic
- Current mitigation: Telegram file_name is used, but no sanitization
- Recommendation: Sanitize filenames; validate against path traversal (`../`)

**ZIP Bomb Risk:**
- Risk: No size validation on uploaded documents before processing
- Files: `src/scorm_agents/bot/handlers/upload.py:230-236` - Only checks Telegram limit (20MB)
- Impact: Large files can exhaust memory during Docling conversion
- Recommendation: Add configurable size limits per processing stage

**Database Injection:**
- Risk: SQL injection via f-string query building in dynamic updates
- Files: `src/scorm_agents/bot/db.py:256-266` - `update_job_status()` builds dynamic SQL
- Current mitigation: Only column names are interpolated (controlled strings), values use parameters
- Recommendation: Validate column names against allowlist; add tests

**Environment Variable Exposure:**
- Risk: Secrets may be logged in Langfuse initialization
- Files: `src/scorm_agents/tracing.py:34-37` - Sets env vars for Langfuse
- Recommendation: Audit that these values aren't logged

## Performance Bottlenecks

**Document Processing Memory:**
- Problem: Large documents (>100 pages) can cause memory pressure
- Files:
  - `src/scorm_agents/ingestion/summarizer.py:156-160` - 320K char truncation guard (80K tokens)
  - `src/scorm_agents/ingestion/pipeline.py:75-95` - Full text reconstruction from chunks
- Cause: Text held in memory during TOC extraction, chunking, and summarization
- Improvement path: Stream processing; process chapters independently

**ChromaDB Batch Size:**
- Current: Fixed 500 chunk batch size in `src/scorm_agents/ingestion/store.py:39`
- Risk: May be suboptimal for very large documents (1000+ chunks)
- Recommendation: Make configurable based on embedding vector size

**Langfuse OpenTelemetry Context Deadlock:**
- Problem: Shared Langfuse handler causes deadlock in parallel LangGraph coroutines
- Files: `src/scorm_agents/pipeline.py:81-85` (workaround), `src/scorm_agents/pipeline.py:99-136`
- Current fix: Per-lesson handler creation and manual flush
- Risk: Medium - workaround is complex and fragile

**Synchronous File Operations:**
- Problem: File I/O in async context without executor
- Files:
  - `src/scorm_agents/bot/pipeline_runner.py:387,422-426` - JSON file writes
  - `src/scorm_agents/ingestion/pipeline.py:108` - Chunk JSON saving
  - `src/scorm_agents/scorm/packager.py:90,117` - ZIP and HTML creation
- Impact: Blocks event loop during file operations
- Improvement path: Use `aiofiles` or `asyncio.to_thread()` for disk I/O

## Fragile Areas

**LLM JSON Parsing:**
- Problem: Relies on regex to extract JSON from LLM responses
- Files:
  - `src/scorm_agents/architect/agent.py:229-265` - `_parse_course_structure()` with sanitization
  - `src/scorm_agents/assessment/agent.py:173-184` - Assessment JSON parsing
  - `src/scorm_agents/ingestion/summarizer.py:419-454` - Educational profile parsing
- Fragility: Multiple fallback regex patterns; trailing comma removal; comment stripping
- Safe modification: Add pydantic validation; provide explicit JSON schema in prompts
- Test coverage: Unit tests exist but edge cases (malformed JSON) may be under-tested

**Docling Serve Polling:**
- Problem: Infinite polling loop with no overall timeout
- Files: `src/scorm_agents/ingestion/docling_client.py:152-189`
- Current behavior: Polls every 5 seconds until task completes
- Risk: Task stuck in "processing" state causes infinite loop
- Mitigation: Add maximum poll duration (e.g., 10 minutes)

**Chapter Extraction Fallback Chain:**
- Problem: Multiple fallback layers can mask document parsing issues
- Files: `src/scorm_agents/ingestion/chapter_extractor.py:35-91`
- Fallback order: Native TOC → Raw JSON → Chunk headings
- Risk: Silent degradation; user unaware of lower-quality extraction
- Safe modification: Add warnings when fallbacks activate

**Reranker Bypass Mode:**
- Problem: Cosine-ranked fallback has different quality characteristics
- Files: `src/scorm_agents/writer/agent.py:140-179`
- Default: `reranker_enabled: False` in `config.py:39`
- Risk: Quality degradation without user awareness
- Mitigation: Add quality monitoring; consider enabling by default

**Vector Store Reset:**
- Problem: `reset()` method deletes entire collection without confirmation
- Files: `src/scorm_agents/ingestion/store.py:100-106`
- Risk: Accidental data loss
- Safe modification: Add confirmation parameter; soft delete option

## Scaling Limits

**Job Queue:**
- Current: Single worker processes jobs sequentially
- Files: `src/scorm_agents/bot/queue.py:47` - Single `_worker_task`
- Limit: One job processed at a time regardless of system capacity
- Scaling path: Make worker count configurable; add job priority levels

**Database Concurrency:**
- Current: SQLite with WAL mode (`src/scorm_agents/bot/db.py:97`)
- Limit: Single writer; may bottleneck with high user counts
- Scaling path: Connection pooling; consider PostgreSQL for high load

**Telegram Rate Limiting:**
- Current: 3-second throttle in `TelegramReporter` (`src/scorm_agents/bot/pipeline_runner.py:81`)
- Limit: 30 edits per minute per chat; may hit limits with fast pipelines
- Scaling path: Adaptive throttling; batch status updates

**File Descriptor Limits:**
- Risk: Large ZIP creation may exhaust file handles
- Files: `src/scorm_agents/scorm/packager.py:128-131` - Opens all lesson files simultaneously
- Scaling path: Stream ZIP creation; use temporary file for large packages

## Dependencies at Risk

**Docling Version Sensitivity:**
- Risk: TOC extraction depends on Docling internal JSON structure
- Files: `src/scorm_agents/ingestion/chapter_extractor.py:52-79,287-293`
- Impact: Docling upgrades may break TOC extraction
- Migration plan: Pin Docling version; add integration tests for upgrade validation

**LangGraph/LangChain API Changes:**
- Risk: Uses `create_react_agent()` and Send API which are newer features
- Files: `src/scorm_agents/architect/agent.py:184`, `src/scorm_agents/pipeline.py:213`
- Migration plan: Monitor changelogs; pin minor versions

**Qwen Model Availability:**
- Risk: Hardcoded model names in config
- Files: `src/scorm_agents/config.py:22,31,36`
- Migration plan: Make model names fully configurable; add model capability detection

## Missing Critical Features

**Job Cancellation:**
- Gap: Cooperative cancellation exists but no timeout-based cancellation
- Files: `src/scorm_agents/bot/pipeline_runner.py:317-321`
- Impact: Long-running jobs (e.g., LLM timeouts) cannot be force-cancelled
- Priority: Medium

**Health Check Coverage:**
- Gap: No health endpoint for bot or pipeline services
- Current: Only CLI `health` command checks vLLM services
- Impact: Deployment monitoring difficult
- Priority: Low

**Content Validation:**
- Gap: No validation that generated content actually covers learning objectives
- Files: Assessment validation exists (`src/scorm_agents/assessment/agent.py:58-77`) but not content
- Impact: Quality assurance gap
- Priority: Medium

## Test Coverage Gaps

**Error Path Testing:**
- Gap: Broad exception handlers make error testing difficult
- Files: See "Broad Exception Handling" section
- Risk: Error handling code may have bugs that only surface in production
- Priority: High

**Bot Handler Testing:**
- Gap: Complex state machine in upload.py (830 lines) likely under-tested
- Files: `src/scorm_agents/bot/handlers/upload.py`
- Risk: State transition bugs in multi-step flows
- Priority: High

**Concurrency Testing:**
- Gap: Race conditions in job queue and progress reporting
- Files: `src/scorm_agents/bot/queue.py`, `src/scorm_agents/bot/pipeline_runner.py`
- Risk: Heisenbugs under load
- Priority: Medium

---

*Concerns audit: 2026-03-31*
