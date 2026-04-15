---
phase: 6
slug: sco-types-templates
status: ready
nyquist_compliant: true
wave_0_complete: true
created: 2026-04-03
---

# Phase 6 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution of SCO Types & Templates.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x with pytest-asyncio (existing) |
| **Config file** | `tests/conftest.py` (exists) |
| **Quick run command** | `pytest tests/ -x --tb=short` |
| **Full suite command** | `pytest tests/ -x -v` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run pragmantic verification from task's `<automated>` block
- **After every plan wave:** Run `pytest tests/ -x --tb=short` to catch regressions
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 06-01-01 | 01 | 1 | SCO-01 | file_check | `grep -c "nav-bar\|prev-btn\|next-btn" src/scorm_agents/scorm/templates/lesson.html.j2` → expect 0 | ✅ | ⬜ pending |
| 06-01-02 | 01 | 1 | TMPL-01 | grep | `grep -n "API.LMSInitialize\|cmi.core.lesson_status" src/scorm_agents/scorm/templates/lesson.html.j2` | ✅ | ⬜ pending |
| 06-01-03 | 01 | 1 | TMPL-03 | syntax | `python -m py_compile src/scorm_agents/scorm/renderer.py` | ✅ | ⬜ pending |
| 06-02-01 | 02 | 1 | SCO-02 | file_check | `test -f src/scorm_agents/scorm/templates/test.html.j2 && echo "EXISTS"` | ✅ | ⬜ pending |
| 06-02-02 | 02 | 1 | SCO-06 | grep | `grep -n "MASTERY_PCT.*=.*80\|masteryscore.*80" src/scorm_agents/scorm/templates/test.html.j2` | ✅ | ⬜ pending |
| 06-02-03 | 02 | 1 | TMPL-01 | grep | `grep -n "Отправить тест\|submit.*test" src/scorm_agents/translations/ru.yaml` | ✅ | ⬜ pending |
| 06-02-04 | 02 | 1 | SCO-02 | grep | `grep -n "results.*display.*none\|pass-fail" src/scorm_agents/scorm/static/scorm_assessment.js` | ✅ | ⬜ pending |
| 06-03-01 | 03 | 1 | PIPE-03 | grep | `grep -n "quality_score\|quality-score" src/scorm_agents/question_bank/schema.py` | ✅ | ⬜ pending |
| 06-03-02 | 03 | 1 | PIPE-03 | file_check | `grep -c "Rate.*quality.*1.*5\|quality.*rating" src/scorm_agents/assessment/generator.py` | ✅ | ⬜ pending |
| 06-03-03 | 03 | 1 | PIPE-03 | grep | `grep -n "quality_score.*float\|quality.*analytics" src/scorm_agents/assessment/generator.py` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

**Status:** ✅ COMPLETE — No Wave 0 infrastructure needed.

All verification uses pragmatic checks (grep, file existence, syntax validation) rather than new test files. Existing pytest infrastructure (`tests/conftest.py`) is sufficient for regression testing between waves.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Template visual rendering | TMPL-01, SCO-02 | Visual/layout requires human review | Open generated SCORM package in browser, verify no navigation buttons present in lessons |
| LMS navigation integration | TMPL-03 | Requires actual LMS environment | Import package to Chamilo LMS, verify LMS prev/next buttons work correctly |
| Assessment feedback display | SCO-02 | Visual feedback timing | Complete test in browser (LMS simulation), verify delayed feedback (after submit) shows correctly |
| Localization completeness | TMPL-01 | Language coverage | Review ru.yaml and kk.yaml for all assessment strings present |
| 80% mastery calculation | SCO-06 | Logic verification | Manually verify 8/10 = pass, 7/10 = fail in test.html.j2 JavaScript |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references (N/A — pragmatic verification used)
- [x] No watch-mode flags
- [x] Feedback latency < 10s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** 2026-04-03

---

## Pragmatic Verification Commands

```bash
# Navigation removal check (SCO-01, TMPL-01)
grep -c "nav-bar\|prev-btn\|next-btn" src/scorm_agents/scorm/templates/lesson.html.j2
# Expected: 0

# Test template existence (SCO-02)
test -f src/scorm_agents/scorm/templates/test.html.j2 && echo "EXISTS"

# Mastery score check (SCO-06)
grep -n "MASTERY_PCT.*=.*80\|masteryscore.*80" src/scorm_agents/scorm/templates/test.html.j2

# Quality score field check (PIPE-03)
grep -n "quality_score" src/scorm_agents/question_bank/schema.py

# Russian translation strings (TMPL-01)
grep -n "Отправить тест\|Вопрос.*из\|Тест пройден" src/scorm_agents/translations/ru.yaml

# Syntax validation
python -m py_compile src/scorm_agents/scorm/renderer.py

# Full regression suite between waves
pytest tests/ -x --tb=short
```

---

*Phase 6: SCO Types & Templates — Validation Strategy*
*Pragmatic verification approach: grep, file checks, syntax validation*
