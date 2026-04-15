---
phase: 6
plan: 3
wave: 2
---

# Plan 6.3: End-to-End Pipeline Test & Chamilo Verification

## Objective
Run the full pipeline end-to-end with real documents, validate the generated SCORM ZIP structure, and verify that it uploads and functions correctly in Chamilo LMS.

## Context
- .gsd/SPEC.md
- src/scorm_agents/cli.py
- tests/test_scorm_packaging.py
- docs/ (real documents for testing)

## Tasks

<task type="auto">
  <name>Run full E2E pipeline with real documents</name>
  <files>tests/test_e2e_pipeline.py</files>
  <action>
    Create a lightweight E2E validation test `tests/test_e2e_pipeline.py` that:
    1. Runs `scorm-agents health` to verify all services are up
    2. Runs `scorm-agents create --docs ./docs/ --output /tmp/scorm_e2e_test/`
    3. Validates the output ZIP:
       - Is a valid zipfile
       - Contains imsmanifest.xml, scorm_api.js, style.css
       - Contains at least 1 HTML lesson file
       - imsmanifest.xml has valid XML structure
       - HTML files reference scorm_api.js and style.css
    4. Records timing for each stage
    
    This test requires live infrastructure (vLLM servers) and should be marked with `@pytest.mark.e2e`.
    
    Add a pytest marker in pyproject.toml: `[tool.pytest.ini_options] markers = ["e2e: end-to-end tests requiring live infrastructure"]`
    
    Also validate the existing packaging test still passes: `uv run pytest tests/test_scorm_packaging.py -v`
  </action>
  <verify>uv run pytest tests/test_scorm_packaging.py -v</verify>
  <done>E2E test script created with @pytest.mark.e2e marker, existing smoke test passes</done>
</task>

<task type="checkpoint:human-verify">
  <name>Chamilo LMS upload verification</name>
  <files>output/*.zip</files>
  <action>
    User performs manual Chamilo verification:
    1. Upload the SCORM ZIP to Chamilo LMS (Learning Paths → Import)
    2. Open the course in the LMS player
    3. Verify:
       - Lesson content displays correctly (HTML renders, CSS loads)
       - Navigation between lessons works (Prev/Next)
       - Assessment questions appear and are interactive
       - Score is reported to Chamilo after completing assessments
       - Mastery score tracking works (cmi.core.score.raw)
       - All lessons completable
    4. Report any issues found
  </action>
  <verify>User confirms: "Chamilo upload works" or reports issues</verify>
  <done>User has verified SCORM ZIP works in Chamilo LMS</done>
</task>

## Success Criteria
- [ ] `uv run pytest tests/test_scorm_packaging.py -v` passes
- [ ] E2E test script exists with proper markers
- [ ] Full pipeline produces a valid SCORM ZIP from real documents
- [ ] User verifies Chamilo upload and playback works
