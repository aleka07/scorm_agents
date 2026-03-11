"""Structured progress reporting for the SCORM Agents pipeline.

Defines typed progress events, a stage-tracking helper, and a console reporter
that replaces ad-hoc ``typer.echo`` calls with a formal event system.

No external dependencies — stdlib + typer only.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


# ---------------------------------------------------------------------------
# Event types
# ---------------------------------------------------------------------------

class StageType(str, Enum):
    """Pipeline stages that emit progress events."""

    INGESTION = "ingestion"
    ARCHITECT = "architect"
    CONTENT_GENERATION = "content_generation"
    ASSESSMENT = "assessment"
    PACKAGING = "packaging"


# Human-readable labels and stage numbering
_STAGE_LABELS: dict[StageType, tuple[int, str]] = {
    StageType.INGESTION: (1, "Document Ingestion"),
    StageType.ARCHITECT: (2, "Course Structure Design"),
    StageType.CONTENT_GENERATION: (3, "Content & Assessment"),
    StageType.ASSESSMENT: (3, "Content & Assessment"),  # same visual stage
    StageType.PACKAGING: (4, "SCORM Packaging"),
}

TOTAL_VISUAL_STAGES = 4


@dataclass
class ProgressEvent:
    """A single progress event emitted by a pipeline stage."""

    stage: StageType
    status: str  # "started" | "progress" | "completed" | "error"
    message: str
    detail: dict[str, Any] | None = None
    timestamp: float = field(default_factory=time.time)
    elapsed: float | None = None


# Callable type alias for progress callbacks
ProgressCallback = Callable[[ProgressEvent], None]


# ---------------------------------------------------------------------------
# Stage tracker helper
# ---------------------------------------------------------------------------

class StageTracker:
    """Context-manager-style helper that auto-calculates timing for a stage.

    Usage::

        tracker = StageTracker(StageType.INGESTION, callback)
        tracker.start("Beginning document ingestion")
        tracker.update("Converting policy.pdf", detail={"doc_name": "policy.pdf"})
        tracker.complete(detail={"total_docs": 3, "total_chunks": 231})

    Or as a context manager::

        with StageTracker(StageType.INGESTION, callback) as tracker:
            tracker.update("Converting...")
        # auto-completes on exit
    """

    def __init__(self, stage: StageType, callback: ProgressCallback | None) -> None:
        self._stage = stage
        self._callback = callback
        self._start_time: float | None = None

    def _emit(self, status: str, message: str, detail: dict[str, Any] | None = None) -> None:
        if self._callback is None:
            return
        elapsed = None
        if self._start_time is not None and status in ("completed", "error"):
            elapsed = time.time() - self._start_time
        event = ProgressEvent(
            stage=self._stage,
            status=status,
            message=message,
            detail=detail,
            elapsed=elapsed,
        )
        self._callback(event)

    def start(self, message: str = "", detail: dict[str, Any] | None = None) -> None:
        """Emit a *started* event and record the start time."""
        self._start_time = time.time()
        self._emit("started", message, detail)

    def update(self, message: str, detail: dict[str, Any] | None = None) -> None:
        """Emit a *progress* event."""
        self._emit("progress", message, detail)

    def complete(self, message: str = "", detail: dict[str, Any] | None = None) -> None:
        """Emit a *completed* event with elapsed time."""
        self._emit("completed", message, detail)

    def error(self, message: str, detail: dict[str, Any] | None = None) -> None:
        """Emit an *error* event with elapsed time."""
        self._emit("error", message, detail)

    # Context manager support
    def __enter__(self) -> "StageTracker":
        self.start()
        return self

    def __exit__(self, exc_type: type | None, exc_val: BaseException | None, exc_tb: Any) -> None:
        if exc_type is not None:
            self.error(str(exc_val))
        else:
            self.complete()


def create_stage_tracker(
    stage: StageType, callback: ProgressCallback | None
) -> StageTracker:
    """Factory for creating a stage tracker."""
    return StageTracker(stage, callback)


# ---------------------------------------------------------------------------
# Console reporter
# ---------------------------------------------------------------------------

def _format_elapsed(seconds: float) -> str:
    """Format elapsed seconds as a human-readable string."""
    if seconds < 60:
        return f"{seconds:.1f}s"
    minutes = int(seconds) // 60
    secs = seconds - minutes * 60
    return f"{minutes}m {secs:.0f}s"


class ConsoleReporter:
    """Prints structured, emoji-rich progress to the console.

    Implements the ``ProgressCallback`` protocol — pass ``reporter`` (the
    instance itself) wherever a ``ProgressCallback`` is expected.
    """

    def __init__(self) -> None:
        self._stage_timings: list[tuple[str, float]] = []
        self._current_stage_label: str | None = None
        self._current_stage_start: float | None = None

    # -- ProgressCallback protocol ------------------------------------------

    def __call__(self, event: ProgressEvent) -> None:
        """Handle a progress event and print formatted output."""
        stage_num, stage_label = _STAGE_LABELS.get(
            event.stage, (0, event.stage.value)
        )

        if event.status == "started":
            self._current_stage_label = stage_label
            self._current_stage_start = event.timestamp
            header = f"═══ Stage {stage_num}/{TOTAL_VISUAL_STAGES}: {stage_label} ═══"
            print(f"\n{header}")
            if event.message:
                print(f"  {event.message}")

        elif event.status == "progress":
            print(f"  {event.message}")

        elif event.status == "completed":
            elapsed_str = ""
            if event.elapsed is not None:
                elapsed_str = f" ({_format_elapsed(event.elapsed)})"
                # Record timing for summary
                self._stage_timings.append((stage_label, event.elapsed))
            msg = event.message or f"{stage_label} complete"
            print(f"✅ {msg}{elapsed_str}")

        elif event.status == "error":
            elapsed_str = ""
            if event.elapsed is not None:
                elapsed_str = f" ({_format_elapsed(event.elapsed)})"
            msg = event.message or f"{stage_label} failed"
            print(f"❌ {msg}{elapsed_str}")

    # -- Summary ------------------------------------------------------------

    def summary(self) -> None:
        """Print a final timing summary table for all completed stages."""
        if not self._stage_timings:
            return

        # De-duplicate stage labels (content + assessment share a stage)
        seen: dict[str, float] = {}
        for label, elapsed in self._stage_timings:
            if label in seen:
                seen[label] += elapsed
            else:
                seen[label] = elapsed

        total = sum(seen.values())

        print("\n════════════════════════════════════")
        print(" Pipeline Summary")
        print("════════════════════════════════════")
        for label, elapsed in seen.items():
            print(f"  {label:<20s} {_format_elapsed(elapsed):>8s}")
        print("  " + "─" * 28)
        print(f"  {'Total':<20s} {_format_elapsed(total):>8s}")
        print("════════════════════════════════════\n")
