"""Unit tests for the progress module."""

import time
from unittest.mock import MagicMock

from scorm_agents.progress import (
    ConsoleReporter,
    ProgressCallback,
    ProgressEvent,
    StageTracker,
    StageType,
    create_stage_tracker,
)


def test_progress_event_creation():
    """ProgressEvent populates all fields correctly."""
    event = ProgressEvent(
        stage=StageType.INGESTION,
        status="progress",
        message="Converting doc.pdf",
        detail={"doc_name": "doc.pdf"},
    )
    assert event.stage == StageType.INGESTION
    assert event.status == "progress"
    assert event.message == "Converting doc.pdf"
    assert event.detail == {"doc_name": "doc.pdf"}
    assert event.timestamp > 0
    assert event.elapsed is None


def test_stage_tracker_lifecycle():
    """StageTracker start/update/complete flow with auto-calculated timing."""
    events: list[ProgressEvent] = []

    def capture(event: ProgressEvent) -> None:
        events.append(event)

    tracker = StageTracker(StageType.INGESTION, capture)
    tracker.start("Begin")
    time.sleep(0.05)
    tracker.update("Working...", detail={"step": 1})
    tracker.complete("Done", detail={"total": 42})

    assert len(events) == 3
    assert events[0].status == "started"
    assert events[1].status == "progress"
    assert events[1].detail == {"step": 1}
    assert events[2].status == "completed"
    assert events[2].elapsed is not None
    assert events[2].elapsed >= 0.04  # at least ~50ms
    assert events[2].detail == {"total": 42}


def test_stage_tracker_context_manager():
    """StageTracker works as a context manager."""
    events: list[ProgressEvent] = []

    def capture(event: ProgressEvent) -> None:
        events.append(event)

    with StageTracker(StageType.PACKAGING, capture) as tracker:
        tracker.update("Zipping...")

    assert len(events) == 3  # started, progress, completed
    assert events[0].status == "started"
    assert events[2].status == "completed"


def test_stage_tracker_context_manager_error():
    """StageTracker emits error event on exception."""
    events: list[ProgressEvent] = []

    def capture(event: ProgressEvent) -> None:
        events.append(event)

    try:
        with StageTracker(StageType.ARCHITECT, capture) as tracker:
            raise ValueError("test error")
    except ValueError:
        pass

    assert len(events) == 2  # started, error
    assert events[1].status == "error"
    assert "test error" in events[1].message


def test_stage_tracker_none_callback():
    """StageTracker with None callback does not raise."""
    tracker = StageTracker(StageType.INGESTION, None)
    tracker.start("Begin")
    tracker.update("Working")
    tracker.complete("Done")
    # No exception = pass


def test_console_reporter_captures_events(capsys):
    """ConsoleReporter prints formatted output for events."""
    reporter = ConsoleReporter()

    reporter(ProgressEvent(stage=StageType.INGESTION, status="started", message="Begin"))
    reporter(ProgressEvent(stage=StageType.INGESTION, status="progress", message="📄 Converting..."))
    reporter(ProgressEvent(stage=StageType.INGESTION, status="completed", message="Done", elapsed=12.3))

    output = capsys.readouterr().out
    assert "Document Ingestion" in output
    assert "Converting" in output
    assert "✅" in output
    assert "12.3s" in output


def test_summary_includes_all_stages(capsys):
    """ConsoleReporter summary prints timing for all completed stages."""
    reporter = ConsoleReporter()

    # Simulate two stages completing
    reporter(ProgressEvent(stage=StageType.INGESTION, status="completed", message="Done", elapsed=10.5))
    reporter(ProgressEvent(stage=StageType.PACKAGING, status="completed", message="Done", elapsed=2.1))

    reporter.summary()

    output = capsys.readouterr().out
    assert "Pipeline Summary" in output
    assert "Document Ingestion" in output
    assert "SCORM Packaging" in output
    assert "Total" in output


def test_create_stage_tracker_factory():
    """create_stage_tracker returns a StageTracker instance."""
    tracker = create_stage_tracker(StageType.ASSESSMENT, None)
    assert isinstance(tracker, StageTracker)
