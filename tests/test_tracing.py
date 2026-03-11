"""Tests for Langfuse tracing integration."""

import os
from unittest.mock import MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# get_langfuse_handler
# ---------------------------------------------------------------------------

def _make_settings(**overrides):
    """Create a Settings instance with test defaults."""
    from scorm_agents.config import Settings

    defaults = {
        "langfuse_enabled": True,
        "langfuse_public_key": "",
        "langfuse_secret_key": "",
        "langfuse_host": "http://localhost:3000",
    }
    defaults.update(overrides)
    return Settings(**defaults)


def test_handler_none_when_disabled():
    """Langfuse handler returns None when disabled."""
    from scorm_agents.tracing import get_langfuse_handler

    settings = _make_settings(langfuse_enabled=False)
    assert get_langfuse_handler(settings) is None


def test_handler_none_when_missing_keys():
    """Langfuse handler returns None when keys are missing."""
    from scorm_agents.tracing import get_langfuse_handler

    settings = _make_settings(langfuse_enabled=True, langfuse_public_key="", langfuse_secret_key="")
    assert get_langfuse_handler(settings) is None


@patch("langfuse.langchain.CallbackHandler")
def test_handler_created_when_enabled(MockCB):
    """Langfuse handler is created when enabled with valid keys."""
    from scorm_agents.tracing import get_langfuse_handler

    MockCB.return_value = MagicMock()

    settings = _make_settings(
        langfuse_enabled=True,
        langfuse_public_key="pk-test-123",
        langfuse_secret_key="sk-test-456",
        langfuse_host="http://test:3000",
    )

    handler = get_langfuse_handler(settings)

    assert handler is not None
    # Verify env vars were set
    assert os.environ.get("LANGFUSE_PUBLIC_KEY") == "pk-test-123"
    assert os.environ.get("LANGFUSE_SECRET_KEY") == "sk-test-456"
    assert os.environ.get("LANGFUSE_HOST") == "http://test:3000"
    MockCB.assert_called_once()


# ---------------------------------------------------------------------------
# get_trace_url
# ---------------------------------------------------------------------------

def test_trace_url_none_when_no_handler():
    """get_trace_url returns None when handler is None."""
    from scorm_agents.tracing import get_trace_url

    assert get_trace_url(None) is None


def test_trace_url_returns_url():
    """get_trace_url builds URL from last_trace_id and settings host."""
    from scorm_agents.tracing import get_trace_url

    handler = MagicMock()
    handler.last_trace_id = "abc-123"
    settings = _make_settings(langfuse_host="http://langfuse.example.com:3000")
    assert get_trace_url(handler, settings) == "http://langfuse.example.com:3000/trace/abc-123"


def test_trace_url_none_when_no_trace_id():
    """get_trace_url returns None when no trace was recorded."""
    from scorm_agents.tracing import get_trace_url

    handler = MagicMock()
    handler.last_trace_id = None
    assert get_trace_url(handler) is None


def test_trace_url_default_host_when_no_settings():
    """get_trace_url uses default host when settings not provided."""
    from scorm_agents.tracing import get_trace_url

    handler = MagicMock()
    handler.last_trace_id = "trace-456"
    assert get_trace_url(handler) == "http://localhost:3000/trace/trace-456"


# ---------------------------------------------------------------------------
# Callbacks threading verification
# ---------------------------------------------------------------------------

def test_create_llm_accepts_callbacks():
    """create_llm accepts callbacks parameter without error."""
    from scorm_agents.clients.llm import create_llm

    settings = _make_settings()
    mock_cb = MagicMock()

    with patch("scorm_agents.clients.llm.ChatOpenAI") as MockChat:
        MockChat.return_value = MagicMock()
        create_llm(settings, callbacks=[mock_cb])

    # callbacks should NOT be forwarded to constructor (Langfuse v4 uses OTEL)
    call_kwargs = MockChat.call_args[1]
    assert "callbacks" not in call_kwargs


def test_create_embeddings_accepts_callbacks():
    """create_embeddings accepts callbacks parameter without error."""
    from scorm_agents.clients.embeddings import create_embeddings

    settings = _make_settings()
    mock_cb = MagicMock()

    with patch("scorm_agents.clients.embeddings.OpenAIEmbeddings") as MockEmb:
        MockEmb.return_value = MagicMock()
        create_embeddings(settings, callbacks=[mock_cb])

    # callbacks should NOT be forwarded to constructor (Langfuse v4 uses OTEL)
    call_kwargs = MockEmb.call_args[1]
    assert "callbacks" not in call_kwargs


def test_pipeline_accepts_none_callbacks():
    """Verify pipeline function signatures accept callbacks=None without error."""
    import inspect
    from scorm_agents.pipeline import run_pipeline
    from scorm_agents.ingestion.pipeline import ingest_documents
    from scorm_agents.architect.agent import run_architect
    from scorm_agents.writer.agent import write_lesson
    from scorm_agents.assessment.agent import generate_lesson_assessment

    for fn in [run_pipeline, ingest_documents, run_architect, write_lesson, generate_lesson_assessment]:
        sig = inspect.signature(fn)
        assert "callbacks" in sig.parameters, f"{fn.__name__} missing callbacks parameter"
        param = sig.parameters["callbacks"]
        assert param.default is None, f"{fn.__name__} callbacks default should be None"
