# Phase 6: SCO Types & Templates - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-03
**Phase:** 6-sco-types-templates
**Areas discussed:** SCO Implementation Strategy, Navigation Removal, Test Layout, Quality Scoring, Feedback Timing

---

## SCO Implementation Strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Separate classes | LessonSCO, ModuleTestSCO with inheritance | |
| Type field | sco_type flag with conditional rendering | |
| Separate paths | Different renderers/templates, shared data | ✓ |

**User's choice:** Separate rendering paths (Option 3)
**Notes:** Выбран вариант 3 — проще тестировать, без ООП-сложности, соответствует существующим паттернам в `src/scorm_agents/scorm/`

---

## Navigation Removal from Lessons

| Option | Description | Selected |
|--------|-------------|----------|
| Complete removal | No prev/next, LMS-only navigation | ✓ |
| Conditional | Flag show_navigation, default false | |
| Auto-detect | Runtime detection of LMS navigation | |

**User's choice:** Complete removal (Option 1)
**Notes:** Полное удаление кнопок навигации из lesson.html.j2. Навигация только через LMS.

---

## Test Layout

| Option | Description | Selected |
|--------|-------------|----------|
| All at once | Single page, scrollable form | ✓ |
| One per page | Next/prev per question | |
| Paginated | N questions per page | |

**User's choice:** All questions at once (Option 1)
**Notes:** Все 10 вопросов модуля на одной странице, одна кнопка "Отправить" в конце.

---

## Quality Scoring Implementation

| Option | Description | Selected |
|--------|-------------|----------|
| Store only | Rating 1-5, no filtering | ✓ |
| With filtering | Rating + configurable threshold | |
| Multi-dimensional | Clarity, difficulty, relevance scores | |

**User's choice:** Store only (Option 1)
**Notes:** Оценка качества только для хранения (1-5), без фильтрации вопросов. Для аналитики.

---

## Feedback Timing

| Option | Description | Selected |
|--------|-------------|----------|
| Immediate | Per-question feedback during test | |
| After test | Results only after full submission | ✓ |
| By type | Module=immediate, Final=delayed | |

**User's choice:** After test submission (Option 2)
**Notes:** Результаты показываются только после отправки всего теста: процент, пройден/не пройден, разбор ответов.

---

## the agent's Discretion

**Areas delegated to agent:**
- Exact HTML/CSS structure of test.html.j2 (single-page layout details)
- Visual design of pass/fail messaging after test submission
- How quality score prompt is phrased for LLM rating
- Specific accessibility attributes for assessment forms
- Loading state during test submission

---

## Deferred Ideas

None — discussion stayed within Phase 6 scope.

---

*Phase: 06-sco-types-templates*
*Discussion completed: 2026-04-03*
