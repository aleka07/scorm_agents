# 🔍 Code Audit: scorm_agents

**Дата:** 2026-04-11  
**Версия:** 1.0  
**Статус:** Активная разработка → Стабилизация

---

## 📊 Executive Summary

### Общая оценка здоровья кодовой базы

| Метрика | Значение | Статус |
|---------|----------|--------|
| **Всего Python файлов** | ~70 в `src/` | 🟡 |
| **Общий объем кода** | ~21,000 строк | 🟡 |
| **Средний размер файла** | ~300 строк | 🟡 |
| **Файлов >500 строк** | 8 | 🔴 |
| **Циклических импортов** | 3 известных | 🟡 |
| **TODO/FIXME комментариев** | 1 | 🟢 |
| **Тестовых файлов** | 63 | 🟢 |

### 🎯 Топ-5 критических проблем

1. **🔴 Монолитные файлы:** `bot/handlers/structure.py` (1204 строки) и `bot/handlers/upload.py` (936 строк) - нарушение SRP
2. **🔴 Непонятные границы модулей:** Pipeline, Bot, Assessment сильно связаны
3. **🟡 Циклические импорты:** Использование TYPE_CHECKING и отложенных импортов - признак проблемы архитектуры
4. **🟡 Разросшиеся модули ingestion:** `pipeline.py` (704 строки) смешивает множество ответственностей
5. **🟡 Дублирование логики:** Построение промптов, JSON схемы, агрегация результатов

### 🛤️ Рекомендуемый порядок действий (приоритеты стабилизации)

**Quick Wins (1-2 недели):**
- Вынести константы JSON схем из `assessment/schema.py`
- Унифицировать retry-логику
- Добавить type hints в критические места

**Medium-term (1-2 месяца):**
- Разделить `bot/handlers/structure.py` на подмодули
- Вынести общие типы в отдельный модуль `types.py`
- Улучшить тестовое покрытие бота

**Long-term (3-6 месяцев):**
- Реорганизовать pipeline: разделить оркестрацию от бизнес-логики
- Рассмотреть Dependency Injection для устранения циклических импортов
- Пересмотреть границы модулей bot/pipeline/assessment

---

## 🏗️ Архитектурный анализ

### Диаграмма зависимостей модулей

```
┌─────────────────────────────────────────────────────────────────┐
│                         ТЕРМИНАЛЫ                              │
│  cli.py ─────────────────────────────────────────────────────  │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      ОРКЕСТРАЦИЯ                                │
│  ┌─────────────┐    ┌─────────────┐    ┌──────────────────┐   │
│  │  pipeline/  │◄──►│ bot/        │◄──►│   evaluation/    │   │
│  │  - core     │    │ - handlers  │    │   (testing)      │   │
│  │  - states   │    │ - db        │    └──────────────────┘   │
│  │  - module_graph  │ - queue   │                           │
│  └──────┬──────┘    └──────┬────┘                           │
└─────────┼──────────────────┼──────────────────────────────────┘
          │                  │
          ▼                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                      АГЕНТЫ (AI)                                │
│  ┌─────────────┐    ┌─────────────┐    ┌──────────────────┐   │
│  │  architect/ │    │  writer/    │    │   assessment/    │   │
│  │  - agent    │    │ - agent     │    │   - agent        │   │
│  │  - tools    │◄──►│ - schema    │◄──►│   - generator    │   │
│  │  - schema   │    │             │    │   - schema       │   │
│  └─────────────┘    └─────────────┘    └──────────┬─────────┘   │
└───────────────────────────────────────────────────┼───────────┘
                                                    │
┌───────────────────────────────────────────────────┼───────────┐
│                      ИНФРАСТРУКТУРА               │           │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────┴─────────┐ │
│  │  ingestion/ │◄──►│ clients/    │    │  question_bank/  │ │
│  │  - pipeline │    │ - llm       │    │   - db            │ │
│  │  - chunker  │    │ - embeddings│    │   - storage       │ │
│  │  - store    │    │ - reranker  │    │   - selection     │ │
│  └──────┬──────┘    └─────────────┘    └──────────────────┘ │
│         │                                                     │
│  ┌──────▼──────┐    ┌─────────────┐    ┌──────────────────┐  │
│  │  scorm/     │    │ config.py   │    │   errors.py      │  │
│  │  - renderer │    │             │    │   - retry_async    │  │
│  │  - packager │    │             │    │   - Error hierarchy│  │
│  └─────────────┘    └─────────────┘    └──────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

### Циклические зависимости (подтвержденные)

| Файл | Проблема | Строка | Комментарий |
|------|----------|--------|-------------|
| `bot/queue.py` | Отложенный импорт | 76 | `# Import here to avoid circular imports` |
| `bot/handlers/structure.py` | Отложенный импорт | 1202 | Импорт внизу файла |
| `pipeline/core.py` | TYPE_CHECKING | - | Используется для `CourseStructure` |
| `pipeline/module_graph.py` | TYPE_CHECKING | 13-23 | Для `CourseStructure`, `Module` |
| `assessment/generator.py` | TYPE_CHECKING | 9-26 | Для `Question`, `CourseAssessment` |

