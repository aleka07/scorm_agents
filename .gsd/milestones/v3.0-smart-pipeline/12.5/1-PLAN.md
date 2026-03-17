---
phase: 12.5
plan: 1
wave: 1
---

# Plan 12.5.1: Reranker Bypass — Config + Retrieval Logic + Health Check

## Objective
Make the Qwen3-Reranker-8B optional (ADR-034). When disabled (default), Writer Agent uses cosine-ranked retrieval directly from ChromaDB. Update health check to show reranker as "Disabled" when off (ADR-038). All reranker code stays intact for future re-enablement.

## Context
- .gsd/SPEC.md
- .gsd/phases/12.5/RESEARCH.md
- .gsd/DECISIONS.md (ADR-034, ADR-036, ADR-038)
- src/scorm_agents/config.py
- src/scorm_agents/writer/agent.py
- src/scorm_agents/cli.py

## Tasks

<task type="auto">
  <name>Add two new Settings fields</name>
  <files>src/scorm_agents/config.py</files>
  <action>
    Add two fields to the `Settings` class, after the existing `reranker_top_n` line (L43):

    ```python
    reranker_enabled: bool = False   # ADR-034 — bypass reranker by default
    retrieval_top_n: int = 15        # ADR-036 — cosine-ranked top-N when reranker off
    ```

    Env vars will auto-derive as `SCORM_RERANKER_ENABLED` and `SCORM_RETRIEVAL_TOP_N` via
    the existing `env_prefix="SCORM_"` in `SettingsConfigDict`.

    Do NOT change defaults for any existing fields.
  </action>
  <verify>
    ```bash
    uv run python -c "from scorm_agents.config import get_settings; s = get_settings(); print(f'reranker_enabled={s.reranker_enabled}, retrieval_top_n={s.retrieval_top_n}')"
    ```
    Expected: `reranker_enabled=False, retrieval_top_n=15`
  </verify>
  <done>Settings class has `reranker_enabled: bool = False` and `retrieval_top_n: int = 15`. Import succeeds.</done>
</task>

<task type="auto">
  <name>Add if/else in _retrieve_and_rerank() for cosine-ranked path</name>
  <files>src/scorm_agents/writer/agent.py</files>
  <action>
    Modify `_retrieve_and_rerank()` (L67-120) to support both modes:

    **When `settings.reranker_enabled is False` (new default):**
    1. Keep `n_results=50` per query, same ChromaDB call
    2. Change dedup dict from `dict[str, str]` to `dict[str, float]` (text → best distance)
    3. During retrieval loop, also capture `results["distances"][0]` alongside `results["documents"][0]`
    4. For each unique chunk, keep the **smallest** (best) distance
    5. After dedup, sort by distance ascending (most similar first)
    6. Return top `settings.retrieval_top_n` chunks

    **When `settings.reranker_enabled is True`:**
    Keep the existing code path unchanged (dedup by text → truncate → rerank).

    Implementation pattern:
    ```python
    async def _retrieve_and_rerank(settings, queries, lesson_title, doc_ids, callbacks=None):
        embeddings_client = create_embeddings(settings, callbacks=callbacks)
        store = VectorStore(settings)

        # Build doc_ids filter (unchanged)
        where = None
        if doc_ids:
            if len(doc_ids) == 1:
                where = {"doc_id": doc_ids[0]}
            else:
                where = {"doc_id": {"$in": doc_ids}}

        query_embeddings = await embeddings_client.aembed_documents(queries)

        if settings.reranker_enabled:
            # --- Reranker path (original behavior) ---
            all_chunks: dict[str, str] = {}
            for qe in query_embeddings:
                results = store.query(query_embeddings=[qe], n_results=50, where=where)
                for doc_text in results.get("documents", [[]])[0]:
                    if doc_text and doc_text not in all_chunks:
                        all_chunks[doc_text] = doc_text
            unique_chunks = list(all_chunks.values())
            if not unique_chunks:
                logger.warning("No chunks retrieved for queries: %s", queries)
                return []
            truncated_chunks = [c[:MAX_CHUNK_CHARS] for c in unique_chunks]
            async with RerankerClient(settings) as reranker:
                results = await reranker.rerank(
                    query=lesson_title, documents=truncated_chunks,
                    top_n=settings.reranker_top_n,
                )
            return [unique_chunks[r.index] for r in results]
        else:
            # --- Cosine-ranked path (ADR-036) ---
            best_dist: dict[str, float] = {}  # text → smallest cosine distance
            for qe in query_embeddings:
                results = store.query(query_embeddings=[qe], n_results=50, where=where)
                documents = results.get("documents", [[]])[0]
                distances = results.get("distances", [[]])[0]
                for doc_text, dist in zip(documents, distances):
                    if doc_text and (doc_text not in best_dist or dist < best_dist[doc_text]):
                        best_dist[doc_text] = dist
            if not best_dist:
                logger.warning("No chunks retrieved for queries: %s", queries)
                return []
            ranked = sorted(best_dist.items(), key=lambda x: x[1])
            top_n = settings.retrieval_top_n
            return [text for text, _dist in ranked[:top_n]]
    ```

    **What NOT to do:**
    - Do NOT delete `RerankerClient` import — reranker path still exists
    - Do NOT change VectorStore API or add `include` param
    - Do NOT change function signature (keep backward compatible)
  </action>
  <verify>
    Import check:
    ```bash
    uv run python -c "from scorm_agents.writer.agent import _retrieve_and_rerank; print('OK')"
    ```
  </verify>
  <done>_retrieve_and_rerank() has if/else branching on `settings.reranker_enabled`. Cosine path tracks best distances, sorts ascending, returns top `retrieval_top_n`.</done>
