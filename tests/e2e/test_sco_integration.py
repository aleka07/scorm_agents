"""SCO Integration E2E Tests — validates separate SCO structure and manifest hierarchy.

Run with: uv run pytest tests/e2e/test_sco_integration.py -v -m e2e

Requirements: TEST-10, SCO-01, SCO-02, SCO-03, SCO-04, SCO-05, SCO-06
"""

from __future__ import annotations

import os
import re
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

# Constants per requirements
MASTERY_SCORE = "80"
EXPECTED_MODULE_TEST_COUNT = 10  # 5 MCQ + 3 TF + 2 Matching
EXPECTED_FINAL_TEST_COUNT = 20  # 10 MCQ + 6 TF + 4 Matching


@pytest.mark.e2e
@pytest.mark.skipif(not os.getenv("SCORM_LLM_BASE_URL"), reason="vLLM not available")
def test_separate_scos_in_package() -> None:
    """Verify ZIP contains separate SCO HTML files for lessons and assessments."""
    docs_dir = Path("docs")
    output_dir = Path("/tmp/scorm_sco_test")

    # Clean previous run
    if output_dir.exists():
        import shutil

        shutil.rmtree(output_dir)

    # Pre-check: verify services are up
    result = subprocess.run(
        ["uv", "run", "scorm-agents", "health"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, (
        f"Health check failed:\n{result.stdout}\n{result.stderr}"
    )
    assert "❌" not in result.stdout, f"Service(s) down:\n{result.stdout}"

    # Create a minimal config for non-interactive execution
    config_path = output_dir / "sco_test_config.yaml"
    output_dir.mkdir(parents=True, exist_ok=True)

    config_path.write_text(
        """title: SCO Integration Test Course
description: Test course for separate SCO validation
modules:
  - title: Test Module 1
    lessons:
      - title: Lesson 1.1
        objectives:
          - Understand SCO structure
          - Validate separate assessment files
      - title: Lesson 1.2
        objectives:
          - Test module-level assessments
          - Verify mastery scoring
""",
        encoding="utf-8",
    )

    # Run pipeline
    result = subprocess.run(
        [
            "uv",
            "run",
            "scorm-agents",
            "create",
            "--docs",
            str(docs_dir),
            "--output",
            str(output_dir),
            "--config",
            str(config_path),
            "--mastery-score",
            MASTERY_SCORE,
        ],
        capture_output=True,
        text=True,
        timeout=600,  # 10 min for E2E
    )

    assert result.returncode == 0, f"Pipeline failed:\n{result.stdout}\n{result.stderr}"

    # Validate output ZIP
    zip_files = list(output_dir.glob("*.zip"))
    assert len(zip_files) >= 1, f"No ZIP file found in {output_dir}"

    zip_path = zip_files[0]
    assert zipfile.is_zipfile(zip_path), f"{zip_path} is not a valid ZIP"

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()

        # Check for separate SCO files
        lesson_files = [
            n for n in names if n.startswith("m") and "_l" in n and n.endswith(".html")
        ]
        test_files = [n for n in names if "_test" in n and n.endswith(".html")]

        assert len(lesson_files) >= 2, (
            f"Expected at least 2 lesson SCOs, got {len(lesson_files)}: {lesson_files}"
        )
        assert len(test_files) >= 1, (
            f"Expected at least 1 test SCO, got {len(test_files)}: {test_files}"
        )

        # Check for module test and final test
        module_test_exists = any("m0_test" in n or "m1_test" in n for n in names)
        final_test_exists = "final_test.html" in names

        assert module_test_exists, f"Module test SCO not found in ZIP: {names}"
        assert final_test_exists, f"Final test SCO not found in ZIP: {names}"

    print(
        f"✅ Separate SCOs validated: {len(lesson_files)} lessons, {len(test_files)} tests"
    )


@pytest.mark.e2e
@pytest.mark.skipif(not os.getenv("SCORM_LLM_BASE_URL"), reason="vLLM not available")
def test_manifest_organization_structure() -> None:
    """Verify manifest XML has proper organization hierarchy (modules → lessons → tests)."""
    docs_dir = Path("docs")
    output_dir = Path("/tmp/scorm_sco_test_manifest")

    # Clean previous run
    if output_dir.exists():
        import shutil

        shutil.rmtree(output_dir)

    # Create config
    config_path = output_dir / "manifest_test_config.yaml"
    output_dir.mkdir(parents=True, exist_ok=True)

    config_path.write_text(
        """title: Manifest Structure Test
description: Test manifest organization hierarchy
modules:
  - title: Module One
    lessons:
      - title: First Lesson
        objectives:
          - Test module structure
      - title: Second Lesson
        objectives:
          - Test lesson ordering
""",
        encoding="utf-8",
    )

    # Run pipeline
    result = subprocess.run(
        [
            "uv",
            "run",
            "scorm-agents",
            "create",
            "--docs",
            str(docs_dir),
            "--output",
            str(output_dir),
            "--config",
            str(config_path),
            "--mastery-score",
            MASTERY_SCORE,
        ],
        capture_output=True,
        text=True,
        timeout=600,
    )

    assert result.returncode == 0, f"Pipeline failed:\n{result.stdout}\n{result.stderr}"

    # Validate manifest
    zip_files = list(output_dir.glob("*.zip"))
    assert len(zip_files) >= 1

    zip_path = zip_files[0]
    with zipfile.ZipFile(zip_path, "r") as zf:
        assert "imsmanifest.xml" in zf.namelist()
        manifest_bytes = zf.read("imsmanifest.xml")
        manifest_xml = ET.fromstring(manifest_bytes)

    # Define namespaces
    ns = {
        "imscp": "http://www.imsproject.org/xsd/imscp_rootv1p1p2",
        "adlcp": "http://www.adlnet.org/xsd/adlcp_rootv1p2",
    }

    # Find organization structure
    organization = manifest_xml.find(".//imscp:organization", ns)
    assert organization is not None, "No organization element found in manifest"

    # Find module items (should be grouping containers)
    module_items = organization.findall("imscp:item", ns)
    assert len(module_items) >= 1, "No module items found in organization"

    for module_item in module_items:
        module_id = module_item.get("identifier", "")

        # Module should NOT have identifierref (it's a grouping container, not a SCO)
        assert module_item.get("identifierref") is None, (
            f"Module {module_id} has identifierref but should be a grouping container only"
        )

        # Find child items under this module
        child_items = module_item.findall("imscp:item", ns)
        assert len(child_items) >= 2, (
            f"Module {module_id} should have at least 2 child items (lessons + test)"
        )

        # Check for lesson items (should have identifierref)
        lesson_items = [item for item in child_items if item.get("identifierref")]
        assert len(lesson_items) >= 1, (
            f"Module {module_id} should have lesson SCOs with identifierref"
        )

        # Check lesson items come before test item in document order
        lesson_identifiers = [item.get("identifier", "") for item in lesson_items]
        test_items = [
            item
            for item in child_items
            if item.get("identifier", "").endswith("_test")
            or "test" in item.get("identifier", "")
        ]

        if test_items:
            # Verify lessons come before test in the XML document order
            all_item_identifiers = [item.get("identifier", "") for item in child_items]
            lesson_positions = [
                all_item_identifiers.index(lid)
                for lid in lesson_identifiers
                if lid in all_item_identifiers
            ]
            test_positions = [
                all_item_identifiers.index(tid)
                for tid in [t.get("identifier", "") for t in test_items]
                if tid in all_item_identifiers
            ]

            if lesson_positions and test_positions:
                max_lesson_pos = max(lesson_positions)
                min_test_pos = min(test_positions)
                assert max_lesson_pos < min_test_pos, (
                    f"Lessons should come before test in module {module_id}, "
                    f"but lesson at position {max_lesson_pos}, test at {min_test_pos}"
                )

    print("✅ Manifest organization structure validated")


@pytest.mark.e2e
@pytest.mark.skipif(not os.getenv("SCORM_LLM_BASE_URL"), reason="vLLM not available")
def test_mastery_score_in_manifest() -> None:
    """Verify all assessment SCOs have mastery_score="80" in manifest per SCO-06."""
    docs_dir = Path("docs")
    output_dir = Path("/tmp/scorm_sco_test_mastery")

    # Clean previous run
    if output_dir.exists():
        import shutil

        shutil.rmtree(output_dir)

    # Create config
    config_path = output_dir / "mastery_test_config.yaml"
    output_dir.mkdir(parents=True, exist_ok=True)

    config_path.write_text(
        """title: Mastery Score Test
description: Verify mastery_score=80 for all assessments
modules:
  - title: Test Module
    lessons:
      - title: Single Lesson
        objectives:
          - Test mastery score
""",
        encoding="utf-8",
    )

    # Run pipeline
    result = subprocess.run(
        [
            "uv",
            "run",
            "scorm-agents",
            "create",
            "--docs",
            str(docs_dir),
            "--output",
            str(output_dir),
            "--config",
            str(config_path),
            "--mastery-score",
            MASTERY_SCORE,
        ],
        capture_output=True,
        text=True,
        timeout=600,
    )

    assert result.returncode == 0, f"Pipeline failed:\n{result.stdout}\n{result.stderr}"

    # Validate manifest
    zip_files = list(output_dir.glob("*.zip"))
    assert len(zip_files) >= 1

    zip_path = zip_files[0]
    with zipfile.ZipFile(zip_path, "r") as zf:
        manifest_bytes = zf.read("imsmanifest.xml")
        manifest_xml = ET.fromstring(manifest_bytes)

    # Define namespaces
    ns = {
        "imscp": "http://www.imsproject.org/xsd/imscp_rootv1p1p2",
        "adlcp": "http://www.adlnet.org/xsd/adlcp_rootv1p2",
    }

    # Find all masteryscore elements
    mastery_scores = manifest_xml.findall(".//adlcp:masteryscore", ns)

    # Should have at least 2 mastery scores (1 module test + 1 final test)
    assert len(mastery_scores) >= 2, (
        f"Expected at least 2 mastery scores, got {len(mastery_scores)}"
    )

    for ms in mastery_scores:
        score_text = ms.text
        assert score_text == MASTERY_SCORE, (
            f"Expected mastery_score={MASTERY_SCORE}, got {score_text}"
        )

    # Verify assessment items have masteryscore element as child
    assessment_items = manifest_xml.findall(".//imscp:item[adlcp:masteryscore]", ns)
    assert len(assessment_items) >= 2, (
        f"Expected at least 2 assessment items with masteryscore, got {len(assessment_items)}"
    )

    print(
        f"✅ Mastery score validated: {len(mastery_scores)} assessment SCOs with score={MASTERY_SCORE}"
    )


@pytest.mark.e2e
@pytest.mark.skipif(not os.getenv("SCORM_LLM_BASE_URL"), reason="vLLM not available")
def test_lesson_sco_no_navigation() -> None:
    """Verify Lesson SCOs have no internal navigation (no prev/next buttons)."""
    docs_dir = Path("docs")
    output_dir = Path("/tmp/scorm_sco_test_nav")

    # Clean previous run
    if output_dir.exists():
        import shutil

        shutil.rmtree(output_dir)

    # Create config
    config_path = output_dir / "nav_test_config.yaml"
    output_dir.mkdir(parents=True, exist_ok=True)

    config_path.write_text(
        """title: Navigation Removal Test
description: Verify lessons have no internal navigation
modules:
  - title: Nav Test Module
    lessons:
      - title: Nav Test Lesson
        objectives:
          - Verify no navigation buttons
""",
        encoding="utf-8",
    )

    # Run pipeline
    result = subprocess.run(
        [
            "uv",
            "run",
            "scorm-agents",
            "create",
            "--docs",
            str(docs_dir),
            "--output",
            str(output_dir),
            "--config",
            str(config_path),
            "--mastery-score",
            MASTERY_SCORE,
        ],
        capture_output=True,
        text=True,
        timeout=600,
    )

    assert result.returncode == 0, f"Pipeline failed:\n{result.stdout}\n{result.stderr}"

    # Get lesson HTML from ZIP
    zip_files = list(output_dir.glob("*.zip"))
    assert len(zip_files) >= 1

    zip_path = zip_files[0]
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()

        # Find lesson files (m*_l*.html pattern)
        lesson_files = [n for n in names if re.match(r"m\d+_l\d+\.html$", n)]
        assert len(lesson_files) >= 1, f"No lesson files found in ZIP: {names}"

        for lesson_file in lesson_files:
            html_content = zf.read(lesson_file).decode("utf-8").lower()

            # Verify NO navigation patterns (TMPL-01, TMPL-03)
            assert "prev" not in html_content, (
                f"Lesson {lesson_file} contains 'prev' navigation (should be removed per TMPL-01)"
            )
            assert "next" not in html_content, (
                f"Lesson {lesson_file} contains 'next' navigation (should be removed per TMPL-01)"
            )
            assert "navigation" not in html_content, (
                f"Lesson {lesson_file} contains 'navigation' reference (should be removed per TMPL-01)"
            )

            # Check no button elements with prev/next patterns
            assert not re.search(r"<button[^>]*previous", html_content), (
                f"Lesson {lesson_file} has previous button"
            )
            assert not re.search(r"<button[^>]*next", html_content), (
                f"Lesson {lesson_file} has next button"
            )

    print("✅ Lesson SCO navigation removal validated")


@pytest.mark.e2e
@pytest.mark.skipif(not os.getenv("SCORM_LLM_BASE_URL"), reason="vLLM not available")
def test_assessment_sco_scorm_tracking() -> None:
    """Verify Assessment SCOs have SCORM API references for score tracking."""
    docs_dir = Path("docs")
    output_dir = Path("/tmp/scorm_sco_test_tracking")

    # Clean previous run
    if output_dir.exists():
        import shutil

        shutil.rmtree(output_dir)

    # Create config
    config_path = output_dir / "tracking_test_config.yaml"
    output_dir.mkdir(parents=True, exist_ok=True)

    config_path.write_text(
        """title: SCORM Tracking Test
description: Verify assessment SCOs track scores via SCORM API
modules:
  - title: Tracking Test Module
    lessons:
      - title: Tracking Test Lesson
        objectives:
          - Verify SCORM API calls
""",
        encoding="utf-8",
    )

    # Run pipeline
    result = subprocess.run(
        [
            "uv",
            "run",
            "scorm-agents",
            "create",
            "--docs",
            str(docs_dir),
            "--output",
            str(output_dir),
            "--config",
            str(config_path),
            "--mastery-score",
            MASTERY_SCORE,
        ],
        capture_output=True,
        text=True,
        timeout=600,
    )

    assert result.returncode == 0, f"Pipeline failed:\n{result.stdout}\n{result.stderr}"

    # Get test HTML from ZIP
    zip_files = list(output_dir.glob("*.zip"))
    assert len(zip_files) >= 1

    zip_path = zip_files[0]
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()

        # Find test files (m*_test.html and final_test.html)
        test_files = [n for n in names if "_test.html" in n]
        assert len(test_files) >= 1, f"No test files found in ZIP: {names}"

        for test_file in test_files:
            html_content = zf.read(test_file).decode("utf-8")

            # Verify SCORM API references
            assert "scorm_api.js" in html_content, (
                f"Test {test_file} doesn't reference scorm_api.js"
            )
            assert "SCORM.init" in html_content or "SCORM" in html_content, (
                f"Test {test_file} doesn't use SCORM API"
            )

            # Verify score tracking calls
            assert "cmi.interactions" in html_content, (
                f"Test {test_file} doesn't reference cmi.interactions for question tracking"
            )
            assert "cmi.core.score" in html_content or "setScore" in html_content, (
                f"Test {test_file} doesn't reference cmi.core.score for score tracking"
            )

            # Verify mastery score threshold check in JavaScript
            assert "MASTERY" in html_content or "mastery" in html_content.lower(), (
                f"Test {test_file} doesn't reference mastery score in JavaScript"
            )

            # Verify score calculation logic
            assert "submitTest" in html_content or "checkAnswers" in html_content, (
                f"Test {test_file} missing submission handler function"
            )

    print("✅ Assessment SCO SCORM tracking validated")