**Анализ:** Использование `TYPE_CHECKING` и отложенных импортов - это **симптом**, не решение. Корневая проблема: схемы данных (Pydantic models) живут внутри агентов, а не в отдельном модуле `schemas/` или `types/`.

### Coupling Analysis

**Высокое сцепление (🔴):**
- `pipeline/core.py` импортирует из `architect.schema`, `writer.schema`, `assessment.schema`
- `bot/pipeline_runner.py` зависит почти от всех модулей системы
- `question_bank/storage.py` зависит от `assessment.schema`

**Среднее сцепление (🟡):**
- `ingestion/pipeline.py` → `clients.*`, `ingestion.*`
- `scorm/packager.py` → `architect.schema`, `assessment.schema`, `writer.schema`

**Низкое сцепление (🟢):**
- `clients/` - изолированные обертки
- `config.py` - централизованная конфигурация
- `errors.py` - базовые исключения

### Границы ответственности (проблемные зоны)

| Модуль | Заявленная ответственность | Фактическая ответственность | Проблема |
|--------|---------------------------|----------------------------|----------|
| `architect/tools.py` | Инструменты агента | RAG-логика, поиск по документам | Смешение уровней абстракции |
| `bot/pipeline_runner.py` | Запуск конвейера | Оркестрация + Telegram-отчетность + Job tracking | Слишком много задач |
| `assessment/agent.py` vs `assessment/generator.py` | Генерация тестов | Обе делают генерацию, но по-разному | Непонятное разделение |
| `ingestion/pipeline.py` | Инжестия документов | Конвертация + Чанкинг + Классификация + Эмбеддинг | God object |

---

## 🔬 Анализ качества кода

### Размеры файлов (топ-15)

| Место | Файл | Строки | Статус | Рекомендация |
|-------|------|--------|--------|--------------|
| 1 | `bot/handlers/structure.py` | 1204 | 🔴 | Разделить на 3-4 файла |
| 2 | `bot/handlers/upload.py` | 936 | 🔴 | Разделить на upload + config |
| 3 | `bot/db.py` | 826 | 🟡 | Разделить по доменам (users, jobs, courses) |
| 4 | `ingestion/pipeline.py` | 704 | 🔴 | Выделить подмодули |
| 5 | `bot/pipeline_runner.py` | 632 | 🟡 | Отделить Telegram-логику |
| 6 | `assessment/generator.py` | 564 | 🟡 | Разделить на passes |
| 7 | `bot/handlers/admin.py` | 528 | 🟡 | OK для админки |
| 8 | `ingestion/summarizer.py` | 524 | 🟡 | OK, но можно разделить |
| 9 | `scorm/renderer.py` | 519 | 🟡 | OK |
| 10 | `question_bank/selection.py` | 497 | 🟡 | OK |
| 11 | `question_bank/db.py` | 439 | 🟢 | OK для CRUD |
| 12 | `writer/agent.py` | 431 | 🟢 | OK |
| 13 | `assessment/schema.py` | 416 | 🟡 | Вынести константы |
| 14 | `pipeline/module_graph.py` | 415 | 🟢 | OK |
| 15 | `evaluation/golden.py` | 397 | 🟢 | Testing code |

