# Phase 5: Question Bank Infrastructure - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-03
**Phase:** 05-question-bank-infrastructure
**Areas discussed:** Database Schema, 3-Pass Strategy, Pipeline Sequencing, Migration Strategy

---

## Database Schema

| Option | Description | Selected |
|--------|-------------|----------|
| Одна таблица с JSON | Single table with JSON fields for distractors — simpler but less typed |  |
| Нормализованная схема (3 таблицы) | Three tables: questions + mcq_options + matching_pairs — strict typing, follows bot patterns | ✓ |
| Agent решает | Let agent choose based on codebase |  |

**User's choice:** Нормализованная схема (3 таблицы)
**Notes:** User preferred normalized schema matching existing bot.db patterns

### Indexes Decision

| Option | Description | Selected |
|--------|-------------|----------|
| Базовые индексы (2 поля) | Only lesson_id and module_id |  |
| Полные индексы (4 поля) | lesson_id, module_id, question_type, difficulty — for efficient filtering | ✓ |

**User's choice:** Полные индексы (4 поля)
**Notes:** Full indexes for efficient question selection filtering

### learning_objective_id Decision

| Option | Description | Selected |
|--------|-------------|----------|
| Хранить learning_objective_id | Link questions to specific learning objectives |  |
| Без learning_objective_id | Simpler, link through lesson_id only | ✓ |

**User's choice:** Без learning_objective_id
**Notes:** Keep schema simple, relationship through lesson_id sufficient

---

## 3-Pass Strategy

### Iterative vs Independent Passes

| Option | Description | Selected |
|--------|-------------|----------|
| Только random seed | Different random seed per pass |  |
| Разные части урока | Each pass looks at different content sections |  |
| Итеративный подход | Each pass sees previous questions to avoid duplication | ✓ |

**User's choice:** Итеративный подход
**Notes:** User insight: Pass 1 generates from lesson only, Pass 2 sees lesson + Pass 1 questions, Pass 3 sees lesson + Pass 1 + Pass 2 questions. Natural deduplication.

### Bloom's Taxonomy

| Option | Description | Selected |
|--------|-------------|----------|
| Храним, но не используем | Store bloom_level but select randomly |  |
| Используем для стратификации | Use levels for question mix |  |
| Не хранить | Don't store levels at all | ✓ |

**User's choice:** Не хранить
**Notes:** User concerned about complexity "breaking" when selecting randomly. Decided to skip Bloom levels entirely for simplicity.

### Question Types Distribution

| Option | Description | Selected |
|--------|-------------|----------|
| Каждый проход все типы | Each pass generates MCQ + TF + Matching | ✓ |
| Разные типы на проход | Pass 1=MCQ, Pass 2=TF, Pass 3=Matching |  |
| Agent решает | Agent decides distribution |  |

**User's choice:** Каждый проход все типы
**Notes:** 9-15 MCQ + 6-9 TF + 3-6 Matching per lesson total (18-30 questions)

---

## Pipeline Sequencing

| Option | Description | Selected |
|--------|-------------|----------|
| Модуль как под-граф | Module = mini-pipeline: lessons parallel → test sequential | ✓ |
| Все уроки → все тесты | All lessons parallel, then all tests parallel |  |
| Agent решает | Agent chooses structure |  |

**User's choice:** Модуль как под-граф
**Notes:** User specifically asked if this would break existing code. Confirmed minimal changes — wraps existing lesson processing.

---

## Migration Strategy

### Database File Location

| Option | Description | Selected |
|--------|-------------|----------|
| Отдельный файл (question_bank.db) | Separate file alongside bot.db | ✓ |
| Миграция bot.db | Add tables to existing bot.db |  |
| Agent решает | Agent chooses |  |

**User's choice:** Отдельный файл (question_bank.db)
**Notes:** Clean separation from bot persistence layer

### Migration System

| Option | Description | Selected |
|--------|-------------|----------|
| Система миграций | Schema versioning with migrations | ✓ |
| Без миграций | Recreate on schema change |  |

**User's choice:** Система миграций
**Notes:** User asked clarification about what migrations mean. After explanation, chose to have migration system to protect generated data.

---

## the agent's Discretion

None — user made explicit choices for all areas.

---

## Deferred Ideas

- Semantic similarity deduplication (threshold 0.85) — belongs to Phase 7
- Random question selection algorithm — Phase 7
- Quality scoring and filtering — Phase 6
- Final test generation — Phase 7
- SCO types and manifest updates — Phases 6-7

---

## Summary of Decisions

| Area | Decision |
|------|----------|
| Schema | 3 tables, 4-field indexes, no objective_id |
| 3-Pass | Iterative (each sees previous), all types per pass |
| Pipeline | Module as sub-graph, minimal existing code changes |
| Migration | Separate file + migration system |

---

*Phase: 05-question-bank-infrastructure*
*Discussion date: 2026-04-03*
