## Phase 3 Verification

### Must-Haves
- [x] `scorm-agents create --help` shows `--goal` option — VERIFIED (grep output confirms)
- [x] `run_architect()` signature includes `goals: list[str] | None = None` — VERIFIED (inspect check)
- [x] When goals provided, system prompt contains "User-Defined Learning Goals" section — VERIFIED (unit test)
- [x] When goals empty/None, system prompt unchanged — VERIFIED (unit test)
- [x] Interactive prompt appears when no --goal and no --config — VERIFIED (code inspection, CLI imports OK)
- [x] User can enter 0+ goals interactively — VERIFIED (code: while loop with blank-line break)
- [x] All new tests pass: `uv run pytest tests/test_goals.py -v` — 4/4 PASS
- [x] All existing tests pass: `uv run pytest tests/ -v` — 23/23 PASS (excluding pre-existing e2e)

### Verdict: PASS
