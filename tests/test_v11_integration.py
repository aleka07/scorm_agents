"""V1.1 integration tests — validates all four milestone features together.

Tests are offline (no network, no live infrastructure) and validate:
1. Structured progress events for all pipeline stages
2. Langfuse handler threading through pipeline signatures
3. Goal flag influence on architect system prompt
4. Light theme CSS WCAG AA compliance
5. CLI help shows all v1.1 flags
6. Health command exists
"""

import inspect
import re
import subprocess
import time
from pathlib import Path


# ---------------------------------------------------------------------------
# 1. Progress events emitted for all stages
# ---------------------------------------------------------------------------


def test_progress_events_emitted_for_all_stages():
    """ConsoleReporter records events for all 4 visual stages with timings."""
    from scorm_agents.progress import (
        ConsoleReporter,
        ProgressEvent,
        StageType,
        StageTracker,
    )

    reporter = ConsoleReporter()

    # Simulate events for all pipeline stages
    for stage in (
        StageType.INGESTION,
        StageType.ARCHITECT,
        StageType.CONTENT_GENERATION,
        StageType.PACKAGING,
    ):
        tracker = StageTracker(stage, reporter)
        tracker.start(f"{stage.value} started")
        time.sleep(0.01)  # tiny delay for non-zero elapsed
        tracker.complete(f"{stage.value} done")

    # Verify reporter collected timings for all stages
    assert len(reporter._stage_timings) >= 4, (
        f"Expected at least 4 stage timings, got {len(reporter._stage_timings)}"
    )

    # Verify summary contains all visual stages
    import io
    from contextlib import redirect_stdout

    buf = io.StringIO()
    with redirect_stdout(buf):
        reporter.summary()

    summary_text = buf.getvalue()
    assert "Pipeline Summary" in summary_text
    assert "Document Ingestion" in summary_text
    assert "Course Structure Design" in summary_text
    assert "Content & Assessment" in summary_text
    assert "SCORM Packaging" in summary_text
    assert "Total" in summary_text


# ---------------------------------------------------------------------------
# 2. Langfuse handler threads to pipeline signatures
# ---------------------------------------------------------------------------


def test_langfuse_handler_threads_to_pipeline_signature():
    """All pipeline functions accept a `callbacks` parameter (default None)."""
    from scorm_agents.architect.agent import run_architect
    from scorm_agents.assessment.agent import generate_lesson_assessment
    from scorm_agents.ingestion.pipeline import ingest_documents
    from scorm_agents.pipeline import run_pipeline
    from scorm_agents.writer.agent import write_lesson

    functions = {
        "ingest_documents": ingest_documents,
        "run_architect": run_architect,
        "write_lesson": write_lesson,
        "generate_lesson_assessment": generate_lesson_assessment,
        "run_pipeline": run_pipeline,
    }

    for name, func in functions.items():
        sig = inspect.signature(func)
        assert "callbacks" in sig.parameters, (
            f"{name}() is missing 'callbacks' parameter"
        )
        param = sig.parameters["callbacks"]
        assert param.default is None, (
            f"{name}() 'callbacks' should default to None, got {param.default}"
        )


# ---------------------------------------------------------------------------
# 3. Goal flag modifies architect system prompt
# ---------------------------------------------------------------------------


def test_goal_flag_modifies_architect_system_prompt():
    """build_system_prompt adds a goals section when goals are provided."""
    from scorm_agents.architect.agent import SYSTEM_PROMPT, build_system_prompt

    # With goals — prompt should contain goals section
    prompt = build_system_prompt(goals=["Safety", "Equipment"])
    assert prompt.startswith(SYSTEM_PROMPT)
    assert "User-Defined Learning Goals" in prompt
    assert "Safety" in prompt
    assert "Equipment" in prompt

    # Without goals — prompt should be exactly SYSTEM_PROMPT
    assert build_system_prompt(goals=None) == SYSTEM_PROMPT
    assert build_system_prompt(goals=[]) == SYSTEM_PROMPT


