## Phase 8 Verification

### Must-Haves
- [x] `_classify_headings` function exists and importable — VERIFIED (`uv run python -c "from scorm_agents.ingestion.pipeline import _classify_headings, HeadingClassification; print('OK')"` → OK)
- [x] HeadingClassification Pydantic model with `skip_headings: list[str]` field — VERIFIED (import test)
- [x] Fallback to hardcoded SKIP_HEADINGS on error — VERIFIED (`test_classify_headings_fallback_on_error` passes)
- [x] `convert_do_formula_enrichment: "true"` in _submit_task — VERIFIED (inspect test + `test_submit_task_includes_formula_enrichment` passes)
- [x] `llm_max_tokens` default is 16384 — VERIFIED (`test_llm_max_tokens_default_16384` passes)
- [x] 5 new tests pass — VERIFIED (`uv run pytest tests/test_phase8_chunk_quality.py -v` → 5 passed)
- [x] Existing tests not regressed — VERIFIED (271 passed, 14 failed — same 14 fail on stashed clean code)

### Verdict: PASS