### Функции и классы (анализ размера)

**В `pipeline/core.py` (27 классов/функций):**

| Сущность | Тип | Строки | Статус |
|----------|-----|--------|--------|
| `run_pipeline()` | Функция | ~70 | 🟡 Длинная, но понятная |
| `process_course_with_modules()` | Функция | ~80 | 🟡 Сложная логика |
| `process_lesson()` | Функция | ~58 | 🟢 OK |
| `assemble()` | Функция | ~56 | 🟢 OK |

**В `bot/handlers/structure.py` (19 функций):**

- Смешение: Telegram handlers, LLM-модификация, workflow управление
- Рекомендация: выделить `services/modification.py`, `services/workflow.py`

### Дублирование кода

| Что дублируется | Где | Рекомендация |
|----------------|-----|--------------|
| **Построение системных промптов** | `architect/agent.py`: `build_system_prompt()` vs `_build_system_prompt()` | Оставить одну функцию |
| **JSON схемы для vLLM** | `assessment/schema.py`: `ASSESSMENT_JSON_SCHEMA` + `ASSESSMENT_RESPONSE_FORMAT` | Объединить или вынести |
| **Агрегация результатов** | `pipeline/core.py`: `assemble()` vs `process_course_with_modules()` | Унифицировать |
| **Small doc bypass** | `writer/agent.py`: дублируется в `write_lesson()` и `_retrieve_and_rerank()` | Вынести в проверку наверх |

### Naming Conventions

✅ **Хорошо:**
- `snake_case` для функций/переменных
- `PascalCase` для классов
- `SCORM_` префикс для env переменных

⚠️ **Несоответствия:**
- `bot/handlers/structure.py` использует `upload_router` (импорт из upload.py) - неочевидная зависимость
- Некоторые test файлы: `test_phase16_docling_serve.py` - фазовая нумерация устарела?

### Type Hints Coverage

| Модуль | Оценка | Примечание |
|--------|--------|------------|
| `config.py` | 🟢 100% | Pydantic-settings |
| `errors.py` | 🟢 100% | Полная типизация |
| `clients/` | 🟢 100% | Полная типизация |
| `pipeline/` | 🟡 ~80% | TypedDict для states |
| `bot/` | 🟡 ~70% | Некоторые handlers без типов |
| `ingestion/` | 🟡 ~75% | Сложные типы для chunks |
| `question_bank/` | 🟢 ~90% | Pydantic модели |

---

## 🛡️ Анализ надежности

### Обработка ошибок

**Иерархия ошибок (хорошо 👍):**
```python
ScormAgentsError
├── IngestionError
├── LLMError
├── PackagingError
└── ConfigError
```

**Retry механизм (хорошо 👍):**
- Декоратор `@retry_async` в `errors.py`
- Покрывает `httpx.ConnectError`, `TimeoutException`, `ConnectionError`
- Экспоненциальный backoff: `wait = backoff * (2**attempt)`

**Проблемные места (внимание 👀):**

1. **Graceful degradation не везде:**
   - Если LLM вернул невалидный JSON в assessment - есть логика починки, но она сложная
   - Если ChromaDB недоступен - нет fallback на обычный поиск

2. **Отсутствие circuit breaker:**
   - Если vLLM падает, система будет бесконечно retry
   - Нужен механизм "отступить" после N попыток

3. **Job cancellation:**
   - Реализовано кооперативно (через `cancel_requested` set)
   - Но нет принудительной остановки длительных LLM-вызовов

### Edge Cases (что может пойти не так)

| Сценарий | Обработка | Статус |
|----------|-----------|--------|
| Пустой документ | `detect_document_size()` | 🟢 Есть |
| Очень большой документ (>1000 pages) | Small doc thresholds | 🟡 Частично |
| LLM timeout | `@retry_async` | 🟢 Есть |
| Невалидный JSON от LLM | `_parse_json_response()` | 🟢 Есть (сложная логика) |
| Отмена задания админом | `request_cancel()` | 🟢 Есть |
| Повторная загрузка того же файла | Doc ID isolation | 🟢 Есть |
| Дубликаты вопросов | `_deduplicate_exact()` | 🟢 Есть |
| Concurrent pipeline runs | JobQueue (sequential) | 🟢 Есть |