</task>

<task type="auto">
  <name>Conditional reranker health check</name>
  <files>src/scorm_agents/cli.py</files>
  <action>
    Modify `_health_check()` (L319-341) to skip the reranker HTTP ping when `settings.reranker_enabled is False`:

    ```python
    async def _health_check() -> None:
        import httpx
        from scorm_agents.config import get_settings

        settings = get_settings()

        services = {
            "LLM": f"{settings.llm_base_url}/models",
            "Embedding": f"{settings.embedding_base_url}/models",
        }

        async with httpx.AsyncClient(timeout=10.0) as client:
            for name, url in services.items():
                try:
                    response = await client.get(url)
                    response.raise_for_status()
                    models = response.json().get("data", [])
                    model_name = models[0]["id"] if models else "unknown"
                    typer.echo(f"✅ {name}: {model_name}")
                except Exception as e:
                    typer.echo(f"❌ {name}: {e}")

            # Reranker: conditional (ADR-038)
            if settings.reranker_enabled:
                url = f"{settings.reranker_base_url}/models"
                try:
                    response = await client.get(url)
                    response.raise_for_status()
                    models = response.json().get("data", [])
                    model_name = models[0]["id"] if models else "unknown"
                    typer.echo(f"✅ Reranker: {model_name}")
                except Exception as e:
                    typer.echo(f"❌ Reranker: {e}")
            else:
                typer.echo("⏭ Reranker: Disabled")
    ```

    **What NOT to do:**
    - Do NOT remove any imports
    - Do NOT change function signature
  </action>
  <verify>
    ```bash
    uv run python -c "import asyncio; from scorm_agents.cli import _health_check; print('import OK')"
    ```
  </verify>
  <done>Health check shows "⏭ Reranker: Disabled" when `reranker_enabled=False`, pings the endpoint when `True`.</done>
</task>

## Success Criteria
- [ ] `get_settings().reranker_enabled` returns `False` by default
- [ ] `get_settings().retrieval_top_n` returns `15` by default
- [ ] `_retrieve_and_rerank()` has if/else for reranker vs cosine path
- [ ] Cosine path tracks best distances, sorts ascending, returns top-N
- [ ] Reranker path is identical to pre-change behavior
- [ ] `_health_check()` shows "⏭ Reranker: Disabled" when off
- [ ] All imports succeed without error
