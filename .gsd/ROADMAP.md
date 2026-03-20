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