---

## 🧪 Анализ тестирования

### Структура тестов

```
tests/
├── bot/                    # Telegram bot tests
├── e2e/                    # End-to-end tests
├── pipeline/               # Pipeline tests
├── question_bank/          # Question bank tests
├── scorm/                  # SCORM packaging tests
├── conftest.py             # Fixtures
└── test_*.py               # Unit/integration tests
```

**Статистика:**
- 63 тестовых файла
- Фазовые тесты (test_phase1_*.py - test_phase16_*.py) - историческая нумерация
- E2E тесты помечены `@pytest.mark.e2e`

### Покрытие по модулям (оценочно)

| Модуль | Тестов | Оценка покрытия | Примечание |
|--------|--------|-----------------|------------|
| `scorm/` | 3 файла | 🟢 Высокое | packaging, templates, manifest |
| `question_bank/` | 6 файлов | 🟢 Высокое | db, storage, selection, dedup |
| `pipeline/` | 2 файла | 🟡 Среднее | module_graph, integration |
| `bot/` | 5 файлов | 🟡 Среднее | db, queue, handlers, agent |
| `assessment/` | 1 файл | 🔴 Низкое | Только schema defensive |
| `ingestion/` | Фазовые | 🟡 Частично | Размазаны по test_phase*.py |
| `architect/` | 0 | 🔴 Нет | Критический модуль без тестов! |
| `writer/` | 0 | 🔴 Нет | Критический модуль без тестов! |

### Пропущенные сценарии

🔴 **Критично:**
1. Тесты для `architect/agent.py` - ядро системы, нет тестов
2. Тесты для `writer/agent.py` - ядро генерации контента
3. Тесты для `assessment/agent.py` - логика генерации тестов

🟡 **Важно:**
4. Обработка edge cases в pipeline
5. Retry логика при ошибках vLLM
6. Job cancellation workflow

### Качество тестов

**Хорошо 👍:**
- Использование `pytest-asyncio` для async кода
- `conftest.py` с fixtures
- Маркировка E2E тестов
- Тесты изолированы (Doc ID isolation проверено)

**Можно улучшить 👀:**
- Много интеграционных тестов, мало unit-тестов для сложной логики
- Нет тестов на производительность (например, large document handling)
- Фазовые тесты (`test_phase*.py`) можно реорганизовать по модулям

---

## 📋 Приоритеты стабилизации

### Quick Wins (1-2 недели) 🚀

| Задача | Файл | Сложность | Влияние |
|--------|------|-----------|---------|
| Удалить дублирующую функцию `_build_system_prompt()` | `architect/agent.py` | 🟢 Легко | Убирает путаницу |
| Объединить JSON схемы | `assessment/schema.py` | 🟢 Легко | Меньше кода |
| Добавить type hints в bot handlers | `bot/handlers/*.py` | 🟢 Легко | Лучше IDE support |
| Убрать TODO комментарий | `bot/handlers/structure.py:988` | 🟢 Легко | Чистота |
| Унифицировать `assemble()` логику | `pipeline/core.py` | 🟡 Средне | Меньше дублирования |

### Medium-term (1-2 месяца) 📅

| Задача | Что делать | Сложность | Риск |
|--------|------------|-----------|------|
| **Рефакторинг structure.py** | Разделить на: `structure/review.py`, `structure/modify.py`, `structure/workflow.py` | 🟡 Средне | 🟡 Средний (нужны тесты) |
| **Рефакторинг upload.py** | Разделить на: `upload/files.py`, `upload/config.py` | 🟡 Средне | 🟡 Средний |
| **Вынести общие схемы** | Создать `schemas.py` или `types.py` для CourseStructure, Lesson, etc. | 🟡 Средне | 🔴 Высокий (затрагивает всё) |
| **Тесты для architect** | Добавить unit-тесты для логики агента | 🟡 Средне | 🟢 Низкий |
| **Тесты для writer** | Добавить тесты для RAG и генерации | 🟡 Средне | 🟢 Низкий |

