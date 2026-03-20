# ROADMAP.md

> **Current Milestone**: v5.0 — Retrieval Quality Evaluation
> **Goal**: Создать автоматический evaluation pipeline для измерения Precision@k и Recall@k на размеченном golden dataset. Стандартная IR-метрика, пригодная для научной публикации.
> **Previous Milestone**: v4.0 — RAG Quality Overhaul ✅ Complete (2026-03-19)

## Must-Haves
- [ ] Golden dataset: размеченные пары `(query, relevant_chunk_ids)` для тестовых документов
- [ ] Evaluation harness: автоматический расчёт Precision@k, Recall@k (k=5, 10, 15)
- [ ] Baseline measurement: текущие метрики RAG pipeline зафиксированы
- [ ] Отчёт в Markdown/JSON с breakdown по каждому query

## Nice-to-Haves
- [ ] MRR (Mean Reciprocal Rank) и NDCG@k как дополнительные метрики
- [ ] Визуализация метрик (matplotlib/plotly графики)
- [ ] Интеграция метрик в Langfuse dashboard

## Phases

### Phase 1: Golden Dataset Creation
**Status**: ✅ Complete
**Objective**: Создать размеченный набор пар `(query, relevant_chunk_ids)` на основе тестовых документов. Каждая пара содержит поисковый запрос и список chunk ID, которые являются релевантным ответом на этот запрос. Минимум 30–50 пар для статистической значимости.

### Phase 2: Evaluation Harness
**Status**: ✅ Complete
**Objective**: Реализовать evaluation pipeline: функции расчёта Precision@k, Recall@k для произвольного k. Запускаемый через `uv run pytest tests/test_retrieval_evaluation.py`. Принимает golden dataset + результаты retrieval, выдаёт метрики.

### Phase 3: Baseline Measurement
**Status**: ✅ Complete
**Objective**: Прогнать текущий RAG pipeline (Qwen3-Embedding-8B, cosine similarity, top-15) через evaluation harness на golden dataset. Зафиксировать baseline Precision@5, Recall@10 в Markdown-отчёте.

### Phase 4: Metric Reporting & CI
**Status**: ✅ Complete (merged into evaluation rewrite)
**Objective**: Генерация Markdown/JSON отчётов с breakdown по query. Реализовано в `evaluation/baseline.py`.

---

### Phase 5: Writer Pipeline + Retrieval Quality Fixes
**Status**: ✅ Complete
**Objective**: Исправить критические проблемы retrieval (Instruct-prefix, Docling параметры) и заменить ReAct Writer на детерминированный pipeline.
**Depends on**: Phase 3

**Tasks**:
- [x] **5.1 — Evaluation rewrite: consolidate + remove doc_scope** ✅
  - Модуль `evaluation/` переписан с нуля в `src/scorm_agents/evaluation/`
  - `harness.py` по умолчанию ищет по всему корпусу (`use_doc_scope=False`)
  - `baseline.py` — CLI runner с JSON/MD отчётами
  - `golden.py` — генерация + валидация golden dataset
  - 42 unit-теста проходят
- [x] **5.2 — Retrieval quality fixes + Writer pipeline** (ADR-054, ADR-055, ADR-056, ADR-057)
  - **5.2a** — Instruct-prefix: добавить `Instruct: ...` prefix в `embed_query()` для Qwen3-Embedding (embedder.py) ✅
  - **5.2b** — Docling параметры: выровнять с `step1_ingest.py` (OCR, table_mode, picture_description, tokenizer) ✅
  - **5.2c** — Docling retry: добавить retry с backoff (3 попытки, 30с) для перезапусков Docker ✅
  - **5.2d** — Chunk saving: сохранять чанки в `data/chunks/` как JSON для инспекции ✅
  - **5.2e** — Writer pipeline: заменить `create_react_agent` на 3-step flow (queries → retrieval → generation) ✅
  - **5.2f** — Удалить `writer/tools.py` и связанные config settings ✅
  - ⚠️ После применения нужен ре-ингест документов

**Verification**:
- [x] Precision@k, Recall@k вычислены без doc_scope → 42 unit-теста проходят
- [x] Instruct-prefix тест: запрос оборачивается в `Instruct:...Query:` при embedding
- [x] Docling retry тест: клиент повторяет при ConnectError
- [x] Writer pipeline тест: ровно 2 LLM вызова (queries + generation), нет ReAct agent
- [x] Все модифицированные тесты проходят (32 passed)

