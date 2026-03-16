# SCORM Agents — Пошаговый Pipeline

## Команда запуска

```bash
scorm-agents create --docs ./my_documents --output ./output
```

Также доступны опции: `--config` (YAML-файл структуры курса), `--mastery-score` (проходной балл), `--goal` (учебные цели, можно указать несколько раз), `--langfuse/--no-langfuse` (трейсинг), `--verbose`.

---

### Stage 1: Ingestion (Загрузка документов)

**Шаг 1.** CLI парсит аргументы через Typer, загружает настройки из `.env` через **pydantic-settings** (`Settings` класс с префиксом `SCORM_`). Настройки включают адреса vLLM серверов, модели, пути, параметры Langfuse. Подавляются шумные логгеры (`rapidocr`, `docling.pipeline`, `httpx`, `httpcore`, `asyncio`).

**Шаг 2.** `discover_documents()` сканирует папку `--docs` **только на верхнем уровне** (non-recursive glob: `docs_dir.glob(f"*{ext}")`) и находит все `.pdf`, `.docx`, `.pptx` файлы. Результат — отсортированный список путей.

**Шаг 3.** Для каждого файла проверяется **smart skip** — если для `doc_id` (это `file.stem`) уже есть и саммари на диске (`data/summaries/{doc_id}.json`), и чанки в ChromaDB (`store.has_document(doc_id)`) — файл пропускается.

**Шаг 4.** Новые файлы конвертируются через **Docling** (`DocumentConverter` с настроенными `PdfFormatOption`, `WordFormatOption`, `PowerpointFormatOption`). OCR не включён. Конвертация — CPU-bound, поэтому запускается через `asyncio.to_thread()` (функция `_convert_and_chunk_sync`), чтобы не блокировать event loop. Файлы обрабатываются последовательно (один за другим), но каждая конвертация — в отдельном потоке.

**Шаг 5.** Каждый документ разбивается на **чанки** через `chunk_document()` — используется Docling `HybridChunker` с токенизатором `Qwen/Qwen3-Embedding-8B`, `max_tokens=2048` (из конфига `chunk_max_tokens`), `merge_peers=True`. Каждый чанк контекстуализируется (`chunker.contextualize(chunk)`) — к тексту добавляется иерархия заголовков. Метаданные: `doc_id`, `doc_name`, `chunk_index`, `headings`.

**Шаг 6.** Все чанки отправляются на **Qwen3-Embedding-8B** (порт 8001) батчами по 100 — через `LangChain OpenAIEmbeddings.aembed_documents()`. Модель возвращает вектор для каждого чанка.

**Шаг 7.** Чанки с векторами сохраняются в **ChromaDB** (persistent, cosine similarity) — в коллекцию `document_chunks`, батчами по 500. Метаданные каждого чанка: `doc_id`, `doc_name`, `chunk_index`, `headings` (JSON-строка).

**Шаг 8.** **Параллельно** для каждого нового документа LLM (`Qwen3.5-122B-A10B-NVFP4`, порт 8000, thinking=`false`) генерирует **саммари** и **оглавление (TOC)** через `asyncio.gather()`. Адаптивно: для документов ≤100K токенов — single-shot (один LLM-вызов), для больших — map-reduce (параллельная суммаризация секций → финальный reduce). В обоих случаях LLM генерирует текст в формате `## Summary` + `## Table of Contents`.

**Шаг 9.** Саммари сохраняются как JSON-файлы (`dataclass → asdict → json.dumps`) в `data/summaries/`. Формат: `{doc_id, doc_name, summary, toc, method}`. Они нужны Architect Agent'у на следующем шаге.

---

### Stage 2: Architect Agent (Проектирование структуры курса)

**Шаг 10.** Создаётся **LangGraph ReAct агент** (`create_react_agent` из `langgraph.prebuilt`) — цикл «думай → вызови инструмент → думай → ...», пока агент не даст финальный ответ.