### Long-term (3-6 месяцев) 🏗️

| Задача | Почему | Сложность | Риск |
|--------|--------|-----------|------|
| **Dependency Injection** | Устранить циклические импорты правильно | 🔴 Сложно | 🔴 Высокий |
| **Реорганизация pipeline** | Разделить оркестрацию и бизнес-логику | 🔴 Сложно | 🔴 Высокий |
| **Рефакторинг ingestion** | Разделить `pipeline.py` на подмодули | 🔴 Сложно | 🟡 Средний |
| **Circuit Breaker** | Добавить защиту от cascading failures | 🟡 Средне | 🟢 Низкий |
| **Пересмотр границ модулей** | Четкое разделение bot/pipeline/assessment | 🔴 Сложно | 🔴 Высокий |

---

## 📁 Appendix: Raw Data

### Все TODO/FIXME комментарии

```
/home/gx10-5/projects/scorm_agents/src/scorm_agents/bot/handlers/structure.py:988
    # TODO: Delete proposed structure from DB if needed
```

### Файлы с TYPE_CHECKING (потенциальные проблемы)

| Файл | Строка |
|------|--------|
| `scorm/packager.py` | 9, 18 |
| `tracing.py` | 7, 9 |
| `assessment/generator.py` | 9, 26 |
| `pipeline/module_graph.py` | 13, 23 |
| `bot/queue.py` | 11, 13 |
| `bot/agent.py` | 13, 27 |
| `bot/pipeline_runner.py` | 15, 38 |
| `question_bank/db.py` | 14, 36 |
| `question_bank/selection.py` | 15, 17 |
| `question_bank/storage.py` | 9, 20 |

### Полный список файлов >500 строк

```
1204 src/scorm_agents/bot/handlers/structure.py
 936 src/scorm_agents/bot/handlers/upload.py
 826 src/scorm_agents/bot/db.py
 704 src/scorm_agents/ingestion/pipeline.py
 632 src/scorm_agents/bot/pipeline_runner.py
 564 src/scorm_agents/assessment/generator.py
 528 src/scorm_agents/bot/handlers/admin.py
 524 src/scorm_agents/ingestion/summarizer.py
 519 src/scorm_agents/scorm/renderer.py
 497 src/scorm_agents/question_bank/selection.py
```

### Импорты между модулями (coupling matrix)

```
assessment/   → architect/, clients/, question_bank/, writer/
architect/    → clients/, config/
bot/          → architect/, assessment/, ingestion/, pipeline/, progress/, scorm/
clients/      → config/
ingestion/    → clients/, config/
pipeline/     → assessment/, config/, progress/, question_bank/, writer/
question_bank/→ assessment/
scorm/        → architect/, assessment/, writer/
writer/       → architect/, clients/, config/, ingestion/
```

---

## 💡 Итоговые рекомендации

### Для разработчиков

1. **Не добавляйте новый код в большие файлы** (>500 строк). Создавайте новые модули.
2. **Используйте TYPE_CHECKING только как временное решение**, планируйте рефакторинг.
3. **Пишите тесты для новых фич**, особенно для `architect/` и `writer/`.
4. **Следуйте ADR (Architecture Decision Records)**, но проверяйте их актуальность.

### Для менеджмента

1. **Заложите время на рефакторинг** в каждый спринт (20% времени).
2. **Приоритет:** Тесты для architect/writer → Рефакторинг больших файлов → Dependency Injection.
3. **Риск:** Архитектурные изменения (DI, реорганизация pipeline) требуют планирования.

---

## 📚 Связанные документы

- `AGENTS.md` - Coding guidelines (может требовать обновления)
- `README.md` - Общая документация проекта
- `.env.example` - Конфигурация

---

*Аудит составлен автоматически на основе статического анализа кода.*
*Для уточнений или обновлений - обратитесь к команде разработки.*