---

### Phase 6: Chapter Splitting Fix + Writer Pipeline Improvements
**Status**: ✅ Complete
**Objective**: Исправить BUG-2 (chapters = "Part 1, Part 2" вместо заголовков), убрать лишний LLM call в Writer (deterministic queries от objectives), починить Instruct-prefix в Architect search, добавить query attribution.
**Depends on**: Phase 5

**Tasks**:
- [x] **6.1 — Chapter splitting via TOC + chunk headings** ✅
  - `_chapters_from_chunks()` в `pipeline.py` — группировка по `headings[0]`
  - Fallback на `split_markdown_by_chapters()` если нет headings
  - 3 call sites заменены
- [x] **6.2 — Deterministic queries from objectives (ADR-058)** ✅
  - `_generate_queries()` стала sync, без LLM
  - queries = `[lesson_title]` + `[каждый objective]` + `[title + heading]`
  - Экономия 1 LLM вызова × N уроков
- [x] **6.3 — Writer query attribution** ✅
  - `_retrieve_and_rerank()` возвращает `list[tuple[str, str]]`
  - `[Source N] (retrieved by: "query")` в промпте генерации
- [x] **6.4 — Architect search_documents Instruct-prefix fix** ✅
  - `search_documents()` использует `embed_queries()` с Instruct-prefix
- [x] **6.5 — Disable VLM picture description** ✅
  - `convert_do_picture_description: false` в `docling_client.py`

**Verification**:
- [x] Тесты chapter splitting: 3 теста pass (group by heading, fallback, order)
- [x] Тест deterministic queries: 2 теста pass (objectives, headings)
- [x] Тест query attribution: prompt содержит `retrieved by:` для каждого source
- [x] Тест search_documents: `embed_queries()` вызывается с Instruct-prefix
- [ ] Re-ingest `2512.24601v1.pdf` → chapters map имеет реальные заголовки (manual step)

---

### Phase 7: Chunk-Aware Chapter Intros
**Status**: ⬜ Not Started
**Objective**: Увеличить introductions для summarizer до ~2000 символов, используя целые чанки. Текущая логика останавливается ДО чанка, который превышает лимит — нужно включать его (inclusive threshold), чтобы LLM получала больше контекста для educational profile.
**Depends on**: Phase 6

**Tasks**:
- [ ] **7.1 — Inclusive chunk threshold in `_extract_chapter_intros`**
  - Изменить логику: добавлять чанки пока не превысим 2000, тот чанк который превысил — тоже берём, дальше стоп
  - Тесты

**Verification**:
- [ ] Тест: чанки 700+600+800 → берутся все 3 (2100 > 2000, но третий включён)
- [ ] Re-ingest и проверка quality summary

---

### Phase 8: Chunk Quality & LLM Config
**Status**: ⬜ Not Started
**Objective**: Улучшить качество чанков (убрать библиографию через LLM-классификатор, включить распознавание формул) и улучшить генерацию (thinking mode, увеличенный max_tokens).
**Depends on**: Phase 7

**Tasks**:
- [ ] **8.1 — LLM heading classifier при ingestion**
  - После получения чанков от Docling, извлечь уникальные headings
  - Один LLM вызов с `with_structured_output(HeadingClassification)` (JSON schema)
  - Prompt: "Какие из этих headings НЕ содержат образовательного контента?"
  - Отфильтровать чанки с skip_headings ДО индексации в ChromaDB
  - Сохранять skip_headings в metadata профиля документа
- [ ] **8.2 — Formula enrichment в Docling**
  - Добавить `convert_do_formula_enrichment: true` в `_submit_task()` в `docling_client.py`
  - PUA-символы (\uf06d, \uf028) заменяются LaTeX формулами
- [ ] **8.3 — LLM max_tokens + thinking mode**
  - `llm_max_tokens`: 8192 → 64000
  - `llm_enable_thinking`: false → true
  - Обновить config.py defaults

**Verification**:
- [ ] Тест: heading classifier возвращает JSON с skip_headings для References/Bibliography
- [ ] Re-ingest документа → чанки с библиографией отсутствуют в ChromaDB
- [ ] Формулы в чанках содержат LaTeX вместо PUA-символов
- [ ] Writer генерирует уроки с thinking mode (проверить в Langfuse)

