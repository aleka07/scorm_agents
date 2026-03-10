---
phase: 1
plan: 2
wave: 1
---

# Plan 1.2: LLM, Embedding & Reranker Client Wrappers

## Objective
Create async-first client wrappers (ADR-007) for all three model services: LLM (`ChatOpenAI`), Embeddings (`OpenAIEmbeddings`), and Reranker (custom `httpx`). These clients will be used in all subsequent phases for document processing, agent reasoning, and retrieval.

## Context
- .gsd/SPEC.md — Infrastructure table, tech stack, RAG strategy
- .gsd/DECISIONS.md — ADR-007 (async-first), ADR-008 (LangChain wrappers + custom reranker), ADR-010 (thinking disabled)
- .gsd/REQUIREMENTS.md — REQ-03 (client wrappers)
- src/scorm_agents/config.py — Settings class (from Plan 1.1)

## Tasks

<task type="auto">
  <name>Create LLM and Embedding clients</name>
  <files>src/scorm_agents/clients/__init__.py, src/scorm_agents/clients/llm.py, src/scorm_agents/clients/embeddings.py</files>
  <action>
    Create `src/scorm_agents/clients/` package.
    
    Create `src/scorm_agents/clients/llm.py`:
    ```python
    from langchain_openai import ChatOpenAI
    from scorm_agents.config import Settings
    
    def create_llm(settings: Settings, **overrides) -> ChatOpenAI:
        """Create LLM client from settings.
        
        Thinking mode is disabled by default (ADR-010).
        Pass enable_thinking=True in overrides for Architect Agent reasoning.
        """
        enable_thinking = overrides.pop("enable_thinking", settings.llm_enable_thinking)
        
        return ChatOpenAI(
            model=settings.llm_model,
            openai_api_base=settings.llm_base_url,
            openai_api_key=settings.llm_api_key,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
            model_kwargs={
                "extra_body": {
                    "chat_template_kwargs": {
                        "enable_thinking": enable_thinking,
                    }
                }
            },
            **overrides,
        )
    ```
    
    Create `src/scorm_agents/clients/embeddings.py`:
    ```python
    from langchain_openai import OpenAIEmbeddings
    from scorm_agents.config import Settings
    
    def create_embeddings(settings: Settings) -> OpenAIEmbeddings:
        """Create embedding client from settings."""
        return OpenAIEmbeddings(
            model=settings.embedding_model,
            openai_api_base=settings.embedding_base_url,
            openai_api_key=settings.embedding_api_key,
        )
    ```
    
    IMPORTANT for `model_kwargs` / `extra_body`:
    - Verify exact parameter name by checking `langchain-openai` docs
    - The thinking control may need `extra_body` at the top level of ChatOpenAI, not nested in model_kwargs
    - Test and adjust as needed during execution
    
    Do NOT add health checks here — those go in the CLI (Plan 1.3).
  </action>
  <verify>
    uv run python -c "
    from scorm_agents.config import get_settings
    from scorm_agents.clients.llm import create_llm
    from scorm_agents.clients.embeddings import create_embeddings
    s = get_settings()
    llm = create_llm(s)
    emb = create_embeddings(s)
    print(f'LLM model: {llm.model_name}')
    print(f'Embedding model: {emb.model}')
    print('Client creation OK')
    "
  </verify>
  <done>LLM and embedding clients instantiate without errors using Settings defaults</done>
</task>

<task type="auto">
  <name>Create Reranker client</name>
  <files>src/scorm_agents/clients/reranker.py</files>
  <action>
    Create `src/scorm_agents/clients/reranker.py` with custom async httpx client (ADR-008):
    
    ```python
    import httpx
    from dataclasses import dataclass
    from scorm_agents.config import Settings
    
    @dataclass
    class RerankResult:
        index: int
        score: float
    
    class RerankerClient:
        """Async client for Qwen3-Reranker-8B via vLLM /v1/score endpoint.
        
        vLLM serves the reranker at /v1/score with request format:
        {
            "model": "Qwen/Qwen3-Reranker-8B",
            "text_1": "query text",
            "text_2": ["candidate 1", "candidate 2", ...]
        }
        
        Response format:
        {
            "data": [{"score": 0.95}, {"score": 0.72}, ...]
        }
        """
        
        def __init__(self, settings: Settings):
            self.base_url = settings.reranker_base_url
            self.model = settings.reranker_model
            self.top_n = settings.reranker_top_n
            self._client = httpx.AsyncClient(timeout=60.0)
        
        async def rerank(
            self, query: str, documents: list[str], top_n: int | None = None
        ) -> list[RerankResult]:
            """Rerank documents by relevance to query.
            
            Returns top_n results sorted by score descending.
            """
            top_n = top_n or self.top_n
            
            response = await self._client.post(
                f"{self.base_url}/score",
                json={
                    "model": self.model,
                    "text_1": query,
                    "text_2": documents,
                },
            )
            response.raise_for_status()
            
            data = response.json()["data"]
            results = [
                RerankResult(index=i, score=item["score"])
                for i, item in enumerate(data)
            ]
            results.sort(key=lambda r: r.score, reverse=True)
            return results[:top_n]
        
        async def close(self):
            await self._client.aclose()
        
        async def __aenter__(self):
            return self
        
        async def __aexit__(self, *args):
            await self.close()
    ```
    
    IMPORTANT:
    - Verify the exact vLLM `/v1/score` request/response format during execution
    - The endpoint path may be `/v1/score` or `/score` — check vLLM docs
    - Add proper error handling for connection failures
    
    Update `src/scorm_agents/clients/__init__.py` to export all three:
    ```python
    from scorm_agents.clients.llm import create_llm
    from scorm_agents.clients.embeddings import create_embeddings
    from scorm_agents.clients.reranker import RerankerClient
    ```
  </action>
  <verify>
    uv run python -c "
    from scorm_agents.config import get_settings
    from scorm_agents.clients.reranker import RerankerClient
    s = get_settings()
    client = RerankerClient(s)
    print(f'Reranker URL: {client.base_url}/score')
    print(f'Reranker model: {client.model}')
    print('Reranker client creation OK')
    "
  </verify>
  <done>RerankerClient instantiates correctly, has async rerank method with proper request format</done>
</task>

## Success Criteria
- [ ] `create_llm()` returns a configured `ChatOpenAI` with thinking disabled
- [ ] `create_embeddings()` returns a configured `OpenAIEmbeddings`
- [ ] `RerankerClient` has async `rerank()` method targeting `/v1/score`
- [ ] All clients use settings from `config.py`
- [ ] All three are importable from `scorm_agents.clients`
