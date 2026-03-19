---
phase: 2
level: 2
researched_at: 2026-03-19
---

# Phase 2 Research — Evaluation Harness

## Questions Investigated

1. Какой API вызывать для retrieval? Как сделать embedding query → ChromaDB query программно?
2. Как вычислять Precision@k и Recall@k? Какие формулы и edge cases?
3. Куда положить evaluation code? Отдельный модуль vs тестовый файл?
4. Нужны ли дополнительные зависимости (ranx, trec_eval, etc.) или хватит чистого Python?
5. Как организовать pytest-интеграцию: тест-маркеры, fixtures, skip если ChromaDB не доступна?

## Findings

### 1. Retrieval API — Integration Points

Для evaluation нужны 2 вызова:

**Step 1: Embed query** — `embed_query(embeddings_client, query)` из `src/scorm_agents/ingestion/embedder.py`
```python
from langchain_openai import OpenAIEmbeddings
from scorm_agents.ingestion.embedder import embed_query

embeddings_client = OpenAIEmbeddings(
    base_url=settings.embedding_base_url,
    model=settings.embedding_model,
    api_key=settings.embedding_api_key,
)
query_vec = await embed_query(embeddings_client, query_text)
```

**Step 2: Query ChromaDB** — `VectorStore.query()` из `src/scorm_agents/ingestion/store.py`
```python
from scorm_agents.ingestion.store import VectorStore

store = VectorStore(settings)
results = store.query(
    query_embeddings=[query_vec],
    n_results=k,  # e.g. 5, 10, 15
    include=["metadatas"],  # don't need documents/distances for evaluation
)
retrieved_ids = results["ids"][0]  # list of chunk IDs
```

**Key insight**: VectorStore.query() возвращает `{"ids": [[...]], "metadatas": [[...]], "distances": [[...]]}` — обёртка ChromaDB, IDs уже в порядке от ближайшего к дальнему.

**Factory**: `create_embeddings()` из `src/scorm_agents/clients/embeddings.py` создаёт сконфигурированный `OpenAIEmbeddings`.

**Sources:**
- `src/scorm_agents/ingestion/embedder.py` — embed_query()
- `src/scorm_agents/ingestion/store.py` — VectorStore.query()
- `src/scorm_agents/clients/embeddings.py` — create_embeddings()
- `src/scorm_agents/config.py` — Settings

### 2. Metric Formulas

**Precision@k** = |{relevant ∩ retrieved@k}| / k

- Что доля из top-k результатов является релевантной
- Range: [0.0, 1.0]
- Edge case: если k=0, Precision=0 (по конвенции)

**Recall@k** = |{relevant ∩ retrieved@k}| / |{relevant}|

- Какая доля всех релевантных документов вошла в top-k
- Range: [0.0, 1.0]
- Edge case: если |relevant|=0, Recall=0 (невалидный query, должен быть пойман validation)

**Оба** зависят от пересечения множеств, что делает реализацию тривиальной:
```python
def precision_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    if k == 0:
        return 0.0
    top_k = retrieved[:k]
    hits = sum(1 for r in top_k if r in relevant)
    return hits / k

def recall_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 0.0
    top_k = retrieved[:k]
    hits = sum(1 for r in top_k if r in relevant)
    return hits / len(relevant)
```

**Дополнительные метрики (Nice-to-Have из ROADMAP)**:

**MRR** (Mean Reciprocal Rank) = 1/|Q| × Σ 1/rank_i (rank первого релевантного)
**NDCG@k** — normalized discounted cumulative gain (binary relevance → упрощённый вариант)

**Recommendation**: реализовать все 4 метрики в одном модуле. MRR и NDCG@k почти бесплатны по коду.

### 3. Code Architecture

**Вариант A**: Всё в тестовом файле `tests/test_retrieval_evaluation.py`
- Pros: pytest сразу видит
- Cons: логика метрик замешана с test fixtures, нельзя переиспользовать в скриптах

**Вариант B (рекомендуемый)**: Модуль `src/scorm_agents/evaluation/` + тонкий тест
```
src/scorm_agents/evaluation/
├── __init__.py
├── metrics.py        # precision_at_k, recall_at_k, mrr, ndcg_at_k
└── harness.py        # EvaluationHarness class: load dataset, run retrieval, compute metrics

tests/
└── test_retrieval_evaluation.py   # pytest wrapper: loads harness, asserts minimum thresholds
```

**Pros:**
- Метрики можно вызвать из CLI: `uv run python -m scorm_agents.evaluation`
- Легко расширять (Phase 4: reporting)
- Тесты тонкие и чистые

**Recommendation:** Вариант B. Модуль `evaluation/` с `metrics.py` (pure functions) и `harness.py` (orchestration).

