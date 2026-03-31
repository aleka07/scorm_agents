# Phase 2: Terminology & Anglicism Removal - Context

**Gathered:** 2026-03-31
**Status:** Ready for planning

<domain>
## Phase Boundary

Replace all English educational terms with proper Russian/Kazakh equivalents in generated content, UI templates, and assessment prompts. This includes:
- Assessment types: "True/False" → "Верно/Неверно" (ru) / "Дұрыс/Қате" (kk)
- Navigation: "Next/Previous Lesson" → native equivalents
- Educational terms: "Knowledge check", "Learning objectives", "Learner"
- Architect prompts: "Learning objectives", "Learner will be able to"
- Assessment prompts: "True/False statements", "Matching question"

Scope is content generation and UI display — not internal code naming.

</domain>

<decisions>
## Implementation Decisions

### Glossary Format & Location
- **D-01:** Extend existing `ru.yaml` and `kk.yaml` files with new `terminology:` section
- **D-02:** Do NOT create separate terminology files — keep all translations in unified YAML structure
- **D-03:** Structure: `terminology.english_term` = "native_translation"

### Template Internationalization
- **D-04:** Renderer translates strings BEFORE passing to Jinja2 templates
- **D-05:** Pass translated values as parameters (e.g., `learning_objectives_heading="Цели обучения"`)
- **D-06:** Do NOT pass translation function into templates — pre-translate all UI strings
- **D-07:** Modify `renderer.py` `_prepare_assessment_data()` pattern to include UI string preparation

### Prompt Engineering Strategy
- **D-08:** Dynamically construct prompts with terminology substitution from glossary
- **D-09:** Pass language code to assessment agent and architect agent
- **D-10:** Use f-string substitution: `f"Generate 2-3 {t(lang, 'assessment.true_false')} statements"`
- **D-11:** Do NOT use separate prompt files per language — single codebase with dynamic substitution

### Schema & Class Naming
- **D-12:** Keep English class names (`TrueFalseQuestion`, `MatchingQuestion`) — internal code only
- **D-13:** JSON field names (`true_false`, `matching`) can stay English — not user-facing
- **D-14:** No localization of code identifiers — only user-visible content

### Backward Compatibility
- **D-15:** New courses use new terminology, existing SCORM packages remain unchanged
- **D-16:** No migration of existing courses — they work as-is with English terms
- **D-17:** Regeneration creates fresh packages with new terminology automatically

### Text Alignment (Enlik Feedback)
- **D-18:** Implement "smart justification" — long paragraphs (>100 chars) justify, short stay left-aligned
- **D-19:** Add CSS class `.long-paragraph` for justify, default `.lesson-content p` stays left
- **D-20:** Threshold: paragraphs with 100+ characters get `text-align: justify`

### Language Detection & Passing
- **D-21:** Language selection flows from bot → pipeline → agents
- **D-22:** Store selected language in syllabus_config table (already done in Phase 1)
- **D-23:** Pass language as parameter through: bot handler → pipeline → renderer/agents

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Translation Infrastructure (Phase 1)
- `src/scorm_agents/translations/ru.yaml` — Russian UI strings (to extend with terminology)
- `src/scorm_agents/translations/kk.yaml` — Kazakh UI strings (to extend with terminology)
- `src/scorm_agents/translations/__init__.py` — Translation loader with dot-notation access

### Assessment System
- `src/scorm_agents/assessment/schema.py` — Data models (TrueFalseQuestion, MatchingQuestion, etc.)
- `src/scorm_agents/assessment/agent.py` — Prompt generation with hardcoded English terms

### Architect System
- `src/scorm_agents/architect/agent.py` — SYSTEM_PROMPT with hardcoded "Learning objectives", "Learner"

### Rendering System
- `src/scorm_agents/scorm/renderer.py` — Lesson HTML renderer, prepares data for templates
- `src/scorm_agents/scorm/templates/lesson.html.j2` — Jinja2 template with hardcoded English UI

### Styling
- `src/scorm_agents/scorm/static/style.css` — CSS for SCORM packages (add justification rules here)

### Requirements
- `.planning/REQUIREMENTS.md` — TERM-01 through TERM-11 requirements mapping

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **Translation loader** (`translations/__init__.py`): Already has `t()` function with dot-notation, caching, fallback
- **Renderer pattern**: `_prepare_assessment_data()` shows how to pre-process data before template
- **Language storage**: `syllabus_config` table has `language` column from Phase 1

### Established Patterns
- **YAML translation files**: Domain-based structure (`bot.*`, `ui.*`, `assessment.*`, `errors.*`)
- **Agent prompts**: System prompts defined as module-level constants
- **Template rendering**: Data flows through `renderer.py` before reaching Jinja2

### Integration Points
- **Bot layer**: Language selection happens in handlers, stored in DB
- **Pipeline**: `pipeline.py` orchestrates flow — language must be threaded through here
- **Renderer**: Entry point for template i18n — receives language, passes translated strings
- **Agents**: `assessment/agent.py` and `architect/agent.py` need language parameter

### Files to Modify
1. `src/scorm_agents/translations/ru.yaml` — add `terminology:` section
2. `src/scorm_agents/translations/kk.yaml` — add `terminology:` section
3. `src/scorm_agents/scorm/renderer.py` — prepare translated UI strings
4. `src/scorm_agents/scorm/templates/lesson.html.j2` — use parameterized strings
5. `src/scorm_agents/scorm/static/style.css` — add smart justification CSS
6. `src/scorm_agents/assessment/agent.py` — dynamic prompt construction
7. `src/scorm_agents/architect/agent.py` — dynamic prompt construction
8. `src/scorm_agents/pipeline.py` — thread language through to agents/renderer

</code_context>

<specifics>
## Specific Ideas

### Terminology Mappings (from REQUIREMENTS.md)
**Russian (ru):**
- "True/False" → "Верно/Неверно"
- "Knowledge check" → "Проверка знаний"
- "Matching" → "Сопоставление"
- "Next/Previous lesson" → "Следующий урок / Предыдущий урок"
- "Learner" → "Обучающийся"
- "Learning objectives" → "Цели обучения"

**Kazakh (kk):**
- "True/False" → "Дұрыс/Қате"
- "Knowledge check" → "Білімді тексеру"
- "Matching" → "Сәйкестендіру"
- "Next/Previous lesson" → "Келесі сабақ / Алдыңғы сабақ"
- "Learner" → "Оқушы"
- "Learning objectives" → "Оқу мақсаттары"

### Smart Justification CSS
```css
.lesson-content p {
  text-align: left;
}

.lesson-content p.long-paragraph {
  text-align: justify;
  text-justify: inter-word;
}
```

### Template String Parameters
Renderer should prepare and pass:
- `learning_objectives_heading`
- `knowledge_check_heading`
- `true_false_label`
- `matching_label`
- `navigation_previous`
- `navigation_next`

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within Phase 2 scope.

### Reviewed Todos (not folded)
No todos were cross-referenced for Phase 2.

</deferred>

---

*Phase: 02-terminology-anglicism-removal*
*Context gathered: 2026-03-31*
