# Codebase Concerns

**Analysis Date:** 2025-03-31

## Tech Debt

**Broad Exception Handling:**
- Issue: Multiple instances of bare `except Exception:` or overly broad exception catching that can mask bugs
- Files:
  - `src/scorm_agents/cli.py:182` - `except Exception as e` in main CLI error handling
  - `src/scorm_agents/ingestion/pipeline.py:224,340,516,524` - Multiple fallback handlers
  - `src/scorm_agents/ingestion/chapter_extractor.py:78,293` - TOC extraction fallback
  - `src/scorm_agents/tracing.py:44,68` - Langfuse handler initialization
  - `src/scorm_agents/bot/pipeline_runner.py:158,183,459,520,549,574` - Error suppression
  - `src/scorm_agents/bot/handlers/structure.py:128,161,341` - Telegram handler fallbacks
  - `src/scorm_agents/bot/queue.py:102,108` - Queue worker error handling
- Impact: Silent failures make debugging difficult; errors may go unnoticed
- Fix approach: Use specific exception types; log at appropriate levels; fail fast where possible

**Type Suppression:**
- Issue: Extensive use of `# type: ignore` comments (35+ instances) indicating type safety gaps
- Files: 
  - `src/scorm_agents/bot/db.py` - Multiple `lastrowid` type ignores
  - `src/scorm_agents/bot/handlers/*.py` - Telegram message type ignores (union-attr errors)
- Impact: Reduced type safety; potential runtime errors not caught by mypy
- Fix approach: Add proper type annotations; use TypedDict or dataclasses for dynamic attributes

**Empty Return Patterns:**
- Issue: Functions return empty collections/None on failure instead of raising
- Files:
  - `src/scorm_agents/writer/agent.py:116,165` - Returns `[]` on retrieval failure
  - `src/scorm_agents/evaluation/golden.py:76,150` - Returns `[]` on validation failure  
  - `src/scorm_agents/evaluation/harness.py:195` - Returns `{}` on harness failure
  - `src/scorm_agents/tracing.py:24,30,46,55,60,70` - Returns `None` on trace failures
  - `src/scorm_agents/translations/__init__.py:54` - Returns `None` for missing translations
- Impact: Silent failures; downstream code must handle empty results defensively
- Fix approach: Raise domain-specific exceptions; let callers decide on handling

**Large Handler Files with High Complexity:**
- Issue: Monolithic handler files mixing UI, DB, and business logic
- Files:
  - `src/scorm_agents/bot/handlers/structure.py` - 1,215 lines
  - `src/scorm_agents/bot/handlers/upload.py` - 925 lines
  - `src/scorm_agents/bot/db.py` - 768 lines
- Impact: Hard to maintain, test, and reason about; single file changes risk cascade failures
- Fix approach: Decompose into service modules, separate UI logic from business logic

**Mixed Output Patterns:**
- Issue: Print statements used alongside logging in evaluation modules
- Files:
  - `src/scorm_agents/evaluation/golden.py:149,195,225,272-306` - Direct print statements
  - `src/scorm_agents/evaluation/baseline.py:179-208` - Direct print statements
- Impact: Inconsistent output handling; breaks structured logging
- Fix approach: Use logging framework exclusively; add structured formatters

**Incomplete/Fallback Code in Renderer:**
- Issue: `try/except/pass` pattern in `_lesson_index_from_prev_file()` with empty pass bodies
- Files: `src/scorm_agents/scorm/renderer.py:221-223`
- Impact: Navigation "Lesson X of Y" uses approximate (incorrect) numbering in edge cases
- Fix approach: Pass full structure context to renderer or compute indices correctly in packager

**Deprecated Migration Function Still Present:**
- Issue: `_migrate_add_language_column()` marked deprecated but still in codebase
- Files: `src/scorm_agents/bot/db.py:661-673`
- Impact: Confusing for future maintainers; should be removed or clearly marked as DO NOT USE
- Fix approach: Remove deprecated function, reference migration #1 in `migrations.py` in docs only