### 4. Dependencies

Никаких новых зависимостей не нужно. IR-метрики — чистая арифметика над множествами.

Альтернативы рассмотрены и отвергнуты:

| Library | Verdict | Rationale |
|---------|---------|-----------|
| **ranx** | ❌ | Overkill, тянет numpy/scipy, наши метрики — 5 строк кода |
| **trec_eval** | ❌ | Внешняя утилита, не Python |
| **ragas** | ❌ | LLM-as-judge метрики, не наш use case (IR metrics) |

### 5. Pytest Integration

**Fixture**: shared `golden_dataset` fixture loading JSON
```python
@pytest.fixture(scope="module")
def golden_dataset():
    path = Path("tests/fixtures/golden_dataset.json")
    with open(path) as f:
        return json.load(f)
```

**Marker**: `@pytest.mark.evaluation` — чтобы можно было запускать отдельно
```bash
uv run pytest -m evaluation tests/test_retrieval_evaluation.py -v
```

**Skip**: если ChromaDB пуста или embedding service недоступен:
```python
@pytest.fixture(scope="module")
def store():
    settings = get_settings()
    s = VectorStore(settings)
    if s.count() == 0:
        pytest.skip("ChromaDB empty — run ingestion first")
    return s
```

**Conftest registration**: добавить marker в `conftest.py` или `pyproject.toml`:
```ini
[tool.pytest.ini_options]
markers = ["evaluation: retrieval quality evaluation tests (require live infra)"]
```

### 6. Existing Evaluation Pattern (RAG_Test)

В `RAG_Test/results/evaluation_20260317_103722.json` уже есть ранний прототип evaluation:
- Считает `precision` и `mrr` per query
- Проверяет `garbage_in_results` (качество chunking)
- Формат: `{"config": {...}, "stages": {"retrieval": {"queries": [...]}}}`

**Отличия нашего Phase 2 подхода:**
1. **Golden dataset вместо LLM-judge**: наш golden dataset содержит pre-labeled `relevant_chunk_ids` — не нужно спрашивать LLM оценивать relevance
2. **Формальные IR метрики**: P@k, R@k для нескольких k, не только общий precision
3. **pytest integration**: запускается через `uv run pytest`, а не отдельным скриптом
4. **Больший масштаб**: 60+ queries vs 10 queries в RAG_Test

**Recommendation**: не переиспользовать RAG_Test код, а написать чистый модуль. RAG_Test служил для ad-hoc анализа с другим форматом chunk_max_tokens (2048 vs 512).

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Code location | `src/scorm_agents/evaluation/` module | Переиспользование в CLI, reporting, CI |
| Metrics | P@k, R@k, MRR, NDCG@k | P@k, R@k — must-have; MRR, NDCG — cheap to add |
| k values | 5, 10, 15 | Matches ROADMAP spec; 15 = current retrieval_n_results |
| Dependencies | None new | Pure Python arithmetic |
| Test marker | `@pytest.mark.evaluation` | Separate from unit tests, requires live infra |
| Test runner | `uv run pytest -m evaluation` | Standard, matches project convention |
| Golden dataset | `tests/fixtures/golden_dataset.json` | Already created in Phase 1 |
| Harness class | `EvaluationHarness` | Load dataset, run all queries, aggregate results |

## Patterns to Follow

- **Pure metric functions**: `metrics.py` — no side effects, only set operations
- **Async retrieval**: embed_query is async → harness must be async, test uses `pytest-asyncio`
- **Structured output**: harness returns dataclass/dict with per-query + aggregate results
- **Existing config**: use `get_settings()` for all service URLs, thresholds

## Anti-Patterns to Avoid

- **Hardcoded k values**: pass k as parameter, not hardcode in metric functions
- **Mixing metric logic with I/O**: metrics.py should not import ChromaDB or embeddings
- **Skipping aggregate stats**: always compute mean + per-query breakdown
- **Ignoring async**: embedding calls are async — don't wrap in sync and block

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| chromadb | existing | VectorStore queries |
| langchain-openai | existing | OpenAIEmbeddings for embed_query |
| pytest-asyncio | existing | Async test support |
| – | – | No new dependencies |

## Risks

- **Embedding service unavailable**: тесты require live vLLM embedding server → **mitigation**: pytest.skip if connection fails
- **ChromaDB data mismatch**: golden dataset chunk IDs assume specific ingestion run → **mitigation**: validate_golden_dataset.py already checks this, run it before evaluation
- **Async event loop in pytest**: pytest-asyncio configuration can conflict → **mitigation**: already used in project, `@pytest.mark.asyncio` is standard

## Ready for Planning

- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
