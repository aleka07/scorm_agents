---
phase: 5
plan: 2
wave: 1
---

# Plan 5.2: Premium HTML/CSS Jinja2 Templates

## Objective
Create the Jinja2 lesson template and CSS that produce premium, visually polished SCORM lesson pages with embedded interactive assessments. Each lesson is a standalone SCO that renders content, displays assessment questions with client-side scoring, and reports results via scorm_api.js.

## Context
- .gsd/SPEC.md — SCO structure, assessment types, visual requirements
- src/scorm_agents/writer/schema.py — `LessonContent` (title, objectives, content markdown, source_chunks)
- src/scorm_agents/assessment/schema.py — `MCQQuestion`, `TrueFalseQuestion`, `MatchingQuestion`, `LessonAssessment`
- src/scorm_agents/scorm/static/scorm_api.js — SCORM API wrapper (from Plan 5.1)

## Tasks

<task type="auto">
  <name>Create premium CSS stylesheet</name>
  <files>src/scorm_agents/scorm/static/style.css</files>
  <action>
    Create a corporate-grade CSS file with:
    - Modern design system: CSS custom properties for colors, spacing, typography
    - Dark/professional color palette (navy/charcoal base, accent colors for interactive elements)
    - Typography: system font stack with fallbacks, clear hierarchy (h1-h4)
    - Lesson layout: max-width container, proper prose spacing, responsive
    - Assessment section: distinct visual cards for each question type
    - MCQ: radio buttons styled as selectable cards with hover states
    - True/False: toggle-style buttons
    - Matching: drag-or-click pairing interface with visual feedback
    - Score/feedback section with success/failure states
    - Navigation bar (prev/next) with progress indicator
    - Learning objectives display (collapsible or highlighted box)
    - Smooth transitions and hover effects throughout
    - Print-friendly media queries
    - NO external dependencies (no CDN links, no Google Fonts — offline SCORM)
    - All fonts must be system fonts (the package must work offline in Chamilo)
  </action>
  <verify>cat src/scorm_agents/scorm/static/style.css | wc -l — confirm substantial CSS (should be 200+ lines)</verify>
  <done>style.css contains a complete design system with responsive layout, assessment UI styles, navigation, and micro-animations</done>
</task>

<task type="auto">
  <name>Create Jinja2 lesson template + renderer</name>
  <files>
    src/scorm_agents/scorm/templates/lesson.html.j2
    src/scorm_agents/scorm/renderer.py
  </files>
  <action>
    **lesson.html.j2**:
    - Full HTML5 document embedding `style.css` and `scorm_api.js` via relative links
    - Lesson header: title, module name, lesson number
    - Learning objectives section
    - Main content area (lesson content is already HTML-ready markdown → rendered as HTML)
    - Assessment section with 3 question types:
      - MCQ: radio-button groups with labeled options (A/B/C/D)
      - True/False: two-button groups
      - Matching: columns with interactive pairing
    - Client-side JavaScript for:
      - Grading all questions on "Check Answers" click
      - Showing correct/incorrect feedback per question
      - Computing score as percentage
      - Reporting to LMS: `cmi.core.score.raw`, `cmi.core.lesson_status`, `cmi.interactions.n.*`
      - Calling `LMSFinish()` on window unload
    - Navigation bar (prev/next lesson links)
    - Use `{{ variable }}` Jinja2 syntax throughout
    - All assessment data passed as JSON in a `<script>` block for the JS to process
    - Use `markdown` Python library in renderer to convert markdown to HTML (or handle in template with |safe)

    **renderer.py**:
    - Function `create_renderer() -> Callable` that returns a rendering function
    - The rendering function takes (lesson_content, lesson_assessment, lesson_index, module_index, course_title, mastery_score, total_lessons, prev_file, next_file) and returns HTML string
    - Loads the Jinja2 template from the templates directory
    - Converts `LessonContent.content` from markdown to HTML using `markdown` library
    - Serializes assessment questions to JSON for template embedding
    - Uses `jinja2.PackageLoader` or `jinja2.FileSystemLoader` to load templates

    - Add `jinja2` and `markdown` to pyproject.toml dependencies
  </action>
  <verify>uv run python -c "from scorm_agents.scorm.renderer import create_renderer; print('OK')"</verify>
  <done>Jinja2 template renders complete lesson pages with assessment UI; renderer callable works with the packager API from Plan 5.1</done>
</task>

## Success Criteria
- [ ] `style.css` implements full design system (200+ lines, responsive, assessment styles)
- [ ] `lesson.html.j2` renders complete SCO pages with content + assessment + SCORM API integration
- [ ] `renderer.py` converts markdown content and renders templates
- [ ] Client-side JS handles grading, feedback, and SCORM score reporting
- [ ] `jinja2` and `markdown` added to `pyproject.toml`
