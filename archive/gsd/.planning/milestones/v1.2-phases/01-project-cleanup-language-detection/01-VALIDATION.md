---
phase: 01
slug: project-cleanup-language-detection
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2025-03-31
---

# Phase 01 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x with pytest-asyncio |
| **Config file** | `pyproject.toml` [tool.pytest.ini_options] |
| **Quick run command** | `pytest tests/test_language_selection.py -v` |
| **Full suite command** | `pytest tests/ -v --tb=short` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_language_selection.py -v -k {test_pattern}`
- **After every plan wave:** Run `pytest tests/ -v --tb=short`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 20 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 01-01-01 | 01 | 1 | ORG-01 | unit | `test_archive_files_created` | ❌ W0 | ⬜ pending |
| 01-01-02 | 01 | 1 | ORG-02 | unit | `test_unused_files_removed` | ❌ W0 | ⬜ pending |
| 01-02-01 | 02 | 1 | LANG-01 | integration | `test_translation_files_exist` | ❌ W0 | ⬜ pending |
| 01-02-02 | 02 | 1 | LANG-02 | unit | `test_translation_loader` | ❌ W0 | ⬜ pending |
| 01-03-01 | 03 | 1 | LANG-03 | integration | `test_language_selection_state` | ❌ W0 | ⬜ pending |
| 01-03-02 | 03 | 1 | LANG-04 | integration | `test_language_stored_in_db` | ❌ W0 | ⬜ pending |
| 01-04-01 | 04 | 1 | TEST-01 | integration | `test_real_documents_used` | ❌ W0 | ⬜ pending |
| 01-04-02 | 04 | 1 | TEST-02 | integration | `test_bot_language_flow` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/fixtures/ru/` — directory with real Russian PDF/DOCX documents
- [ ] `tests/fixtures/kk/` — directory with real Kazakh PDF/DOCX documents
- [ ] `tests/test_language_selection.py` — test stubs for LANG-01 to LANG-05
- [ ] `tests/conftest.py` — shared fixtures for async tests
- [ ] `tests/__init__.py` — package marker

*If none: "Existing infrastructure covers all phase requirements."*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Telegram bot language selection flow | LANG-03 | Requires Telegram Bot API interaction | 1. Start bot locally 2. Upload PDF 3. Verify language selection buttons appear 4. Select Russian 5. Verify subsequent messages are in Russian |
| SCORM package language strings | LANG-05 | Requires full pipeline run | 1. Generate course with Kazakh language 2. Open SCORM package 3. Verify UI strings are in Kazakh |

*If none: "All phase behaviors have automated verification."*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 20s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
