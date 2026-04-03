---
phase: 6
slug: sco-types-templates
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-03
---

# Phase 6 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution of SCO Types & Templates.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x with pytest-asyncio |
| **Config file** | `tests/conftest.py` |
| **Quick run command** | `pytest tests/scorm/ -x` |
| **Full suite command** | `pytest tests/ -x` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/scorm/ -x`
- **After every plan wave:** Run `pytest tests/ -x`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 06-01-01 | 01 | 1 | SCO-01 | unit | `pytest tests/scorm/test_templates.py::test_lesson_no_navigation -x` | ❌ W0 | ⬜ pending |
| 06-01-02 | 01 | 1 | SCO-01 | unit | `pytest tests/scorm/test_templates.py::test_lesson_content_only -x` | ❌ W0 | ⬜ pending |
| 06-01-03 | 01 | 1 | TMPL-03 | unit | `pytest tests/scorm/test_scorm_api.py::test_bookmark_tracking -x` | ❌ W0 | ⬜ pending |
| 06-02-01 | 02 | 1 | SCO-02 | integration | `pytest tests/scorm/test_assessment_sco.py::test_module_test_renders -x` | ❌ W0 | ⬜ pending |
| 06-02-02 | 02 | 1 | SCO-06 | unit | `pytest tests/scorm/test_mastery_score.py::test_80_percent_threshold -x` | ❌ W0 | ⬜ pending |
| 06-02-03 | 02 | 1 | TMPL-01 | unit | `grep -q "navigation" src/scorm_agents/scorm/templates/lesson.html.j2 && echo "FAIL" || echo "PASS"` | N/A | ⬜ pending |
| 06-03-01 | 03 | 1 | PIPE-03 | integration | `pytest tests/question_bank/test_quality_scoring.py::test_quality_score_populated -x` | ❌ W0 | ⬜ pending |
| 06-03-02 | 03 | 1 | PIPE-03 | unit | `pytest tests/question_bank/test_quality_scoring.py::test_quality_score_range -x` | ❌ W0 | ⬜ pending |
| 06-03-03 | 03 | 1 | PIPE-03 | unit | `pytest tests/question_bank/test_quality_scoring.py::test_no_filtering -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/scorm/test_templates.py` — verify navigation removal (SCO-01, TMPL-01)
- [ ] `tests/scorm/test_assessment_sco.py` — ModuleTestSCO rendering (SCO-02)
- [ ] `tests/scorm/test_mastery_score.py` — 80% threshold calculation (SCO-06)
- [ ] `tests/question_bank/test_quality_scoring.py` — quality rating integration (PIPE-03)
- [ ] `tests/conftest.py` — add SCO testing fixtures if needed

*Wave 0 needed: All 4 test files require creation during initial planning phase.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Template visual rendering | TMPL-01, SCO-02 | Visual/layout requires human review | Open generated SCORM package in browser, verify no navigation buttons present in lessons |
| LMS navigation integration | TMPL-03 | Requires actual LMS environment | Import package to Chamilo LMS, verify LMS prev/next buttons work correctly |
| Assessment feedback display | SCO-02 | Visual feedback timing | Complete test in LMS, verify delayed feedback (after submit) shows correctly |
| Localization completeness | TMPL-01 | Language coverage | Review ru.yaml and kk.yaml for all assessment strings present |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending

---

## Test Commands Reference

```bash
# Quick SCORM tests
pytest tests/scorm/ -x

# Question bank tests
pytest tests/question_bank/ -x

# Full suite
pytest tests/ -x

# Specific plan tests
pytest tests/scorm/test_templates.py -x -v
pytest tests/scorm/test_assessment_sco.py -x -v
pytest tests/scorm/test_mastery_score.py -x -v
pytest tests/question_bank/test_quality_scoring.py -x -v
```

---

*Phase 6: SCO Types & Templates — Validation Strategy*
