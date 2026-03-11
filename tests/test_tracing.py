"""Tests for Langfuse tracing integration."""

from unittest.mock import MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# get_langfuse_handler
# ---------------------------------------------------------------------------

def _make_settings(**overrides):
    """Create a Settings instance with test defaults."""
    from scorm_agents.config import Settings

    defaults = {
        "langfuse_enabled": False,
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


@patch("scorm_agents.tracing.CallbackHandler", create=True)
def test_handler_created_when_enabled(mock_handler_cls):
    """Langfuse handler is created when enabled with valid keys."""
    from scorm_agents.tracing import get_langfuse_handler

    mock_handler_cls.return_value = MagicMock()

    with patch("scorm_agents.tracing.CallbackHandler", mock_handler_cls):
        # Re-import to pick up mock
        import importlib
        import scorm_agents.tracing as tracing_mod
        importlib.reload(tracing_mod)

    # Since get_langfuse_handler uses a lazy import, let's mock at call time
    settings = _make_settings(
        langfuse_enabled=True,
        langfuse_public_key="pk-test-123",
        langfuse_secret_key="sk-test-456",
        langfuse_host="http://test:3000",
    )

    with patch("langfuse.langchain.CallbackHandler") as MockCB:
        MockCB.return_value = MagicMock()
        handler = get_langfuse_handler(settings)

    assert handler is not None
    MockCB.assert_called_once_with(
        public_key="pk-test-123",
        secret_key="sk-test-456",
        host="http://test:3000",
    )


# ---------------------------------------------------------------------------
# get_trace_url
# ---------------------------------------------------------------------------

def test_trace_url_none_when_no_handler():
    """get_trace_url returns None when handler is None."""
    from scorm_agents.tracing import get_trace_url

    assert get_trace_url(None) is None


def test_trace_url_returns_url():
    """get_trace_url extracts URL from handler."""
    from scorm_agents.tracing import get_trace_url

    handler = MagicMock()
    handler.get_trace_url.return_value = "https://langfuse.example.com/trace/123"
    assert get_trace_url(handler) == "https://langfuse.example.com/trace/123"


def test_trace_url_handles_exception():
    """get_trace_url returns None on exception."""
    from scorm_agents.tracing import get_trace_url

    handler = MagicMock()
    handler.get_trace_url.side_effect = RuntimeError("no trace")
    assert get_trace_url(handler) is None


# ---------------------------------------------------------------------------
# Callbacks threading verification
# ---------------------------------------------------------------------------

def test_create_llm_accepts_callbacks():
    """create_llm accepts callbacks parameter."""
    from scorm_agents.clients.llm import create_llm

    settings = _make_settings()
    mock_cb = MagicMock()

    with patch("scorm_agents.clients.llm.ChatOpenAI") as MockChat:
        MockChat.return_value = MagicMock()
        create_llm(settings, callbacks=[mock_cb])

    # Verify callbacks kwarg was passed
    call_kwargs = MockChat.call_args[1]
    assert call_kwargs["callbacks"] == [mock_cb]


def test_create_embeddings_accepts_callbacks():
    """create_embeddings accepts callbacks parameter."""
    from scorm_agents.clients.embeddings import create_embeddings

    settings = _make_settings()
    mock_cb = MagicMock()

    with patch("scorm_agents.clients.embeddings.OpenAIEmbeddings") as MockEmb:
        MockEmb.return_value = MagicMock()
        create_embeddings(settings, callbacks=[mock_cb])

    call_kwargs = MockEmb.call_args[1]
    assert call_kwargs["callbacks"] == [mock_cb]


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
