---
phase: 16
plan: 2
wave: 2
---

# Plan 16.2: Phase 16 Tests + Full Regression

## Objective
Write a comprehensive test suite for Phase 16 changes and run full regression to verify zero breakage.

## Context
- .gsd/phases/16/1-PLAN.md
- src/scorm_agents/ingestion/docling_client.py
- src/scorm_agents/ingestion/pipeline.py
- src/scorm_agents/config.py
- tests/test_phase7_fixes.py (existing ingestion tests)

## Tasks

<task type="auto">
  <name>Write test_phase16_docling_serve.py</name>
  <files>
    tests/test_phase16_docling_serve.py [NEW]
  </files>
  <action>
    Create test file with these test groups:
    
    **Config tests:**
    - `test_settings_has_docling_serve_url` — field exists in Settings, defaults to ""
    - `test_settings_docling_serve_url_from_env` — loads from SCORM_DOCLING_SERVE_URL env var
    
    **DoclingServeClient unit tests (mock httpx):**
    - `test_health_check_ok` — mock GET /health → {"status": "ok"} → returns True
    - `test_health_check_down` — mock GET /health → connection error → returns False
    - `test_convert_and_chunk_async_flow` — mock the full async flow:
      1. POST /async → {"task_id": "xxx"}
      2. GET /status/poll/xxx → {"task_status": "success"}
      3. GET /result/xxx → sample chunks JSON
      4. Verify returns correct list[DocumentChunk] with mapped fields
    - `test_convert_and_chunk_failure` — mock task_status="failure" → raises DoclingServeError
    
    **Pipeline integration tests (mock client):**
    - `test_pipeline_uses_remote_when_url_set` — mock DoclingServeClient in pipeline, verify it's called when docling_serve_url is set
    - `test_pipeline_falls_back_on_health_failure` — mock health_check → False, verify falls back to local _convert_and_chunk_sync
    - `test_pipeline_uses_local_when_url_empty` — verify local path used when docling_serve_url is ""
    
    **Deploy config test:**
    - `test_env_example_has_docling_serve_url` — verify SCORM_DOCLING_SERVE_URL in deploy/scorm-agents.env.example
    
    Use `pytest`, `pytest-asyncio`, `unittest.mock.patch`, `unittest.mock.AsyncMock`.
    Follow existing test patterns from test_phase7_fixes.py.
  </action>
  <verify>uv run python -m pytest tests/test_phase16_docling_serve.py -v</verify>
  <done>All Phase 16 unit tests pass</done>
</task>

<task type="auto">
  <name>Write live integration test against real Docling Serve</name>
  <files>
    tests/test_phase16_docling_serve.py
  </files>
  <action>
    Add a live integration test to the same test file (or a separate section):
    
    **Skip condition:**
    ```python
    def _docling_serve_reachable():
        try:
            import httpx
            r = httpx.get("http://192.168.0.196:5001/health", timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    skip_no_server = pytest.mark.skipif(
        not _docling_serve_reachable(),
        reason="Docling Serve not reachable at http://192.168.0.196:5001"
    )
    ```
    
    **Tests (all decorated with `@skip_no_server`):**
    - `test_live_health_check` — verify real /health returns ok
    - `test_live_convert_and_chunk` — send `input/lets-go.pdf` (6.8MB Go programming book) to real server:
      1. Create real `DoclingServeClient("http://192.168.0.196:5001")`
      2. Call `convert_and_chunk(Path("input/lets-go.pdf"), max_tokens=2048, merge_peers=True)`
      3. Assert returns 300+ chunks (research showed 306)
      4. Assert all chunks have `doc_id == "lets-go"`
      5. Assert all chunks have `doc_name == "lets-go.pdf"`
      6. Assert heading coverage is high (>95% of chunks have headings)
      7. Assert no chunk exceeds max_tokens (2048)
      8. Mark with `@pytest.mark.timeout(300)` — real processing takes ~100s
    
    This validates the real API contract matches our client implementation.
    Uses `input/lets-go.pdf` which is already in the repo from research.
  </action>
  <verify>uv run python -m pytest tests/test_phase16_docling_serve.py -k "live" -v</verify>
  <done>Live integration tests pass when Docling Serve is reachable, skip cleanly when not</done>
</task>

<task type="auto">
  <name>Full regression test suite</name>
  <files>tests/</files>
  <action>
    Run the complete test suite to verify zero regressions from Phase 16 changes.
    
    Expected: 144+ passed, 1 pre-existing e2e failure (test_e2e_pipeline.py).
    Any NEW failures must be fixed before marking complete.
  </action>
  <verify>uv run python -m pytest tests/ -v --tb=short</verify>
  <done>All tests pass (except 1 known pre-existing e2e failure), zero new failures</done>
</task>

## Success Criteria
- [ ] All Phase 16 tests pass (10+ tests)
- [ ] Full regression: 144+ passed, zero new failures
- [ ] 1 known pre-existing e2e failure (unchanged)
