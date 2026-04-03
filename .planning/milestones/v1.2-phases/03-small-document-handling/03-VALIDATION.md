---
phase: 03
slug: small-document-handling
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-31
---

# Phase 03 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x |
| **Config file** | pyproject.toml (existing) |
| **Quick run command** | `pytest tests/test_small_document_handling.py -v` |
| **Full suite command** | `pytest tests/ -v --tb=short` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_small_document_handling.py::TestSpecificMethod -v`
- **After every plan wave:** Run full suite `pytest tests/ -v --tb=short`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 03-01-01 | 01 | 1 | CONT-05 | unit | `pytest tests/test_small_document_handling.py::test_config_settings -v` | ❌ W0 | ⬜ pending |
| 03-01-02 | 01 | 1 | CONT-01 | unit | `pytest tests/test_small_document_handling.py::test_page_count_detection -v` | ❌ W0 | ⬜ pending |
| 03-01-03 | 01 | 1 | CONT-01 | unit | `pytest tests/test_small_document_handling.py::test_word_count_fallback -v` | ❌ W0 | ⬜ pending |
| 03-01-04 | 01 | 1 | CONT-04 | unit | `pytest tests/test_small_document_handling.py::test_complete_preservation_mode_toggle -v` | ❌ W0 | ⬜ pending |
| 03-02-01 | 02 | 2 | CONT-02 | unit | `pytest tests/test_small_document_handling.py::test_chunk_size_increase -v` | ❌ W0 | ⬜ pending |
| 03-02-02 | 02 | 2 | CONT-02 | unit | `pytest tests/test_small_document_handling.py::test_no_chunk_overlap -v` | ❌ W0 | ⬜ pending |
| 03-02-03 | 02 | 2 | CONT-03 | integration | `pytest tests/test_small_document_handling.py::test_content_preservation_percentage -v` | ❌ W0 | ⬜ pending |
| 03-02-04 | 02 | 2 | CONT-03 | unit | `pytest tests/test_small_document_handling.py::test_heading_filter_disabled -v` | ❌ W0 | ⬜ pending |
| 03-02-05 | 02 | 2 | CONT-03 | unit | `pytest tests/test_small_document_handling.py::test_no_peer_merging -v` | ❌ W0 | ⬜ pending |
| 03-03-01 | 03 | 3 | CONT-06 | unit | `pytest tests/test_small_document_handling.py::test_detection_logging -v` | ❌ W0 | ⬜ pending |
| 03-03-02 | 03 | 3 | CONT-06 | integration | `pytest tests/test_small_document_handling.py::test_end_to_end_small_doc -v` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_small_document_handling.py` — stubs for CONT-01 through CONT-06
- [ ] `tests/conftest.py` — shared fixtures (small compliance document fixture)
- [ ] `tests/fixtures/small_safety_doc.pdf` — real small document for testing
- [ ] Existing infrastructure covers config and pipeline testing

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Small document workflow end-to-end | CONT-06 | Requires real vLLM endpoint and Chamilo upload | 1. Ingest 5-page safety doc 2. Verify chunk count >1 and <5 3. Generate SCORM 4. Verify 100% content in output |

*Automated tests cover logic; manual verification covers real-world integration.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