**TODO Comment for Cleanup:**
- Issue: Unresolved TODO for database cleanup
- Files: `src/scorm_agents/bot/handlers/structure.py:999`
- Impact: Unclear if proposed structure cleanup is implemented elsewhere or missing
- Fix approach: Investigate if cleanup is handled in `_create_and_enqueue_job_from_state()` or add it

## Known Bugs

**BUG-2 Reference (Fixed):**
- Issue: Referenced in `src/scorm_agents/ingestion/pipeline.py:152` - chapter building from chunks
- Current Fix: `_chapters_from_chunks()` function implements workaround
- Files: `src/scorm_agents/ingestion/pipeline.py:152`
- Risk: Low - appears resolved but historical issue documented

**TelegramBadRequest Handling:**
- Issue: Repetitive try/except blocks for "message is not modified" error across bot handlers
- Files: 
  - `src/scorm_agents/bot/handlers/upload.py` (20+ instances of similar patterns)
  - `src/scorm_agents/bot/handlers/structure.py:125-129,158-162,188-194`
- Pattern: Same 6-line pattern repeated throughout
- Fix approach: Extract utility function for safe message editing; distinguish between "not modified" (ok to ignore) and other errors

**Architect Recursion Limit:**
- Issue: Agent can hit recursion limit when reading documents exhaustively
- Files: `src/scorm_agents/config.py:83` (`architect_recursion_limit: int = 30`)
- Current mitigation: Configurable limit with default of 30
- Risk: Medium - user can increase limit, but root cause is agent behavior

**Silent Failures on File Operations:**
- Issue: `OSError` exceptions caught and silently ignored in file cleanup
- Files: `src/scorm_agents/bot/handlers/structure.py:537,605`, `src/scorm_agents/bot/handlers/upload.py:135,139,595`
- Impact: File deletion failures go unnoticed; temp files may accumulate
- Fix approach: Log at warning level, consider if silent failure is intentional

## Security Considerations

**File Path Injection:**
- Risk: User-controlled filenames used in filesystem operations
- Files:
  - `src/scorm_agents/bot/handlers/upload.py` - Download path construction
  - `src/scorm_agents/bot/handlers/structure.py` - Guidance file handling
- Current mitigation: Telegram file_name is used, but no sanitization
- Recommendation: Sanitize filenames; validate against path traversal (`../`)

**ZIP Bomb Risk:**
- Risk: No size validation on uploaded documents before processing
- Files: `src/scorm_agents/bot/handlers/upload.py` - Only checks Telegram limit (20MB)
- Impact: Large files can exhaust memory during Docling conversion
- Recommendation: Add configurable size limits per processing stage

**Database Injection:**
- Risk: SQL injection via dynamic query building in updates
- Files: `src/scorm_agents/bot/db.py` - Dynamic column updates
- Current mitigation: Column names are controlled strings, values use `?` placeholders
- Recommendation: Validate column names against allowlist; add tests for injection paths

**YAML Loading:**
- Status: `yaml.safe_load()` is used properly in `translations/__init__.py:32`
- No vulnerability detected

## Performance Bottlenecks

**Document Processing Memory:**
- Problem: Large documents (>100 pages) can cause memory pressure
- Files:
  - `src/scorm_agents/ingestion/summarizer.py` - 320K char truncation guard (80K tokens)
  - `src/scorm_agents/ingestion/pipeline.py` - Full text reconstruction from chunks
- Cause: Text held in memory during TOC extraction, chunking, and summarization
- Improvement path: Stream processing; process chapters independently

**ChromaDB Batch Size:**
- Current: Fixed batch operations without explicit limits
- Files: `src/scorm_agents/ingestion/store.py`
- Risk: May be suboptimal for very large documents (1000+ chunks)
- Recommendation: Make configurable based on embedding vector size

**Langfuse OpenTelemetry Context Deadlock:**
- Problem: Shared Langfuse handler causes deadlock in parallel LangGraph coroutines
- Files: `src/scorm_agents/pipeline.py:88-93` (workaround documented)
- Current fix: Per-lesson handler creation and manual flush
- Risk: Medium - workaround is complex and fragile; no observability for parallel processing

