---
phase: 5
plan: 3
wave: 2
---

# Plan 5.3: CLI Stage 4 Integration — Wire SCORM Packager into Pipeline

## Objective
Replace the "Stage 4 not yet implemented" placeholder in `cli.py` with actual SCORM packaging, completing the end-to-end pipeline from documents to SCORM ZIP. Add a standalone `package` command for re-packaging from saved JSON outputs.

## Context
- src/scorm_agents/cli.py — Current CLI with Stage 4 placeholder (line ~105)
- src/scorm_agents/scorm/packager.py — `package_course()` from Plan 5.1
- src/scorm_agents/scorm/renderer.py — `create_renderer()` from Plan 5.2
- src/scorm_agents/config.py — `Settings`

## Tasks

<task type="auto">
  <name>Wire Stage 4 into the create command</name>
  <files>src/scorm_agents/cli.py</files>
  <action>
    Replace the `"🚧 Stage 4 (SCORM Packaging) not yet implemented (Phase 5)"` line with:
    - Stage 4 header: `═══ Stage 4: SCORM Packaging ═══`
    - Import and call `package_course()` with `create_renderer()` as the html_renderer
    - Pass mastery_score from CLI option
    - Report: number of SCOs generated, ZIP file path, ZIP file size
    - Final summary banner with total time or key stats

    Also add a standalone `package` command:
    - `scorm-agents package --content course_content.json --assessment course_assessment.json --structure course_structure.json --output ./output/ --mastery-score 70`
    - Loads saved JSON files, calls `package_course()` directly
    - Useful for re-packaging without re-running the full pipeline
  </action>
  <verify>uv run scorm-agents --help — verify both `create` and `package` commands appear</verify>
  <done>CLI create command produces SCORM ZIP; package command works standalone; no placeholder text remains</done>
</task>

<task type="auto">
  <name>Smoke test with synthetic data</name>
  <files>tests/test_scorm_packaging.py</files>
  <action>
    Create a pytest test that:
    1. Builds a minimal `CourseStructure` (1 module, 2 lessons)
    2. Builds matching `CourseContent` with markdown body text
    3. Builds matching `CourseAssessment` with 1 MCQ + 1 T/F per lesson
    4. Calls `package_course()` with `create_renderer()` as renderer
    5. Asserts:
      - ZIP file exists and is valid
      - ZIP contains: `imsmanifest.xml`, `scorm_api.js`, `style.css`, `m0_l0.html`, `m0_l1.html`
      - `imsmanifest.xml` has correct number of `<item>` / `<resource>` elements
      - HTML files contain assessment question text
      - HTML files reference `scorm_api.js` and `style.css`

    Use `tmp_path` pytest fixture for output directory.
  </action>
  <verify>uv run pytest tests/test_scorm_packaging.py -v</verify>
  <done>All pytest assertions pass; ZIP structure is correct; HTML contains expected content</done>
</task>

## Success Criteria
- [ ] `create` command produces SCORM ZIP from full pipeline (no placeholder)
- [ ] `package` command works standalone from saved JSON
- [ ] Smoke test passes with synthetic data
- [ ] ZIP structure matches SPEC (imsmanifest.xml, scorm_api.js, style.css, lesson HTMLs)
