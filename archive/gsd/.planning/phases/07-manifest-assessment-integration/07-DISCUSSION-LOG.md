# Phase 7: Manifest & Assessment Integration - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-04-03
**Phase:** 7-manifest-assessment-integration
**Areas discussed:** Manifest hierarchy, Final test distribution, Random selection, Deduplication, Test assembly

---

## Manifest Hierarchy Structure

| Option | Description | Selected |
|--------|-------------|----------|
| Свободная навигация (рекомендуется) | Гибкая навигация: без prerequisites, LMS показывает всё дерево, пользователь может открыть любой урок или тест в любом порядке | ✓ |
| Строгая последовательность | Последовательность: сначала все уроки модуля, потом тест модуля. Final test доступен только после всех модульных тестов | |
| Решение за агентом | Решает разработчик на основе лучших практик SCORM 1.2 | |

**User's choice:** Свободная навигация (рекомендуется)
**Notes:** User prefers no prerequisites, allowing users to navigate freely through lessons and tests. This is simpler and aligns with modern e-learning UX patterns.

---

## Final Test Question Distribution

| Option | Description | Selected |
|--------|-------------|----------|
| Пропорционально урокам (рекомендуется) | По количеству уроков: модуль с 3 уроками даёт больше вопросов, чем модуль с 1 уроком. Распределение пропорционально размеру модуля | ✓ |
| Равномерно по модулям | Равномерное распределение: каждый модуль даёт одинаковое количество вопросов независимо от размера | |
| Решение за агентом | Решает разработчик на основе общих практик оценки знаний | |

**User's choice:** Пропорционально урокам (рекомендуется)
**Notes:** Proportional distribution ensures larger modules (with more content) are appropriately represented in the final test.

---

## Random Selection Algorithm — Type Handling

| Option | Description | Selected |
|--------|-------------|----------|
| Строгий баланс типов | Стратифицированная выборка: точное соотношение типов вопросов (50% MCQ, 30% TF, 20% Matching). Если в банке недостаточно вопросов одного типа — уведомление о невозможности создать тест | |
| Гибкий с перебалансировкой (рекомендуется) | Гибкая выборка: приоритет заданному соотношению, но если не хватает вопросов определённого типа — дополнять другими типами для достижения нужного количества | ✓ |
| Решение за агентом | Решает разработчик на основе баланса между строгостью и надёжностью | |

**User's choice:** Гибкий с перебалансировкой (рекомендуется)
**Notes:** Flexible approach ensures tests can always be generated even with limited question bank content, by rebalancing across question types.

---

## Random Selection Algorithm — Quality Score

| Option | Description | Selected |
|--------|-------------|----------|
| Фильтровать по качеству | Учитывать качество при выборе: исключать вопросы с quality_score < 3.0 из выборки, использовать только высококачественные вопросы | |
| Игнорировать quality_score (рекомендуется) | Использовать все вопросы независимо от quality_score. Оценка качества только для аналитики | ✓ |

**User's choice:** Игнорировать quality_score (рекомендуется)
**Notes:** Quality score stored for analytics but not used for filtering. This maximizes question utilization and prevents edge cases where insufficient high-quality questions exist.

---

## Deduplication Strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Только exact match | Только точное совпадение текста вопроса. Просто и быстро, но пропускает перефразированные вопросы с одинаковым смыслом | ✓ |
| Семантическая 0.85 (рекомендуется) | Семантическая близость через эмбеддинги: threshold 0.85 (косинусное сходство). Ловит перефразированные вопросы, но требует вычислений | |
| Exact + семантическая | Комбинация: сначала exact match, затем семантическая проверка для оставшихся | |

**User's choice:** Только exact match
**Notes:** User reconsidered after learning about Qwen3-Embedding complexity (requires LAST pooling, Instruct prefixes, proper vLLM configuration). Chose simpler exact match approach for Phase 7. Semantic deduplication deferred to v1.4+ when embedding infrastructure can be properly configured.

---

## Deduplication Scope

| Option | Description | Selected |
|--------|-------------|----------|
| Покомпонентно (рекомендуется) | Дедупликация только внутри текущего теста: модульный тест проверяет дубликаты среди своих 10 вопросов, финальный — среди своих 20 | ✓ |
| Глобально по курсу | Глобальная дедупликация: проверять, не использовался ли этот вопрос в других тестах курса (отслеживать через поле used_in_tests) | |

**User's choice:** Покомпонентно (рекомендуется)
**Notes:** Per-test deduplication is simpler and sufficient for preventing duplicates within each assessment. Global deduplication would require tracking across all tests and is not necessary for the current scope.

---

## Test Assembly — Static vs Dynamic

| Option | Description | Selected |
|--------|-------------|----------|
| Статическая сборка (рекомендуется) | Все тесты создаются статически при упаковке: вопросы выбираются случайно один раз и фиксируются в HTML. Каждый пользователь видит одинаковый тест | ✓ |
| Динамическая на клиенте | Динамическая выборка на клиенте: в HTML загружается question bank, JavaScript случайно выбирает вопросы при загрузке страницы. Каждый пользователь видит уникальный тест | |

**User's choice:** Статическая сборка (рекомендуется)
**Notes:** Static assembly is simpler, works reliably across all LMS systems, and allows for reproducible testing and debugging.

---

## Random Seed Configuration

| Option | Description | Selected |
|--------|-------------|----------|
| Фиксированный seed | Фиксированный seed (например, course_id + module_id): позволяет воспроизводить тесты для отладки, одинаковые курсы генерируют одинаковые тесты | |
| Случайный seed | Случайный seed: каждый запуск генерирует уникальные тесты. Невозможно воспроизвести для отладки | |
| Конфигурируемый seed | Seed из настроек: конфигурируемый seed через .env для контроля воспроизводимости | ✓ |

**User's choice:** Конфигурируемый seed
**Notes:** Configurable seed provides flexibility: can be set to fixed for reproducibility during testing, or to random/auto for production use.

---

## Edge Case: Insufficient Questions in Module

| Option | Description | Selected |
|--------|-------------|----------|
| Строгий контроль | Строгое требование: финальный тест возможен только если во всех модулях достаточно вопросов. Иначе — ошибка упаковки | |
| Адаптивная сборка (рекомендуется) | Гибкий подход: если в модуле недостаточно вопросов, финальный тест использует все доступные из этого модуля, а остальные распределяет пропорционально от других модулей | ✓ |

**User's choice:** Адаптивная сборка (рекомендуется)
**Notes:** Adaptive assembly ensures tests can always be generated by redistributing quotas from modules with insufficient questions to modules with surplus questions.

---

## the agent's Discretion

No areas deferred to agent discretion — all major decisions were explicitly made during discussion.

---

## Deferred Ideas

### Semantic Deduplication (v1.4+)
- Deferred due to Qwen3-Embedding configuration complexity (requires LAST pooling, Instruct prefixes)
- Requires: `--override-pooler-config '{"pooling_type": "LAST", "normalize": true}'`
- Threshold: 0.85 cosine similarity

### Enhanced Test Features (v1.4+)
- Paginated test interface (if single-page proves problematic)
- Configurable mastery scores per course
- Question difficulty calibration
- Time limits per test

---

*Phase: 07-manifest-assessment-integration*
*Discussion completed: 2026-04-03*