**Synchronous File Operations:**
- Problem: File I/O in async context without executor
- Files:
  - `src/scorm_agents/bot/pipeline_runner.py` - JSON file writes
  - `src/scorm_agents/ingestion/pipeline.py` - Chunk JSON saving
  - `src/scorm_agents/scorm/packager.py` - ZIP and HTML creation
- Impact: Blocks event loop during file operations
- Improvement path: Use `aiofiles` or `asyncio.to_thread()` for disk I/O

**Long Pipeline Timeout:**
- Issue: 30-minute timeout (18000 seconds) for entire pipeline
- Files: `src/scorm_agents/config.py:31`
- Impact: Users wait long periods; potential timeouts on slow LLMs
- Improvement path: Implement chunked processing with progress updates

**Docling Serve Polling:**
- Problem: Fixed 5-second polling interval with no overall timeout
- Files: `src/scorm_agents/ingestion/docling_client.py:152-189`
- Current behavior: Polls every 5 seconds until task completes
- Risk: Task stuck in "processing" state causes infinite loop
- Mitigation: Add maximum poll duration (e.g., 10 minutes)

## Scalability Limitations

**Job Queue:**
- Current: Single worker processes jobs sequentially
- Files: `src/scorm_agents/bot/config.py:50` - `queue_workers: int = 1` with comment "keep at 1 to prevent vLLM collapse"
- Limit: One job processed at a time regardless of system capacity
- Scaling path: Make worker count configurable; add queue sharding; implement vLLM load balancing

**Database Concurrency:**
- Current: SQLite with async wrapper
- Files: `src/scorm_agents/bot/db.py` (multiple functions)
- Limit: Single writer; not suitable for multi-instance deployment
- Scaling path: Connection pooling; migrate to PostgreSQL for high load

**Telegram Rate Limiting:**
- Current: 3-second throttle in `TelegramReporter` (`src/scorm_agents/bot/pipeline_runner.py:82`)
- Limit: 30 edits per minute per chat; may hit limits with fast pipelines
- Scaling path: Adaptive throttling; batch status updates

**File System Storage:**
- Issue: Local filesystem used for uploaded documents and outputs
- Files: `src/scorm_agents/bot/config.py:51`, `src/scorm_agents/config.py:64-66`
- Impact: Stateless deployment (containers) loses data; cannot scale horizontally
- Scaling path: Use object storage (S3/MinIO) or shared volumes

**File Descriptor Limits:**
- Risk: Large ZIP creation may exhaust file handles
- Files: `src/scorm_agents/scorm/packager.py` - Opens all lesson files simultaneously
- Scaling path: Stream ZIP creation; use temporary file for large packages

## Fragile Areas

**LLM JSON Parsing:**
- Problem: Relies on regex to extract JSON from LLM responses
- Files:
  - `src/scorm_agents/architect/agent.py` - `_parse_course_structure()` with sanitization
  - `src/scorm_agents/assessment/agent.py` - Assessment JSON parsing
  - `src/scorm_agents/ingestion/summarizer.py` - Educational profile parsing
- Fragility: Multiple fallback regex patterns; trailing comma removal; comment stripping
- Safe modification: Add pydantic validation; provide explicit JSON schema in prompts
- Test coverage: Unit tests exist but edge cases (malformed JSON) may be under-tested

**Chapter Extraction Fallback Chain:**
- Problem: Multiple fallback layers can mask document parsing issues
- Files: `src/scorm_agents/ingestion/chapter_extractor.py`
- Fallback order: Native TOC → Raw JSON → Chunk headings
- Risk: Silent degradation; user unaware of lower-quality extraction
- Safe modification: Add warnings when fallbacks activate

**Reranker Bypass Mode:**
- Problem: Cosine-ranked fallback has different quality characteristics
- Files: `src/scorm_agents/writer/agent.py:140-179`
- Default: `reranker_enabled: False` in `config.py:44`
- Risk: Quality degradation without user awareness
- Mitigation: Add quality monitoring; consider enabling by default

**Vector Store Reset:**
- Problem: `reset()` method deletes entire collection without confirmation
- Files: `src/scorm_agents/ingestion/store.py`
- Risk: Accidental data loss
- Safe modification: Add confirmation parameter; soft delete option

