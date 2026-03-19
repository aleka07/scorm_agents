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
**Status**: ⬜ Not Started
**Objective**: Создать размеченный набор пар `(query, relevant_chunk_ids)` на основе тестовых документов. Каждая пара содержит поисковый запрос и список chunk ID, которые являются релевантным ответом на этот запрос. Минимум 30–50 пар для статистической значимости.

### Phase 2: Evaluation Harness
**Status**: ⬜ Not Started
**Objective**: Реализовать evaluation pipeline: функции расчёта Precision@k, Recall@k для произвольного k. Запускаемый через `uv run pytest tests/test_retrieval_evaluation.py`. Принимает golden dataset + результаты retrieval, выдаёт метрики.

### Phase 3: Baseline Measurement
**Status**: ⬜ Not Started
**Objective**: Прогнать текущий RAG pipeline (Qwen3-Embedding-8B, cosine similarity, top-15) через evaluation harness на golden dataset. Зафиксировать baseline Precision@5, Recall@10 в Markdown-отчёте.

### Phase 4: Metric Reporting & CI
**Status**: ⬜ Not Started
**Objective**: Генерация Markdown/JSON отчётов с breakdown по query. Интеграция в CI через pytest. Опциональная отправка метрик в Langfuse.
