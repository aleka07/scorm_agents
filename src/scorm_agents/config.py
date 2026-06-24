"""Configuration management using pydantic-settings (ADR-009)."""

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file.

    All settings can be overridden via environment variables
    prefixed with SCORM_ (e.g. SCORM_LLM_BASE_URL).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="SCORM_",
        case_sensitive=False,
        extra="ignore",
    )

    # LLM Service (ADR-012)
    llm_base_url: str = "http://localhost:8000/v1"
    llm_model: str = "Qwen3.5-122B-A10B-NVFP4"
    llm_api_key: str = "EMPTY"
    llm_temperature: float = 0.3
    llm_max_tokens: int = 16384
    llm_enable_thinking: bool = False  # ADR-010
    llm_timeout: float = (
        600.0  # seconds — 10 min per individual LLM request (not total pipeline)
    )

    # Embedding Service (ADR-012)
    embedding_base_url: str = "http://localhost:8001/v1"
    embedding_model: str = "Qwen/Qwen3-Embedding-8B"
    embedding_api_key: str = "EMPTY"
    embedding_timeout: float = 120.0  # seconds — per embedding request (hang guard)
    embedding_max_retries: int = 3

    # Reranker Service (ADR-012)
    reranker_base_url: str = "http://localhost:8002/v1"
    reranker_model: str = "Qwen/Qwen3-Reranker-8B"
    reranker_api_key: str = "EMPTY"
    reranker_top_n: int = 10
    reranker_enabled: bool = False  # ADR-034 — bypass reranker by default
    retrieval_top_n: int = 10  # ADR-036 — cosine-ranked top-N when reranker off
    retrieval_similarity_threshold: float = 0.45  # ADR-P2 — max cosine distance (1-similarity); chunks above this are filtered
    retrieval_n_results: int = 15  # ADR-P2 — per-query ChromaDB results limit

    # Chunking (HybridChunker)
    chunk_max_tokens: int = 512
    chunk_merge_peers: bool = True

    # Small Document Handling (Complete Preservation Mode)
    complete_preservation_mode: Literal["auto", "always", "never"] = "auto"
    small_doc_page_threshold: int = 20
    small_doc_word_threshold: int = 10000
    small_doc_chunk_tokens: int = 1000
    small_doc_bypass_retrieval: bool = (
        True  # Skip vector search for small docs, pass all chunks to LLM
    )

    # Summarization (Map-Reduce)
    summarize_concurrency: int = 10  # parallel heading-group LLM calls

    # ChromaDB
    chroma_persist_dir: str = "./data/chroma"

    # Output
    output_dir: str = "./output"

    # Langfuse Observability (enabled by default)
    langfuse_enabled: bool = True
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "http://localhost:3000"

    # Docling Serve (GPU-accelerated, optional — empty = use local Docling)
    docling_serve_url: str = ""
    docling_max_retries: int = 3  # ADR-056 — retry on Docker restart
    docling_retry_delay: float = 30.0  # seconds between retries

    # Course defaults
    default_mastery_score: int = 70

    # Agent guardrails (ADR-050)
    architect_recursion_limit: int = 30  # ~15 tool cycles per invocation
    architect_max_chapters_per_doc: int = 5  # per-doc chapter read limit
    # Hard cap on a single lesson's content generation. A hung writer call
    # (e.g. an LLM/embedding request that never returns) is converted into a
    # failed lesson instead of blocking the whole course via asyncio.gather.
    # Generous vs. the ~6 min typical run; catches true hangs (40+ min).
    lesson_content_timeout: float = 1200.0  # seconds (20 min)

    # Number of iterative question-generation passes per lesson. Each pass is a
    # separate LLM call that sees prior questions to diversify. 3 passes yields
    # ~18-30 questions/lesson but only ~10/module are used in the test, so the
    # default is 1 pass (~6-10 questions/lesson) — the dominant cost in the
    # pipeline. Bump back up if you want a richer Question Bank.
    assessment_passes: int = 1

    # Guidance limits for user structure approval workflow (GUID-03, GUID-08)
    max_guidance_length: int = Field(default=2000, alias="SCORM_MAX_GUIDANCE_LENGTH")
    max_structure_iterations: int = Field(
        default=3, alias="SCORM_MAX_STRUCTURE_ITERATIONS"
    )
    structure_timeout: int = Field(default=60, alias="SCORM_STRUCTURE_TIMEOUT")

    # Question Bank database path (QBANK-01)
    question_bank_db_path: str = Field(
        default="data/question_bank.db", alias="SCORM_QUESTION_BANK_DB_PATH"
    )

    # Question selection seed for reproducibility (QBANK-04, D-12, D-13)
    question_seed: str = Field(default="auto", alias="SCORM_QUESTION_SEED")


def get_settings() -> Settings:
    """Create and return a Settings instance."""
    return Settings()
