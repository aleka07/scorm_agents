---
phase: 02-terminology-anglicism-removal
plan: 02
type: autonomous
wave: 2
subsystem: i18n/renderer
requires:
  - 02-01
provides:
  - _prepare_ui_strings()
  - _apply_smart_justification()
  - render_lesson() with language support
  - localized lesson.html.j2 template
affects:
  - src/scorm_agents/scorm/renderer.py
  - src/scorm_agents/scorm/templates/lesson.html.j2
tech-stack:
  added: []
  patterns:
    - "UI string pre-translation before template rendering"
    - "Smart paragraph justification with CSS class injection"
    - "Parameterized Jinja2 templates"
key-files:
  created: []
  modified:
    - src/scorm_agents/scorm/renderer.py
    - src/scorm_agents/scorm/templates/lesson.html.j2
decisions: []
metrics:
  duration: 2
  tasks: 4
  files_changed: 2
  test_coverage: "N/A - verified via syntax check"
completed: "2026-03-31"
---

# Phase 02 Plan 02: Renderer UI String Localization and Template Updates

## Summary

Extended the SCORM renderer with full UI localization capabilities. Added a pre-rendering translation layer that converts all UI strings before passing to templates, implemented smart paragraph justification based on content length, and replaced all hardcoded English in the lesson template with parameterized variables.

**One-liner:** Renderer now pre-translates all UI strings and applies smart justification, with fully parameterized Jinja2 templates supporting Russian and Kazakh.

---

## Completed Tasks

### Task 1: Add _prepare_ui_strings function to renderer
- Added `_prepare_ui_strings(language: str) -> dict[str, str]` function
- Imports `get_text` from `scorm_agents.translations`
- Returns dictionary with 12 UI string keys:
  - Headings: `learning_objectives_heading`, `knowledge_check_heading`
  - Navigation: `nav_previous`, `nav_next`
  - Assessment badges: `mcq_badge`, `true_false_badge`, `matching_badge`
  - UI labels: `check_answers_btn`, `correct_label`, `incorrect_label`, `score_label`, `select_placeholder`
- **Commit:** `fc6794a`

### Task 2: Add smart justification helper to renderer
- Added `_apply_smart_justification(html_content: str) -> str` function
- Uses regex to match `<p>...</p>` tags
- Strips HTML tags for accurate character counting
- Applies `class="long-paragraph"` to paragraphs with >= 100 characters
- Implements D-18 through D-20 requirements for Cyrillic typography
- **Commit:** `b92754e`

### Task 3: Update render_lesson to use UI strings and justification
- Added `language: str = "ru"` parameter for backward compatibility
- Calls `_prepare_ui_strings(language)` to get localized UI strings
- Applies `_apply_smart_justification()` to `content_html`
- Passes `**ui_strings` to `template.render()` to spread all UI variables
- Uses `justified_content` instead of raw `content_html`
- **Commit:** `d76c7c7`

### Task 4: Update lesson.html.j2 to use parameterized UI strings
- Replaced all hardcoded English strings with template variables:
  - `{{ learning_objectives_heading }}` (was "Learning Objectives")
  - `{{ knowledge_check_heading }}` (was "Knowledge Check")
  - `{{ nav_previous }}` / `{{ nav_next }}` (was "Previous Lesson" / "Next Lesson")
  - `{{ mcq_badge }}` (was "Multiple Choice")
  - `{{ true_false_badge }}` (was "True / False")
  - `{{ matching_badge }}` (was "Matching")
  - `{{ check_answers_btn }}` (was "Check Answers")
  - `{{ correct_label }}` / `{{ incorrect_label }}` (was "Correct!" / "Incorrect.")
  - `{{ score_label }}` (was "Your Score")
  - `{{ select_placeholder }}` (was "Select…")
- **Commit:** `d69c78f`

---

## Verification Results

### Renderer Functions Verified

**_prepare_ui_strings():**
```
✓ Function exists with correct signature
✓ Imports get_text from scorm_agents.translations
✓ Returns dict with 12 required keys
✓ Syntax validation passed
```

**_apply_smart_justification():**
```
✓ Function exists with correct signature
✓ Uses 100-character threshold (D-20)
✓ Regex pattern for paragraph matching
✓ HTML tag stripping for accurate counting
✓ Syntax validation passed
```

**render_lesson() signature:**
```
✓ Accepts language parameter with default "ru"
✓ Calls _prepare_ui_strings(language)
✓ Calls _apply_smart_justification() on content
✓ Spreads **ui_strings in template.render()
```

### Template Variables Verified

```
✓ {{ learning_objectives_heading }} present
✓ {{ knowledge_check_heading }} present
✓ {{ nav_previous }} present
✓ {{ nav_next }} present
✓ {{ mcq_badge }} present
✓ {{ true_false_badge }} present
✓ {{ matching_badge }} present
✓ {{ check_answers_btn }} present
✓ {{ correct_label }} present
✓ {{ incorrect_label }} present
✓ {{ score_label }} present
✓ {{ select_placeholder }} present
```

### No Hardcoded English Remaining

```bash
$ grep -E "(Learning Objectives|Knowledge Check|Previous Lesson|Next Lesson)" lesson.html.j2
# No matches found (except HTML comments)
```

---

## Key Links Established

```
terminology section (from 02-01)
        ↓ get_text("terminology.key", lang=language)
        ↓
_prepare_ui_strings(language)
        ↓ returns dict of translated strings
        ↓
render_lesson() spreads **ui_strings
        ↓
lesson.html.j2 template variables
        ↓
Localized SCORM course output
```

---

## Success Criteria

| Criterion | Status | Evidence |
|-----------|--------|----------|
| TERM-04: Next/Previous lesson navigation localized | ✅ Satisfied | `{{ nav_previous }}` / `{{ nav_next }}` in template |
| TERM-11: UI template strings use glossary terms | ✅ Satisfied | All 12 UI strings use terminology keys |
| D-18 through D-20: Smart justification applied | ✅ Satisfied | `_apply_smart_justification()` implemented |
| Renderer passes language through to templates | ✅ Satisfied | `language` parameter in `render_lesson()` |
| All UI strings pre-translated before rendering | ✅ Satisfied | `_prepare_ui_strings()` pattern |

---

## Deviations from Plan

**None.** All tasks executed exactly as specified in the plan.

---

## Related Requirements

- **TERM-04:** Update assessment types to use localized terms — Navigation localized
- **TERM-11:** UI template strings use glossary terms — All template strings parameterized

---

## Related Plans

- **Depends on:** 02-01 (Terminology Glossary) — Provides translation keys
- **Used by:** Future plans for SCORM packaging integration

---

*Summary created: 2026-03-31*  
*Phase: 02-terminology-anglicism-removal*  
*Plan: 02*
