# Plan 16.2 Summary: Tests + Full Regression

## Completed
- Created `tests/test_phase16_docling_serve.py` with 12 tests:
  - **Config** (2): `test_settings_has_docling_serve_url`, `test_settings_docling_serve_url_from_env`
  - **Client health** (2): `test_health_check_ok`, `test_health_check_down` (mocked)
  - **Client convert** (2): `test_convert_and_chunk_async_flow`, `test_convert_and_chunk_failure` (mocked)
  - **Pipeline integration** (3): `test_pipeline_uses_remote_when_url_set`, `test_pipeline_falls_back_on_health_failure`, `test_pipeline_uses_local_when_url_empty` (mocked)
  - **Deploy config** (1): `test_env_example_has_docling_serve_url`
  - **Live integration** (2): `test_live_health_check`, `test_live_convert_and_chunk` (skip if server unreachable)

## Results
- Phase 16 tests: 12/12 passed ✅
- Live test: 306 chunks from lets-go.pdf in ~130s ✅
- Full regression: 156 passed, 1 pre-existing e2e failure ✅
- Zero new failures ✅
