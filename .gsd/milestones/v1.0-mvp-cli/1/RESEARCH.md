# Phase 1 Research — Project Foundation & Infrastructure

> **Discovery Level**: 0 (Skip)
> **Rationale**: All work follows standard Python project patterns. Dependencies are well-known libraries with established APIs. All architectural decisions pre-made (ADR-007 through ADR-012).

## Dependencies (ADR-011)

| Package | Purpose | Version |
|---------|---------|---------|
| `langchain-openai` | `ChatOpenAI` + `OpenAIEmbeddings` wrappers | latest |
| `langgraph` | Agent framework (not used in Phase 1, but installed) | latest |
| `typer` | CLI framework | latest |
| `pydantic-settings` | `.env` configuration with validation | latest |
| `httpx` | Async HTTP client for reranker `/v1/score` | latest |

## Key Patterns (from KI)

- `ChatOpenAI(openai_api_base=..., openai_api_key="EMPTY")` for local vLLM
- `OpenAIEmbeddings` for embedding client (vLLM `/v1/embeddings`)
- Custom async `httpx` client for reranker (non-standard `/v1/score` endpoint)
- Thinking mode control: `extra_body={"chat_template_kwargs": {"enable_thinking": False}}`

## No Further Research Needed

All decisions are captured in DECISIONS.md (ADR-007 through ADR-012).