**Шаг 11.** Агент получает system prompt: «Ты Course Architect, исследуй документы и спроектируй курс». Опционально промпт дополняется разделом **User-Defined Learning Goals**, если пользователь указал `--goal`. Агенту доступны 4 инструмента (через closure с `settings`, `VectorStore`, `embeddings_client`):

- `list_documents()` — читает JSON-файлы из `data/summaries/`, возвращает список `{doc_id, doc_name}`. Поддерживает scope-фильтрацию по `doc_ids`.
- `get_document_summary(doc_id)` — возвращает саммари конкретного документа
- `get_document_toc(doc_id)` — возвращает оглавление документа
- `search_documents(query, doc_id?)` — **семантический поиск**: эмбеддит запрос через `aembed_query()` → ищет в ChromaDB → возвращает **top-20** чанков (текст обрезается до 1000 символов). Опционально фильтрация по `doc_id` или scope.

**Шаг 12.** Агент автономно вызывает инструменты: обычно сначала `list_documents`, потом `get_document_summary` и `get_document_toc` для каждого документа, потом `search_documents` для уточнения деталей.

**Шаг 13.** На основе анализа агент генерирует **JSON** со структурой курса: `{title, description, modules: [{title, lessons: [{title, description, objectives: [{text}]}]}]}`. JSON извлекается из ```json блока или как raw JSON, санитизируется (удаляются trailing commas и comments), парсится в `CourseStructure`.

**Шаг 14.** Структура показывается пользователю в CLI. Пользователь может:
- `y` — одобрить
- `r` — перегенерировать (агент запускается заново)
- `e` — отредактировать название курса

**Шаг 15.** Одобренная структура сохраняется как `output/course_structure.json`.

> **Альтернатива:** если указан `--config course.yaml`, агент пропускается и структура загружается из YAML (поддерживается простой и полный формат).

---

### Stage 3: Content Pipeline (Генерация контента и тестов)

**Шаг 16.** Из `CourseStructure` извлекаются все уроки. LangGraph **Send API** (`distribute_lessons`) создаёт по одному `Send("process_lesson", ...)` на каждый урок → все уроки обрабатываются **параллельно** (fan-out). Граф: `START → distribute_lessons → process_lesson(s) → assemble → END`.

**Шаг 17.** Для каждого урока запускается `process_lesson()`, который последовательно выполняет **write_lesson** и **generate_lesson_assessment**:

**Шаг 17a. Query Generation** — LLM генерирует 3-5 разнообразных поисковых запросов по теме урока (`_generate_queries`, обёрнута в `@retry_async(max_retries=3, backoff=1.0)` для защиты от transient errors). Если парсинг JSON ответа не удался — используются fallback-запросы из названия урока и objectives.

**Шаг 17b. Multi-query RAG** — каждый из 3-5 запросов эмбеддится через `aembed_documents()`, ищется в ChromaDB (**top-50** на запрос, с опциональным `doc_ids` фильтром). Результаты **дедуплицируются** по содержимому текста (`dict[str, str]`).

**Шаг 17c. Reranking** — уникальные чанки обрезаются до 24000 символов и отправляются на **Qwen3-Reranker-8B** (порт 8002) через `RerankerClient` (vLLM `/score` endpoint, timeout 2100s). Reranker оценивает релевантность каждого чанка к названию урока и возвращает **top-20** (`reranker_top_n=20`) наиболее релевантных, отсортированных по score.

**Шаг 17d. Content Generation** — LLM получает top-20 чанков как `[Source 1]`, `[Source 2]`, ... и промпт «напиши урок на основе ТОЛЬКО этих источников». Генерация обёрнута в `@retry_async(max_retries=3)`. Результат — Markdown-контент урока + `source_chunks` (обрезанные до 500 символов для цитирования).

**Шаг 17e. Assessment Generation** — LLM получает контент урока (обрезанный до 8000 символов) + source chunks и генерирует тесты в JSON: 3-5 MCQ (4 варианта, ровно 1 правильный), 2-3 True/False, 1 Matching (4-6 пар). LLM-вызов обёрнут в `@retry_async(max_retries=3)`.

**Шаг 17f. Validation** — тесты валидируются (`_validate_assessment`): ровно 1 правильный ответ в MCQ, нет дубликатов в Matching left/right. Если есть ошибки — повторная генерация с `_retry_prompt` (описание ошибок в промпте). Максимум 2 попытки (первая генерация + 1 retry). Если и после retry есть ошибки — результат принимается с предупреждением. При полном сбое JSON-парсинга — возвращается пустой `LessonAssessment`.

**Шаг 18.** Когда все уроки обработаны, `assemble()` (fan-in) собирает `lesson_results` (аккумулированные через `operator.add` reducer). Результаты группируются по `module_index`, сортируются по `lesson_index`, и собираются в `CourseContent` (контент) и `CourseAssessment` (тесты).

**Шаг 19.** Результаты сохраняются как `output/course_content.json` и `output/course_assessment.json`.

---

### Stage 4: SCORM Packaging

**Шаг 20.** `create_renderer()` создаёт Jinja2-рендерер с шаблоном `lesson.html.j2`. Для каждого урока Markdown-контент конвертируется в HTML через `python-markdown` (расширения: `tables`, `fenced_code`, `codehilite`, `toc`). В HTML встраиваются интерактивные тесты: radio buttons для MCQ, true/false утверждения, matching с перемешанными правыми вариантами. Ответы передаются как JSON (`answers_json`) для клиентской проверки. Между уроками — навигация (prev/next).

**Шаг 21.** Генерируется `imsmanifest.xml` — XML-файл по стандарту SCORM 1.2 с proper namespaces (`imscp`, `adlcp`, `xsi`): organizations (модули → уроки как items), resources (каждый урок — SCO `webcontent`, `adlcp:scormtype="sco"`), metadata (`ADL SCORM` / `1.2`), `adlcp:masteryscore` на каждый SCO. Shared assets (`scorm_api.js`, `style.css`) — отдельный asset resource.

**Шаг 22.** В пакет добавляются статические файлы: `scorm_api.js` (JavaScript-обёртка SCORM RTE API — общение с LMS, трекинг прогресса, score reporting) и `style.css` (стили урока).

**Шаг 23.** Всё собирается во временной директории (`tempfile.TemporaryDirectory`) и упаковывается в **ZIP-архив** (`ZIP_DEFLATED`). Имя файла — sanitized title курса + `.zip`. ZIP записывается в `--output` директорию.

**Шаг 24.** Пользователь загружает ZIP в свою LMS (Moodle, iSpring, SAP SuccessFactors и т.д.) — курс готов. CLI выводит итоговую статистику через `ConsoleReporter` и общее время pipeline.

---

### Дополнительно: Telegram Bot

Проект также включает **Telegram-бот** (`src/scorm_agents/bot/`) — альтернативный фронтенд с:
- FSM-состояниями (`upload`, `architect`, `generating`)
- Очередью заданий с SQLite-базой (`db.py`)
- Job Tracker для отслеживания выполнения
- Admin-панелью
- Persistent uploads
- `pipeline_runner.py` — оркестрирует тот же pipeline (ingestion → architect → content → packaging) через Telegram-интерфейс

---

### Ключевые технические детали

| Параметр | Значение |
|---|---|
| LLM | `Qwen3.5-122B-A10B-NVFP4` (порт 8000) |
| Embedding | `Qwen3-Embedding-8B` (порт 8001) |
| Reranker | `Qwen3-Reranker-8B` (порт 8002, `/score` endpoint) |
| Thinking mode | `false` (ADR-010) |
| LLM max_tokens | 16384 (в .env), 8192 (default в config) |
| LLM timeout | 18000s (5 часов) |
| Reranker timeout | 2100s (35 мин) |
| Chunk max_tokens | 2048 |
| Chunks per query | 50 (ChromaDB) |
| Reranker top_n | 20 |
| Architect search | top-20 |
| Vector store | ChromaDB persistent, cosine similarity |
| Observability | Langfuse (опционально) |
| Retry strategy | `@retry_async(max_retries=3, backoff=1.0)` — exponential backoff |
