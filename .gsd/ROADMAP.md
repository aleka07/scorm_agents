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

### Phase 5: Writer Simplification & Honest Baseline
**Status**: ⬜ Not Started
**Objective**: Упростить Writer agent и получить честные Precision@k / Recall@k для публикации.
**Depends on**: Phase 3

**Tasks**:
- [x] **5.1 — Evaluation rewrite: consolidate + remove doc_scope** ✅
  - Модуль `evaluation/` переписан с нуля в `src/scorm_agents/evaluation/`
  - `harness.py` по умолчанию ищет по всему корпусу (`use_doc_scope=False`)
  - `baseline.py` — CLI runner с JSON/MD отчётами
  - `golden.py` — генерация + валидация golden dataset
  - 42 unit-теста проходят
- [ ] **5.2 — Writer: заменить ReAct agent на retrieve-then-generate**
  - Убрать `create_react_agent` из `writer/agent.py`
  - Новый flow: (1) сгенерировать 3-5 запросов через LLM, (2) выполнить retrieval 1-2 раунда, (3) передать контекст в LLM для генерации урока
  - Максимум 2-3 RAG вызова на урок, не полный автономный агент
  - Сохранить `search_chunks` как функцию (не tool), убрать `get_chapter_text` и `list_available_chapters`
- [ ] **5.3 — Baseline с честными метриками**
  - Прогнать `uv run python -m scorm_agents.evaluation.baseline` на полном корпусе
  - Зафиксировать Precision@5, Recall@10 как baseline для публикации
  - Сравнить с doc_scope метриками (`--doc-scope`) для analysis section

**Verification**:
- [x] Precision@k, Recall@k вычислены без doc_scope → 42 unit-теста проходят
- [ ] Writer генерирует уроки за ≤3 RAG вызова (нет бесконечных циклов)
- [ ] Все существующие тесты проходят