**JSON Parsing Without Schema Validation:**
- Issue: `json.loads()` in multiple places without strict schema validation
- Files:
  - `src/scorm_agents/writer/agent.py:107-109` (headings parsing with fallback)
  - `src/scorm_agents/evaluation/golden.py:74`
- Impact: Malformed data silently accepted; type mismatches possible
- Fix approach: Use Pydantic models for all JSON parsing

**Complex State Management in Bot:**
- Issue: FSM (Finite State Machine) states scattered across handlers with implicit transitions
- Files: `src/scorm_agents/bot/states.py`, `src/scorm_agents/bot/handlers/*.py`
- Impact: State transitions hard to trace, race conditions possible
- Fix approach: Document state diagram, add transition validation tests

## Dependencies at Risk

**vLLM Dependency for All AI Operations:**
- Issue: All LLM, embedding, reranker operations depend on local vLLM
- Impact: Single point of failure; no fallback to cloud APIs for critical operations
- Risk: vLLM crash or OOM stops all generation
- Recommendation: Add health checks and circuit breaker patterns

**Docling Version Sensitivity:**
- Risk: TOC extraction depends on Docling internal JSON structure
- Files: `src/scorm_agents/ingestion/chapter_extractor.py`
- Impact: Docling upgrades may break TOC extraction
- Migration plan: Pin Docling version; add integration tests for upgrade validation

**LangGraph/LangChain API Changes:**
- Risk: Uses `create_react_agent()` and Send API which are newer features
- Files: `src/scorm_agents/architect/agent.py`, `src/scorm_agents/pipeline.py`
- Migration plan: Monitor changelogs; pin minor versions

**Qwen Model Availability:**
- Risk: Hardcoded model names in config
- Files: `src/scorm_agents/config.py:25,31,36`
- Migration plan: Make model names fully configurable; add model capability detection

## Missing Critical Features

**Job Cancellation:**
- Gap: Cooperative cancellation exists but no timeout-based cancellation
- Files: `src/scorm_agents/bot/pipeline_runner.py` (`JobCancelledError`)
- Impact: Long-running jobs (e.g., LLM timeouts) cannot be force-cancelled
- Priority: Medium

**Health Check Coverage:**
- Gap: No health endpoint for bot or pipeline services
- Current: Only CLI `health` command checks vLLM services (`src/scorm_agents/cli.py:320-348`)
- Impact: Deployment monitoring difficult
- Priority: Low

**Content Validation:**
- Gap: No validation that generated content actually covers learning objectives
- Files: Assessment validation exists but not content validation
- Impact: Quality assurance gap
- Priority: Medium

**Comprehensive Test Coverage:**
- Gap: Only 3 test files in `src/scorm_agents/evaluation/tests/`, 10 files in `/tests/`
- Coverage gaps:
  - Bot handlers (`upload.py`, `structure.py` - no unit tests)
  - Pipeline orchestration (`pipeline.py`)
  - Ingestion pipeline (`ingestion/pipeline.py`)
  - SCORM packaging (`scorm/packager.py`, `scorm/renderer.py`)
- Impact: Critical paths lack automated tests
- Priority: High

## Test Coverage Gaps

**Error Path Testing:**
- Gap: Broad exception handlers make error testing difficult
- Files: See "Broad Exception Handling" section
- Risk: Error handling code may have bugs that only surface in production
- Priority: High

**Bot Handler Testing:**
- Gap: Complex state machine in upload.py and structure.py (2,140 combined lines) likely under-tested
- Files: `src/scorm_agents/bot/handlers/upload.py`, `src/scorm_agents/bot/handlers/structure.py`
- Risk: State transition bugs in multi-step flows
- Priority: High

**Concurrency Testing:**
- Gap: Race conditions in job queue and progress reporting
- Files: `src/scorm_agents/bot/queue.py`, `src/scorm_agents/bot/pipeline_runner.py`
- Risk: Heisenbugs under load
- Priority: Medium

---

*Concerns audit: 2025-03-31*
