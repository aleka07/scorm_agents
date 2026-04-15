---
phase: 1
plan: 1
wave: 1
---

# Plan 1.1: Project Scaffold & Configuration

## Objective
Set up the full project structure with `uv`, create the `src/scorm_agents/` package layout, and implement the configuration system with `pydantic-settings`. This is the foundation that all subsequent plans depend on.

## Context
- .gsd/SPEC.md — Project structure, tech stack, infrastructure endpoints
- .gsd/DECISIONS.md — ADR-009 (.env + pydantic-settings), ADR-011 (phase-scoped deps), ADR-012 (service endpoints)
- .gsd/REQUIREMENTS.md — REQ-01 (project structure), REQ-02 (config management)

## Tasks

<task type="auto">
  <name>Initialize uv project</name>
  <files>pyproject.toml, .python-version</files>
  <action>
    Initialize a Python project using `uv init` in the project root.
    
    Configure `pyproject.toml`:
    - name: `scorm-agents`
    - python: `>=3.12`
    - Use `src/` layout: set `[tool.setuptools.packages.find]` or equivalent
    - Add Phase 1 dependencies (ADR-011):
      - `langchain-openai`
      - `langgraph`
      - `typer`
      - `pydantic-settings`
      - `httpx`
    - Add dev dependencies: `pytest`, `pytest-asyncio`
    
    Run `uv sync` to create venv and lockfile.
    
    Do NOT install docling, chromadb, or other Phase 2+ dependencies.
  </action>
  <verify>
    uv run python -c "import langchain_openai; import langgraph; import typer; import pydantic_settings; import httpx; print('All Phase 1 deps OK')"
  </verify>
  <done>pyproject.toml exists with correct deps, `uv sync` succeeds, all imports work</done>
</task>

<task type="auto">
  <name>Create package structure and configuration</name>
  <files>
    src/scorm_agents/__init__.py
    src/scorm_agents/config.py
    .env.example
  </files>
  <action>
    Create the source package directory: `src/scorm_agents/`
    
    Create `src/scorm_agents/__init__.py` with version string `__version__ = "0.1.0"`.
    
    Create `src/scorm_agents/config.py` using `pydantic-settings` (ADR-009):
    
    ```python
    from pydantic_settings import BaseSettings, SettingsConfigDict
    
    class Settings(BaseSettings):
        model_config = SettingsConfigDict(
            env_file=".env",
            env_prefix="SCORM_",
            case_sensitive=False,
        )
        
        # LLM Service (ADR-012)
        llm_base_url: str = "http://192.168.8.7:8000/v1"
        llm_model: str = "Qwen3.5-122B-A10B-NVFP4"
        llm_api_key: str = "EMPTY"
        llm_temperature: float = 0.7
        llm_max_tokens: int = 8192
        llm_enable_thinking: bool = False  # ADR-010
        
        # Embedding Service (ADR-012)
        embedding_base_url: str = "http://192.168.8.7:8001/v1"
        embedding_model: str = "Qwen/Qwen3-Embedding-8B"
        embedding_api_key: str = "EMPTY"
        
        # Reranker Service (ADR-012)
        reranker_base_url: str = "http://192.168.8.7:8002/v1"
        reranker_model: str = "Qwen/Qwen3-Reranker-8B"
        reranker_api_key: str = "EMPTY"
        reranker_top_n: int = 10
        
        # ChromaDB (future phases)
        chroma_persist_dir: str = "./data/chroma"
        
        # Output
        output_dir: str = "./output"
        
        # Course defaults
        default_mastery_score: int = 70
    
    def get_settings() -> Settings:
        return Settings()
    ```
    
    Create `.env.example` with all settings documented with comments.
    
    Do NOT use `env_nested_delimiter` — keep it flat.
    Ensure all defaults match ADR-012 endpoints.
  </action>
  <verify>
    uv run python -c "from scorm_agents.config import get_settings; s = get_settings(); print(f'LLM: {s.llm_base_url}'); print(f'Embed: {s.embedding_base_url}'); print(f'Reranker: {s.reranker_base_url}'); print('Config OK')"
  </verify>
  <done>Settings class loads defaults correctly, .env.example exists with documentation</done>
</task>

## Success Criteria
- [ ] `uv sync` succeeds with all Phase 1 deps installed
- [ ] `src/scorm_agents/` package is importable
- [ ] `Settings` class has all required fields with correct defaults
- [ ] `.env.example` documents all configuration options
