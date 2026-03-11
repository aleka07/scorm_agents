"""LLM client wrapper using LangChain's ChatOpenAI (ADR-007, ADR-008)."""

from __future__ import annotations

from langchain_openai import ChatOpenAI

from scorm_agents.config import Settings


def create_llm(
    settings: Settings,
    callbacks: list | None = None,
    **overrides,
) -> ChatOpenAI:
    """Create an LLM client from settings.

    Thinking mode is disabled by default (ADR-010).
    Pass enable_thinking=True in overrides for Architect Agent reasoning.

    Args:
        settings: Application settings with LLM endpoint config.
        callbacks: Optional LangChain callbacks (e.g. Langfuse handler).
        **overrides: Additional kwargs passed to ChatOpenAI.
            Special key: enable_thinking (bool) — controls Qwen thinking mode.

    Returns:
        Configured ChatOpenAI instance.
    """
    enable_thinking = overrides.pop("enable_thinking", settings.llm_enable_thinking)

    # Note: callbacks NOT passed to constructor — ChatOpenAI doesn't support it.
    # Langfuse v4 traces LLM calls via OTEL auto-instrumentation.
    return ChatOpenAI(
        model=settings.llm_model,
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
        extra_body={
            "chat_template_kwargs": {
                "enable_thinking": enable_thinking,
            }
        },
        **overrides,
    )
