# Baseline Retrieval Metrics

## Pipeline Configuration

| Parameter | Value |
|-----------|-------|
| `embedding_base_url` | `http://192.168.0.129:8001/v1` |
| `embedding_model` | `/root/.cache/huggingface/hub/Qwen3-Embedding-8B` |
| `chroma_persist_dir` | `./data/chroma` |
| `retrieval_n_results` | `15` |
| `retrieval_similarity_threshold` | `0.45` |
| `reranker_enabled` | `False` |
| `reranker_model` | `N/A` |
| `chunk_max_tokens` | `512` |

## Aggregate Results

| Metric       |       @5 |      @10 |      @15 |
|--------------|----------|----------|----------|
| precision    |   0.0080 |   0.0054 |   0.0046 |
| recall       |   0.0401 |   0.0544 |   0.0688 |
| ndcg         |   0.0301 |   0.0345 |   0.0382 |
| mrr          |   0.0296 |        — |        — |

## Note

> The evaluation harness retrieves the top-k chunks by cosine similarity **without** applying the production similarity threshold filter (`0.45`). This measures raw retrieval quality independent of threshold tuning.

---

- **Timestamp**: 2026-03-19T12:09:50.950997+00:00
- **Dataset version**: v1.0
- **Queries evaluated**: 349
- **k values**: [5, 10, 15]
