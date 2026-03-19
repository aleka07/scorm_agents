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
**Status**: ⬜ Not Started
**Objective**: Генерация Markdown/JSON отчётов с breakdown по query. Интеграция в CI через pytest. Опциональная отправка метрик в Langfuse.

---

### Phase 5: Critical RAG Pipeline Fixes & Writer Simplification
**Status**: ⬜ Not Started
**Objective**: Исправить критические проблемы RAG в основном pipeline и упростить Writer agent. Получить честные Precision@k / Recall@k для публикации.
**Depends on**: Phase 3

**Tasks**:
- [ ] **5.1 — Evaluation Harness: убрать doc_scope фильтрацию**
  - `harness.py`: сделать `doc_scope` опциональным параметром `evaluate()`, по умолчанию `None` (поиск по всему корпусу)
  - `run_baseline.py`: добавить флаг `--no-scope` для corpus-wide evaluation
  - Перезапустить baseline — получить реалистичные метрики
- [ ] **5.2 — Writer: заменить ReAct agent на retrieve-then-generate**
  - Убрать `create_react_agent` из `writer/agent.py`
  - Новый flow: (1) сгенерировать 3-5 запросов через LLM, (2) выполнить retrieval 1-2 раунда, (3) передать контекст в LLM для генерации урока
  - Максимум 2-3 RAG вызова на урок, не полный автономный агент
  - Сохранить `search_chunks` как функцию (не tool), убрать `get_chapter_text` и `list_available_chapters`
- [ ] **5.3 — Baseline с честными метриками**
  - Прогнать `run_baseline.py --no-scope` на полном корпусе
  - Зафиксировать Precision@5, Recall@10 как baseline для публикации
  - Сравнить с doc_scope метриками для analysis section

**Verification**:
- [ ] Precision@k, Recall@k вычислены без doc_scope → реалистичные цифры (ожидаемо ниже 1.0)
- [ ] Writer генерирует уроки за ≤3 RAG вызова (нет бесконечных циклов)
- [ ] Все существующие тесты проходят (`uv run pytest tests/ -k "not evaluation"`)
