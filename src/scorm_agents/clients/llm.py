"""LLM client wrapper using LangChain's ChatOpenAI (ADR-007, ADR-008)."""

from __future__ import annotations

from langchain_openai import ChatOpenAI

from scorm_agents.config import Settings


def create_llm(
    settings: Settings,
    callbacks: list | None = None,
    guided_json: dict | None = None,
    response_format: dict | None = None,
    **overrides,
) -> ChatOpenAI:
    """Create an LLM client from settings.

    Thinking mode is disabled by default (ADR-010).
    Pass enable_thinking=True in overrides for Architect Agent reasoning.

    Guided JSON mode uses vLLM's structured output to guarantee valid JSON
    matching the provided schema. This eliminates manual JSON parsing errors.

    Args:
        settings: Application settings with LLM endpoint config.
        callbacks: Optional LangChain callbacks (e.g. Langfuse handler).
        guided_json: Optional JSON Schema dict for vLLM guided_json mode (legacy).
        response_format: Optional OpenAI-standard response_format dict for
            structured output (preferred over guided_json).
        **overrides: Additional kwargs passed to ChatOpenAI.
            Special key: enable_thinking (bool) — controls Qwen thinking mode.

    Returns:
        Configured ChatOpenAI instance.
    """
    enable_thinking = overrides.pop("enable_thinking", settings.llm_enable_thinking)
    # Pop callbacks — must NOT leak into ChatOpenAI constructor (unsupported).
    # Callers should pass callbacks at invoke-time via config={"callbacks": ...}.
    overrides.pop("callbacks", None)

    # Build extra_body with chat_template_kwargs and optional guided_json
    extra_body = {
        "chat_template_kwargs": {
            "enable_thinking": enable_thinking,
        }
    }
    if guided_json is not None:
        extra_body["guided_json"] = guided_json

    # Build model_kwargs for OpenAI-standard response_format
    model_kwargs = {}
    if response_format is not None:
        model_kwargs["response_format"] = response_format

    return ChatOpenAI(
        model=settings.llm_model,
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
        request_timeout=settings.llm_timeout,
        max_retries=3,
        extra_body=extra_body,
        model_kwargs=model_kwargs,
        **overrides,
    )
