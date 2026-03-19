---
phase: 3
level: 3
researched_at: 2026-03-19
---

# Phase 3 Research — Baseline Measurement

## Questions Investigated

1. Что уже готово из Phase 2 и что нужно дописать для baseline measurement?
2. Совпадает ли retrieval в harness с продуктовым retrieval (Writer agent)?
3. В каком формате сохранять baseline отчёт (Markdown / JSON)?
4. Какие параметры конфигурации зафиксировать в baseline snapshot?
5. Есть ли риски при запуске evaluation на live инфраструктуре?

## Findings

### 1. Existing Infrastructure from Phase 2

Evaluation pipeline **полностью готов** к использованию:

| Component | File | Status |
|-----------|------|--------|
| Metric functions | `src/scorm_agents/evaluation/metrics.py` | ✅ P@k, R@k, MRR, NDCG@k |
| Evaluation harness | `src/scorm_agents/evaluation/harness.py` | ✅ Load dataset → embed → query → compute |
| CLI runner | `src/scorm_agents/evaluation/__main__.py` | ✅ Table output to stdout |
| Golden dataset | `tests/fixtures/golden_dataset.json` | ✅ 60+ queries, 6 documents |
| Unit tests | `tests/test_retrieval_evaluation.py` | ✅ 16 unit + 2 integration tests |

**Что нужно дописать:**
1. **Baseline runner script** — запускает harness и сохраняет результаты в файлы
2. **Markdown report** — baseline_report.md с таблицей метрик, конфигурацией, датой
3. **JSON export** — полный structured output с per-query breakdown

CLI `__main__.py` уже делает table output, но **не сохраняет** результаты в файл и не записывает конфигурацию pipeline.

### 2. Harness vs Production Retrieval — Key Difference

**Критический инсайт:** Harness (`harness.py`) и продуктовый Writer agent используют **разные** retrieval pipelines:

| Feature | Harness (`harness.py`) | Writer (`writer/agent.py`) |
|---------|----------------------|---------------------------|
| Embedding | `embed_query()` → ChromaDB | Same |
| Results limit | `n_results=k` (parameter) | `retrieval_n_results=15` |
| Threshold filter | ❌ Not applied | ✅ `retrieval_similarity_threshold=0.45` |
| Reranker | ❌ Not applied | ❌ Disabled (`reranker_enabled=false`) |

**Implications:**
- Harness measures **raw cosine retrieval** quality without post-processing
- Production pipeline дополнительно фильтрует по `retrieval_similarity_threshold=0.45` (cosine distance), что может удалять слабо-релевантные чанки
- Baseline будет чуть выше реального production recall, т.к. harness не отбрасывает "низко-уверенные" результаты
- **Решение:** документировать разницу в отчёте; harness intentionally measures pure retrieval capability

### 3. Report Format

**Markdown report** (человекочитаемый):
```markdown
# Baseline Retrieval Metrics

## Pipeline Configuration
- Embedding model: Qwen3-Embedding-8B
- Vector store: ChromaDB (cosine similarity)
- k values: 5, 10, 15

## Results
| Metric   |    @5 |   @10 |   @15 |
|----------|-------|-------|-------|
| precision| 0.XXX | 0.XXX | 0.XXX |
| recall   | 0.XXX | 0.XXX | 0.XXX |
| ndcg     | 0.XXX | 0.XXX | 0.XXX |
| mrr      | 0.XXX |   —   |   —   |
```

**JSON export** (machine-readable, для Phase 4 CI):
```json
{
  "metadata": {
    "run_timestamp": "...",
    "pipeline_config": { ... },
    "dataset_version": "1.0",
    "num_queries": 60
  },
  "aggregate": { ... },
  "per_query": [ ... ]
}
```

**Recommendation:** сохранять оба формата. Markdown в `.gsd/phases/3/baseline_report.md` (для чтения), JSON в `reports/baseline_YYYYMMDD_HHMMSS.json` (для CI/сравнения).

### 4. Configuration Snapshot

Параметры для записи в baseline (из `Settings`):

| Setting | Current Value | Source |
|---------|--------------|--------|
| `embedding_base_url` | `http://192.168.0.129:8001/v1` | `.env` |
| `embedding_model` | `Qwen3-Embedding-8B` (path) | `.env` |
| `chroma_persist_dir` | `./data/chroma` | `.env` |
| `retrieval_n_results` | `15` | config default |
| `retrieval_similarity_threshold` | `0.45` | config default |
| `reranker_enabled` | `false` | config default |
| `chunk_max_tokens` | `512` | config default |

Необходимо записать **все** retrieval-relevant параметры в JSON для воспроизводимости.

### 5. Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Embedding service offline (192.168.0.129:8001) | Evaluation fails | Pre-check connectivity; script should fail fast with clear message |
| ChromaDB empty or stale | Misleading metrics | `store.count()` check + validate chunk IDs match golden dataset |
| Golden dataset chunk IDs drift | Zero recall on affected queries | Run `validate_golden_dataset.py` before baseline |
| Long execution (60+ queries × embedding call) | 1-2 min | Acceptable; async calls help |

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Script location | `scripts/run_baseline.py` | Consistent with `scripts/` convention (validate_golden_dataset.py already there) |
| Markdown output | `.gsd/phases/3/baseline_report.md` | Co-located with phase docs |
| JSON output | `reports/baseline_{timestamp}.json` | Machine-readable, versionable |
| Reuse harness | Yes, extend `__main__.py` or write thin script | Harness is tested and ready |
| Config snapshot | Include all retrieval settings in JSON | Reproducibility across runs |
| Threshold filtering | Not add to harness | Measure pure retrieval; document difference |

## Patterns to Follow

- **Reuse `EvaluationHarness.evaluate()`** — don't rewrite retrieval logic
- **`dataclasses.asdict()`** for JSON serialization of `EvaluationResult`
- **Pre-flight checks**: verify ChromaDB populated + embedding service alive
- **Timestamp in filenames**: `baseline_20260319_211000.json` для версионирования

## Anti-Patterns to Avoid

- **Don't hardcode service URLs** — always use `get_settings()`
- **Don't save report only to stdout** — must persist to files
- **Don't skip config snapshot** — future comparisons need to know what was measured
- **Don't duplicate harness logic** — thin wrapper around existing `EvaluationHarness`

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| No new deps | – | Entire stack from Phase 2 is sufficient |

## Ready for Planning

- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
