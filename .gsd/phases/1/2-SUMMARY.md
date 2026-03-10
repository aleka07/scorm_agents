# Plan 1.2 Summary: LLM, Embedding & Reranker Client Wrappers

## Completed
- `src/scorm_agents/clients/__init__.py` — exports `create_llm`, `create_embeddings`, `RerankerClient`
- `src/scorm_agents/clients/llm.py` — `create_llm()` factory using `ChatOpenAI` with `extra_body` for vLLM thinking mode control (ADR-010)
- `src/scorm_agents/clients/embeddings.py` — `create_embeddings()` factory using `OpenAIEmbeddings`
- `src/scorm_agents/clients/reranker.py` — `RerankerClient` async httpx client targeting vLLM `/v1/score` endpoint, returns `RerankResult` dataclass

## Verification
```
$ uv run python -c "from scorm_agents.clients import create_llm, create_embeddings, RerankerClient; print('All imports OK')"
All imports OK

$ uv run python -c "from scorm_agents.config import get_settings; from scorm_agents.clients.llm import create_llm; s = get_settings(); llm = create_llm(s); print(f'LLM model: {llm.model_name}')"
LLM model: Qwen3.5-122B-A10B-NVFP4
```
