---
phase: 5
plan: 1
wave: 1
---

# Plan 5.1: SCORM Plumbing — API Wrapper, Manifest, ZIP Packager

## Objective
Create the core SCORM 1.2 infrastructure: the JavaScript API wrapper (`scorm_api.js`), the `imsmanifest.xml` generator, and the ZIP packager that assembles the final deliverable. This is the "plumbing" that the HTML templates (Plan 5.2) will plug into.

## Context
- .gsd/SPEC.md — SCORM 1.2 output format, manifest structure, ZIP layout
- src/scorm_agents/architect/schema.py — `CourseStructure` (modules → lessons)
- src/scorm_agents/writer/schema.py — `CourseContent`, `LessonContent`
- src/scorm_agents/assessment/schema.py — `CourseAssessment`, `LessonAssessment`
- src/scorm_agents/config.py — `Settings` (mastery_score)

## Tasks

<task type="auto">
  <name>Create scorm_api.js — SCORM 1.2 JavaScript wrapper</name>
  <files>src/scorm_agents/scorm/static/scorm_api.js</files>
  <action>
    Create a self-contained SCORM 1.2 JavaScript API wrapper that SCO pages include:
    - `LMSInitialize()`, `LMSFinish()`, `LMSGetValue()`, `LMSSetValue()`, `LMSCommit()`
    - `LMSGetLastError()`, `LMSGetDiagnostic()`, `LMSGetErrorString()`
    - Finds the LMS API object by walking up `window.opener` / `window.parent` frames
    - Convenience helpers: `setScore(raw, max)`, `setStatus(status)`, `setInteraction(n, id, type, response, result)`
    - Graceful fallback when no LMS is present (standalone preview mode — log to console)
    - Well-commented for maintainability
    - DO NOT use any external dependencies
  </action>
  <verify>cat src/scorm_agents/scorm/static/scorm_api.js | head -50 — confirm file exists and has API functions</verify>
  <done>scorm_api.js contains all 8 SCORM API functions + findAPI + convenience helpers</done>
</task>

<task type="auto">
  <name>Create manifest generator + ZIP packager</name>
  <files>
    src/scorm_agents/scorm/__init__.py
    src/scorm_agents/scorm/manifest.py
    src/scorm_agents/scorm/packager.py
  </files>
  <action>
    **manifest.py**:
    - Function `generate_manifest(course_structure, mastery_score) -> str`
    - Generates valid SCORM 1.2 `imsmanifest.xml` via `xml.etree.ElementTree`
    - Correct namespaces: `http://www.imsproject.org/xsd/imscp_rootv1p1p2`, `http://www.adlnet.org/xsd/adlcp_rootv1p2`
    - One `<item>` + `<resource>` per lesson SCO (file naming: `m{mi}_l{li}.html`)
    - Sets `adlcp:masteryscore` on each organization item
    - `<metadata>` with `<schema>ADL SCORM</schema><schemaversion>1.2</schemaversion>`

    **packager.py**:
    - Function `package_course(output_dir, course_structure, course_content, course_assessment, mastery_score, html_renderer) -> Path`
    - `html_renderer` is a callable that takes (lesson_content, lesson_assessment, lesson_index, module_index, course_title, mastery_score, total_lessons, prev_lesson, next_lesson) and returns HTML string
    - Writes all files to a temp directory, then zips:
      - `imsmanifest.xml` (from manifest.py)
      - `scorm_api.js` (copied from static/)
      - `style.css` (copied from static/)
      - `m{mi}_l{li}.html` for each lesson SCO
    - Returns path to the ZIP file
    - Use `zipfile.ZipFile` with `ZIP_DEFLATED` compression
    - Handle lesson navigation (prev/next lesson filenames passed to renderer)

    **__init__.py**: Export `package_course`

    - DO NOT import Jinja2 in this module — the renderer is injected as a callable
    - Use 0-indexed module/lesson indices for file naming, matching pipeline convention
  </action>
  <verify>uv run python -c "from scorm_agents.scorm import package_course; print('OK')"</verify>
  <done>manifest.py generates valid imsmanifest.xml; packager.py assembles ZIP with correct structure; imports work cleanly</done>
</task>

## Success Criteria
- [ ] `scorm_api.js` contains all 8 SCORM 1.2 API functions + API finder + convenience helpers
- [ ] `generate_manifest()` produces valid XML with correct namespaces and SCO references
- [ ] `package_course()` creates a ZIP with the documented structure
- [ ] All imports resolve without errors
