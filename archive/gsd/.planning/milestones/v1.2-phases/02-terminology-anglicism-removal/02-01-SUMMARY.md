---
phase: 02-terminology-anglicism-removal
plan: 01
type: autonomous
wave: 1
subsystem: i18n/terminology
requires: []
provides:
  - terminology.ru.yaml
  - terminology.kk.yaml
  - smart-justification-css
affects:
  - src/scorm_agents/translations/ru.yaml
  - src/scorm_agents/translations/kk.yaml
  - src/scorm_agents/scorm/static/style.css
tech-stack:
  added: []
  patterns:
    - "YAML i18n with dot-notation access"
    - "Cyrillic typography with smart justification"
key-files:
  created: []
  modified:
    - src/scorm_agents/translations/ru.yaml
    - src/scorm_agents/translations/kk.yaml
    - src/scorm_agents/scorm/static/style.css
decisions: []
metrics:
  duration: 5
  tasks: 3
  files_changed: 3
  test_coverage: "N/A - data/config changes"
completed: "2026-03-31"
---

# Phase 02 Plan 01: Terminology Glossary and Smart Justification CSS

## Summary

Created comprehensive terminology glossary sections in both Russian and Kazakh YAML translation files, and implemented smart text justification CSS for improved Cyrillic typography. This provides the foundation of localized educational terms that agents and the renderer will use.

**One-liner:** Extended i18n files with 19 terminology keys per language and added CSS infrastructure for text alignment improvements.

---

## Completed Tasks

### Task 1: Add terminology section to ru.yaml
- Added `terminology:` section to Russian translation file with 19 keys
- Educational roles: `learner`, `learner_will_be_able`
- Course structure: `learning_objectives`, `module`, `lesson`
- Assessment types: `true_false`, `matching`, `single_choice`, `multiple_choice`
- UI labels: `knowledge_check`, `next_lesson`, `previous_lesson`
- Assessment UI: `check_answers`, `correct`, `incorrect`, `score`, `select_option`
- **Commit:** `4e67b1d`

### Task 2: Add terminology section to kk.yaml
- Added matching `terminology:` section to Kazakh translation file
- All keys match Russian structure exactly for consistent i18n API
- Kazakh terms appropriate for educational context in Kazakhstan
- **Commit:** `f95df5b`

### Task 3: Implement smart justification CSS
- Modified `.lesson-content p` selector to add `text-align: left`
- Added `.lesson-content p.long-paragraph` class with:
  - `text-align: justify`
  - `text-justify: inter-word` (for better Cyrillic typography)
- CSS ready for renderer integration (threshold logic in next plan)
- **Commit:** `df86b7a`

---

## Verification Results

### Translation Keys Verified

**Russian (ru.yaml):**
```
✓ terminology.learner: "Обучающийся"
✓ terminology.learning_objectives: "Цели обучения"
✓ terminology.true_false: "верно/неверно"
✓ terminology.knowledge_check: "Проверка знаний"
✓ terminology.next_lesson: "Следующий урок"
✓ terminology.previous_lesson: "Предыдущий урок"
✓ terminology.check_answers: "Проверить ответы"
✓ terminology.correct: "Верно"
✓ terminology.incorrect: "Неверно"
✓ terminology.score: "Результат"
✓ terminology.select_option: "Выберите вариант"
```

**Kazakh (kk.yaml):**
```
✓ terminology.learner: "Оқушы"
✓ terminology.learning_objectives: "Оқу мақсаттары"
✓ terminology.true_false: "дұрыс/қате"
✓ terminology.knowledge_check: "Білімді тексеру"
✓ terminology.next_lesson: "Келесі сабақ"
✓ terminology.previous_lesson: "Алдыңғы сабақ"
✓ terminology.check_answers: "Жауаптарды тексеру"
✓ terminology.correct: "Дұрыс"
✓ terminology.incorrect: "Қате"
✓ terminology.score: "Ұпай"
✓ terminology.select_option: "Нұсқаны таңдаңыз"
```

### CSS Verified
```
✓ .lesson-content p has text-align: left
✓ .lesson-content p.long-paragraph exists
✓ text-align: justify present
✓ text-justify: inter-word present
✓ CSS validates without errors
```

### Key Structure Match
- 19 terminology keys in both ru.yaml and kk.yaml
- Exact key structure match verified programmatically

---

## Success Criteria

| Criterion | Status | Evidence |
|-------------|--------|----------|
| TERM-07: Russian terminology glossary | ✅ Satisfied | 19 keys in ru.yaml |
| TERM-08: Kazakh terminology glossary | ✅ Satisfied | 19 keys in kk.yaml |
| D-18-D-20: Smart justification CSS | ✅ Satisfied | CSS rules implemented |
| All terminology keys accessible | ✅ Verified | get_text() tests passed |
| CSS rules ready for renderer | ✅ Verified | Classes defined |

---

## Deviations from Plan

**None.** All tasks executed exactly as specified.

---

## Key Links Established

```
terminology section
       ↓ get_text("terminology.key", lang=language)
       ↓
  renderer and agent usage
```

---

## Related Requirements

- **TERM-02:** Create terminology glossary for Russian education domain
- **TERM-03:** Create terminology glossary for Kazakh education domain

---

*Summary created: 2026-03-31*  
*Phase: 02-terminology-anglicism-removal*  
*Plan: 01*