# ---------------------------------------------------------------------------
# 4. Light theme CSS WCAG AA contrast
# ---------------------------------------------------------------------------


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Convert #RRGGBB to (R, G, B)."""
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


def _relative_luminance(r: int, g: int, b: int) -> float:
    """WCAG 2.1 relative luminance."""
    srgb = []
    for c in (r, g, b):
        s = c / 255.0
        srgb.append(s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * srgb[0] + 0.7152 * srgb[1] + 0.0722 * srgb[2]


def _contrast_ratio(l1: float, l2: float) -> float:
    """WCAG contrast ratio between two luminance values."""
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def test_light_theme_css_wcag_aa_contrast():
    """Light theme CSS design tokens meet WCAG AA contrast requirements."""
    css_path = (
        Path(__file__).resolve().parent.parent
        / "src"
        / "scorm_agents"
        / "scorm"
        / "static"
        / "style.css"
    )
    assert css_path.exists(), f"style.css not found at {css_path}"
    css = css_path.read_text()

    # Extract CSS custom properties from :root
    token_pattern = re.compile(r"--([a-zA-Z0-9_-]+)\s*:\s*([^;]+);")
    tokens: dict[str, str] = {}
    for match in token_pattern.finditer(css):
        name, value = match.group(1), match.group(2).strip()
        tokens[name] = value

    # Verify light theme: background should be warm off-white (light)
    bg_color = tokens.get("color-bg", "")
    assert bg_color.startswith("#"), f"Expected hex color for --color-bg, got '{bg_color}'"
    bg_rgb = _hex_to_rgb(bg_color)
    bg_lum = _relative_luminance(*bg_rgb)
    assert bg_lum > 0.8, (
        f"Background {bg_color} luminance {bg_lum:.3f} is too dark for a light theme"
    )

    # Verify text/background contrast pairs meet WCAG AA (4.5:1)
    text_bg_pairs = [
        ("color-text", "color-bg", 4.5),           # primary text on background
        ("color-heading", "color-bg", 4.5),         # headings on background
        ("color-text-secondary", "color-bg", 4.5),  # secondary text on background
        ("color-accent", "color-bg", 4.5),          # accent (links) on background
    ]

    for text_token, bg_token, min_ratio in text_bg_pairs:
        text_val = tokens.get(text_token, "")
        bg_val = tokens.get(bg_token, "")
        if not text_val.startswith("#") or not bg_val.startswith("#"):
            continue  # skip non-hex values (rgba, etc)

        text_rgb = _hex_to_rgb(text_val)
        bg_rgb_pair = _hex_to_rgb(bg_val)
        text_lum = _relative_luminance(*text_rgb)
        bg_lum_pair = _relative_luminance(*bg_rgb_pair)
        ratio = _contrast_ratio(text_lum, bg_lum_pair)

        assert ratio >= min_ratio, (
            f"WCAG AA fail: --{text_token} ({text_val}) on --{bg_token} ({bg_val}) "
            f"contrast ratio {ratio:.2f} < {min_ratio}"
        )


# ---------------------------------------------------------------------------
# 5. CLI create --help shows all v1.1 flags
# ---------------------------------------------------------------------------


def test_cli_create_help_shows_all_v11_flags():
    """scorm-agents create --help contains --goal, --langfuse/--no-langfuse, --verbose."""
    result = subprocess.run(
        ["uv", "run", "scorm-agents", "create", "--help"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, f"CLI help failed: {result.stderr}"

    help_text = result.stdout
    assert "--goal" in help_text, "--goal flag missing from create --help"
    assert "--langfuse" in help_text, "--langfuse flag missing from create --help"
    assert "--no-langfuse" in help_text, "--no-langfuse flag missing from create --help"
    assert "--verbose" in help_text, "--verbose flag missing from create --help"


# ---------------------------------------------------------------------------
# 6. Health command exists
# ---------------------------------------------------------------------------


def test_health_command_exists():
    """scorm-agents --help lists the 'health' command."""
    result = subprocess.run(
        ["uv", "run", "scorm-agents", "--help"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, f"CLI help failed: {result.stderr}"
    assert "health" in result.stdout, "'health' command missing from scorm-agents --help"
