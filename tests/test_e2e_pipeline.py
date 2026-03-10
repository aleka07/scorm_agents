"""End-to-end pipeline test — requires live vLLM infrastructure.

Run with: uv run pytest tests/test_e2e_pipeline.py -v -m e2e
"""

import subprocess
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest


@pytest.mark.e2e
def test_full_pipeline_produces_valid_scorm_zip() -> None:
    """Run scorm-agents create with real docs and validate the output ZIP."""

    docs_dir = Path("docs")
    output_dir = Path("/tmp/scorm_e2e_test")

    # Clean previous run
    if output_dir.exists():
        import shutil
        shutil.rmtree(output_dir)

    # -----------------------------------------------------------------
    # Pre-check: verify services are up
    # -----------------------------------------------------------------
    result = subprocess.run(
        ["uv", "run", "scorm-agents", "health"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, f"Health check failed:\n{result.stdout}\n{result.stderr}"
    assert "❌" not in result.stdout, f"Service(s) down:\n{result.stdout}"

    # -----------------------------------------------------------------
    # Run full pipeline (non-interactive: use --config if available,
    # otherwise this requires manual interaction which is not ideal for CI)
    # For E2E we need a config YAML to skip the interactive architect step.
    # We generate a minimal one.
    # -----------------------------------------------------------------
    assert docs_dir.exists(), f"docs/ directory not found at {docs_dir.resolve()}"

    # Create a minimal config for non-interactive execution
    config_path = output_dir / "e2e_config.yaml"
    output_dir.mkdir(parents=True, exist_ok=True)

    config_path.write_text(
        """title: E2E Test Course
description: Automated end-to-end test course
modules:
  - title: Test Module
    lessons:
      - title: Overview
        objectives:
          - Understand the document content
          - Summarize key concepts
""",
        encoding="utf-8",
    )

    start_time = time.time()
    result = subprocess.run(
        [
            "uv", "run", "scorm-agents", "create",
            "--docs", str(docs_dir),
            "--output", str(output_dir),
            "--config", str(config_path),
            "--mastery-score", "70",
        ],
        capture_output=True,
        text=True,
        timeout=600,  # 10 min max
    )
    elapsed = time.time() - start_time

    print(f"\n{'='*60}")
    print(f"Pipeline stdout:\n{result.stdout}")
    if result.stderr:
        print(f"Pipeline stderr:\n{result.stderr}")
    print(f"Pipeline elapsed: {elapsed:.1f}s")
    print(f"{'='*60}\n")

    assert result.returncode == 0, f"Pipeline failed (exit {result.returncode}):\n{result.stdout}\n{result.stderr}"

    # -----------------------------------------------------------------
    # Validate output ZIP
    # -----------------------------------------------------------------
    zip_files = list(output_dir.glob("*.zip"))
    assert len(zip_files) >= 1, f"No ZIP file found in {output_dir}"

    zip_path = zip_files[0]
    assert zipfile.is_zipfile(zip_path), f"{zip_path} is not a valid ZIP"

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()

        # Required files
        assert "imsmanifest.xml" in names, f"Missing imsmanifest.xml. Files: {names}"
        assert "scorm_api.js" in names, f"Missing scorm_api.js. Files: {names}"
        assert "style.css" in names, f"Missing style.css. Files: {names}"

        # At least one HTML lesson file
        html_files = [n for n in names if n.endswith(".html")]
        assert len(html_files) >= 1, f"No HTML lesson files found. Files: {names}"

        # imsmanifest.xml has valid XML structure
        manifest_bytes = zf.read("imsmanifest.xml")
        manifest_xml = ET.fromstring(manifest_bytes)
        assert manifest_xml is not None, "Failed to parse imsmanifest.xml"

        # HTML files reference scorm_api.js and style.css
        for html_file in html_files:
            html_content = zf.read(html_file).decode("utf-8")
            assert "scorm_api.js" in html_content, f"{html_file} doesn't reference scorm_api.js"
            assert "style.css" in html_content, f"{html_file} doesn't reference style.css"

    print(f"✅ SCORM ZIP validated: {zip_path.name}")
    print(f"   Files: {len(names)}")
    print(f"   HTML lessons: {len(html_files)}")
    print(f"   Total pipeline time: {elapsed:.1f}s")
