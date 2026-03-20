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
**Status**: ⬜ Not Started
**Objective**: Исправить BUG-2 (chapters = "Part 1, Part 2" вместо заголовков), убрать лишний LLM call в Writer (deterministic queries от objectives), починить Instruct-prefix в Architect search, добавить query attribution.
**Depends on**: Phase 5

**Tasks**:
- [ ] **6.1 — Chapter splitting via TOC + chunk headings**
  - Новая функция `split_chunks_by_toc()` в `chapter_extractor.py`
  - Группировка чанков по `headings[0]` с привязкой к `native_toc`
  - Обновить `pipeline.py` для использования нового подхода
- [ ] **6.2 — Deterministic queries from objectives (ADR-058)**
  - Убрать LLM call в `_generate_queries()` — заменить на детерминистический подход
  - queries = `[lesson_title]` + `[каждый objective]` + `[title + heading]` для `relevant_headings`
  - Экономия 1 LLM вызова × N уроков
- [ ] **6.3 — Writer query attribution**
  - Трекинг query → chunk в `_retrieve_and_rerank()`
  - `[Source N] (retrieved by: "query")` в промпте генерации
- [ ] **6.4 — Architect search_documents Instruct-prefix fix**
  - `search_documents()` в `architect/tools.py` использует `aembed_query()` без Instruct-prefix
  - Заменить на `embed_queries()` из `clients/embeddings.py`
- [ ] **6.5 — Disable VLM picture description** ✅
  - `convert_do_picture_description: false` в `docling_client.py`

**Verification**:
- [ ] Тесты chapter splitting: чанки с TOC → named chapters (не "Part N")
- [ ] Тест deterministic queries: queries собраны из title + objectives без LLM
- [ ] Тест query attribution: каждый Source в промпте содержит query info
- [ ] Тест search_documents: embedding query использует Instruct-prefix
- [ ] Re-ingest `2512.24601v1.pdf` → chapters map имеет реальные заголовки


