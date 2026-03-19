---
phase: 1
level: 2
researched_at: 2026-03-19
---

# Phase 1 Research — Golden Dataset Creation

## Questions Investigated

1. Как устроен retrieval pipeline и что именно мы измеряем?
2. Какой формат chunk ID и метаданных используется?
3. Какой объём данных нужен для статистически значимого golden dataset?
4. Какой метод создания golden dataset оптимален: ручная разметка, LLM-ассистированная, или RAGAS-автоген?
5. Какой формат хранения golden dataset best practice?

## Findings

### 1. Retrieval Pipeline Architecture

Retrieval проходит через:
1. **Embedding**: `Qwen3-Embedding-8B` (OpenAI-compatible API, порт 8001)
2. **VectorStore**: ChromaDB (cosine similarity, persistent, `data/chroma/`)
3. **Filtering**: `retrieval_similarity_threshold=0.45` (max cosine distance)
4. **Top-N**: `retrieval_n_results=15` per query, `retrieval_top_n=10` final

Два поверхности retrieval:
- **Architect** `search_documents()` → top-20, без distance filter
- **Writer** `search_chunks()` → top-15, с distance filter `≤0.45`, dedup against chapter reads

**Для evaluation**: измеряем core vector retrieval (ChromaDB query), а не agent-level filtering. Это даёт чистую метрику качества embeddings + chunking + similarity search.

**Sources:**
- `src/scorm_agents/ingestion/store.py` — VectorStore.query()
- `src/scorm_agents/architect/tools.py` — search_documents()
- `src/scorm_agents/writer/tools.py` — search_chunks()
- `src/scorm_agents/config.py` — retrieval settings

### 2. Chunk ID Format & Metadata

Chunk IDs: `{doc_id}_{chunk_index}` (e.g., `digital_twin_book_42`)

Metadata per chunk:
- `doc_id`: filename stem (`digital_twin_book`, `lets-go`)
- `doc_name`: original filename (`digital_twin_book.pdf`)
- `headings`: JSON array of hierarchical headings
- `chunk_index`: integer position in document

Chunking: Docling HybridChunker, `max_tokens=512`, `merge_peers=True`, tokenizer `Qwen/Qwen3-Embedding-8B`

Document volumes:
- `digital_twin_book`: ~1981 chunks (Docling output), ~740 chunks (test_chunking)
- `lets-go`: ~1687 chunks (Docling output)

**Recommendation:** Chunk IDs `{doc_id}_{chunk_index}` — stable и deterministic. Можно использовать как `relevant_chunk_ids` в golden dataset.

### 3. Golden Dataset Size Requirements

Из литературы и best practices:
- **Минимум**: 30–50 пар для базовой статистической значимости
- **Рекомендуемый**: 50–100 пар для надёжных метрик
- **Оптимально**: 10–15 queries per document, разнообразие по сложности

Для наших 2 документов: **25–30 queries per document** = 50–60 пар total — хороший баланс.

**Sources:**
- https://medium.com/data-science-at-microsoft/the-path-to-a-golden-dataset-or-how-to-evaluate-your-rag-045e23d1f13f
- https://klu.ai/glossary/golden-dataset

### 4. Creation Method: Semi-Automated (LLM + Human Review)

| Метод | Pros | Cons |
|-------|------|------|
| **Ручная разметка** | Highest quality | Очень трудоёмко, ~2–4 min/pair |
| **LLM-автоген (RAGAS)** | Fast, scalable | Может генерировать trivial queries |
| **Semi-auto (рекомендуемый)** | Баланс качества и скорости | Требует review pass |

**Рекомендуемый подход — Semi-Automated:**
1. **Вручную** выбрать 50–60 chunks из обоих документов (stratified по headings)
2. **LLM** генерирует 1–2 natural-language queries для каждого chunk
3. **Вручную** verify queries + добавить дополнительные relevant chunk IDs (один query может быть релевантен нескольким chunks)
4. **Скрипт** формализует в JSON

**Почему не RAGAS TestsetGenerator**: требует установки ragas, добавляет зависимость. Наш LLM (Qwen3.5-122B) вполне способен генерировать queries. Простой Python скрипт проще и прозрачнее.

### 5. Golden Dataset Format

```json
{
  "version": "1.0",
  "created_at": "2026-03-19",
  "description": "Golden dataset for retrieval evaluation",
  "queries": [
    {
      "query_id": "q001",
      "query": "Что такое цифровой двойник?",
      "relevant_chunk_ids": ["digital_twin_book_12", "digital_twin_book_15"],
      "doc_scope": "digital_twin_book",
      "difficulty": "easy",
      "category": "definition"
    }
  ]
}
```

Поля:
- `query_id`: уникальный ID запроса
- `query`: natural-language search query (как бы его задал пользователь)
- `relevant_chunk_ids`: **list** of chunk IDs, содержащих ответ
- `doc_scope`: ограничение по документу (optional)
- `difficulty`: `easy` / `medium` / `hard`
- `category`: тип запроса: `definition`, `procedure`, `comparison`, `factual`

**Файл**: `tests/fixtures/golden_dataset.json`

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Evaluation target | Core vector retrieval (ChromaDB query) | Чистая метрика без agent behavior noise |
| Dataset size | 50–60 pairs | Достаточно для P@k/R@k с двух документов |
| Creation method | Semi-automated (LLM + human review) | Баланс качества и скорости |
| Storage format | JSON file in `tests/fixtures/` | Версионируется в git, доступен в pytest |
| Chunk ID format | `{doc_id}_{chunk_index}` | Уже используется в pipeline, stable |
| Query language | Русский и английский | Документы на обоих языках |

## Patterns to Follow

- **Stratified sampling**: выбирать chunks из разных глав/секций, не концентрировать
- **Multi-relevance**: каждый query может иметь несколько relevant chunks (1–5)
- **Query difficulty gradation**: mix of easy (factual) и hard (multi-hop, comparison) queries
- **Deterministic IDs**: chunk IDs зависят от порядка chunking → **фиксировать dataset после конкретного инстанса chunking**

## Anti-Patterns to Avoid

- **Only trivial queries**: "Какое название документа?" — не тестирует semantic retrieval
- **Single-chunk relevance**: каждый query с ровно 1 relevant chunk — нереалистично
- **Copy-paste from chunks**: query не должен быть прямой цитатой из chunk text
- **Ignoring heading context**: chunks contextualized with headings — queries должны учитывать это

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| chromadb | existing | VectorStore queries in evaluation |
| pytest | existing | Test runner |
| – | – | Никаких новых зависимостей |

## Risks

- **Chunk ID instability**: если перезапустить ingestion, chunk indices могут измениться → **mitigation**: зафиксировать ChromaDB snapshot или добавить regression test для chunk count
- **Subjectivity**: какие chunks "relevant" — subjective → **mitigation**: 2+ relevant chunks per query, lenient threshold
- **Document language**: `digital_twin_book` на русском, `lets-go` на английском — embedding model handles both, но queries должны быть на языке документа

## Open Questions for Planning

1. Генерировать golden dataset **автоматически скриптом** (быстрее, но требует LLM call) или **вручную** (точнее, но медленнее)?
2. Хранить golden dataset **в tests/fixtures/** или **в отдельной data/ директории**?
3. Нужно ли **проверять что ChromaDB уже заindexирована** перед evaluation, или evaluation script сам запускает ingestion?

## Ready for Planning

- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
