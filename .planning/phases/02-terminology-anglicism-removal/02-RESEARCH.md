# Phase 2: Terminology & Anglicism Removal - Research

**Researched:** 2026-03-31
**Domain:** Educational Content Localization, i18n Infrastructure
**Confidence:** HIGH

## Summary

Phase 2 implements terminology localization for Russian and Kazakh educational content in the SCORM course generator. The scope includes replacing anglicisms like "True/False" and "Knowledge check" with culturally-appropriate native equivalents, localizing agent prompts, and adapting UI templates.

**Primary recommendation:** Extend existing YAML translation infrastructure with a new `terminology:` section, use pre-translation patterns in the renderer, and implement dynamic prompt construction with f-string substitution for agent prompts.

## User Constraints (from CONTEXT.md)

### Locked Decisions
| Decision | Description |
|----------|-------------|
| D-01 | Extend existing `ru.yaml` and `kk.yaml` files with new `terminology:` section |
| D-02 | Do NOT create separate terminology files — keep all translations in unified YAML structure |
| D-03 | Structure: `terminology.english_term` = "native_translation" |
| D-04 | Renderer translates strings BEFORE passing to Jinja2 templates |
| D-05 | Pass translated values as parameters (e.g., `learning_objectives_heading="Цели обучения"`) |
| D-06 | Do NOT pass translation function into templates — pre-translate all UI strings |
| D-07 | Modify `renderer.py` `_prepare_assessment_data()` pattern to include UI string preparation |
| D-08 | Dynamically construct prompts with terminology substitution from glossary |
| D-09 | Pass language code to assessment agent and architect agent |
| D-10 | Use f-string substitution: `f"Generate 2-3 {t(lang, 'assessment.true_false')}"` |
| D-11 | Do NOT use separate prompt files per language — single codebase with dynamic substitution |
| D-12 | Keep English class names (`TrueFalseQuestion`, `MatchingQuestion`) — internal code only |
| D-13 | JSON field names (`true_false`, `matching`) can stay English — not user-facing |
| D-14 | No localization of code identifiers — only user-visible content |
| D-15 | New courses use new terminology, existing SCORM packages remain unchanged |
| D-16 | No migration of existing courses — they work as-is with English terms |
| D-17 | Regeneration creates fresh packages with new terminology automatically |
| D-18 | Implement "smart justification" — long paragraphs (>100 chars) justify, short stay left-aligned |
| D-19 | Add CSS class `.long-paragraph` for justify, default `.lesson-content p` stays left |
| D-20 | Threshold: paragraphs with 100+ characters get `text-align: justify` |
| D-21 | Language selection flows from bot → pipeline → agents |
| D-22 | Store selected language in syllabus_config table (already done in Phase 1) |
| D-23 | Pass language as parameter through: bot handler → pipeline → renderer/agents |

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within Phase 2 scope.

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| TERM-01 | Replace "True/False" with "Верно/Неверно" (ru) / "Дұрыс/Қате" (kk) | Translation keys exist: `assessment.true` / `assessment.false` |
| TERM-02 | Replace "Knowledge check" with "Проверка знаний" (ru) / "Білімді тексеру" (kk) | Add new terminology key |
| TERM-03 | Replace "Matching" with "Сопоставление" (ru) / "Сәйкестендіру" (kk) | Translation key exists: `assessment.matching` |
| TERM-04 | Replace "Next lesson / Previous lesson" with native equivalents | Translation keys exist: `ui.next_lesson` / `ui.previous_lesson` |
| TERM-05 | Replace "Learner" with "Обучающийся" (ru) / "Оқушы" (kk) | Translation key exists: `ui.learner` |
| TERM-06 | Replace "Learning objectives" with "Цели обучения" (ru) / "Оқу мақсаттары" (kk) | Translation key exists: `ui.learning_objectives` |
| TERM-07 | Create terminology glossary file for Russian | Extend `ru.yaml` with `terminology:` section |
| TERM-08 | Create terminology glossary file for Kazakh | Extend `kk.yaml` with `terminology:` section |
| TERM-09 | Update assessment generation prompts to use glossary terms | Modify `assessment/agent.py` to use dynamic substitution |
| TERM-10 | Update course structure prompts to use glossary terms | Modify `architect/agent.py` to use dynamic substitution |
| TERM-11 | Update UI template strings to use glossary terms | Modify `renderer.py` to pass translated strings to template |

## Standard Stack

### Core Infrastructure (Already Existing)
| Component | Location | Purpose |
|-----------|----------|---------|
| Translation loader | `translations/__init__.py` | `get_text()` with dot-notation, caching, fallback |
| Russian strings | `translations/ru.yaml` | Russian UI strings (extend with terminology) |
| Kazakh strings | `translations/kk.yaml` | Kazakh UI strings (extend with terminology) |
| Jinja2 templates | `scorm/templates/lesson.html.j2` | SCORM HTML rendering |
| CSS styling | `scorm/static/style.css` | Course appearance + smart justification |

### Integration Points
| Layer | Language Flow | Current State |
|-------|---------------|---------------|
| Bot | Handlers → DB storage | ✅ Language stored in `syllabus_config.language` |
| Pipeline | Thread through graph | ❌ Needs language parameter added |
| Renderer | Pre-translate strings | ❌ Needs modification to prepare UI strings |
| Agents | Dynamic prompt substitution | ❌ Needs prompt refactoring |

## Architecture Patterns

### Pattern 1: Dot-Notation Translation Access
**Location:** `translations/__init__.py:59-93`
**What:** `get_text("domain.key", lang="ru")` with fallback chain
**Why standard:** Already implemented, cached, supports format placeholders

```python
from scorm_agents.translations import get_text

# Usage in renderer/agents
true_false_label = get_text("assessment.true_false", lang=language)
knowledge_check = get_text("ui.knowledge_check", lang=language)
```

### Pattern 2: Pre-Translation Before Template
**Location:** `scorm/renderer.py:82-107`
**What:** Renderer prepares all UI strings, passes translated values to Jinja2
**Why standard:** Templates remain logic-free, translation decisions centralized

```python
# Current pattern (to extend)
assessment_data = _prepare_assessment_data(lesson_assessment)

# New: Prepare UI strings
ui_strings = _prepare_ui_strings(language)
# Returns dict with all translated labels

return template.render(
    ...,  # existing params
    **ui_strings,  # Spread all UI strings
)
```

### Pattern 3: Dynamic Prompt Construction
**Location:** `assessment/agent.py:141-158`, `architect/agent.py:18-97`
**What:** f-string substitution with terminology from glossary
**Why standard:** Single codebase, runtime language selection

```python
# Current (hardcoded English)
user_prompt = f"""Generate 2-3 True/False statements"""

# New (dynamic substitution)
from scorm_agents.translations import get_text
tf_label = get_text("terminology.true_false", lang=language)
user_prompt = f"""Generate 2-3 {tf_label} statements"""
```

### Pattern 4: Smart Justification CSS
**Location:** `scorm/static/style.css:233-236` (to modify)
**What:** Paragraphs >100 characters get `text-align: justify`
**Implementation:** Add class-based approach

```css
/* Current */
.lesson-content p {
  margin-bottom: var(--space-md);
  line-height: var(--leading-relaxed);
}

/* New: Smart justification */
.lesson-content p {
  margin-bottom: var(--space-md);
  line-height: var(--leading-relaxed);
  text-align: left;  /* Default left */
}

.lesson-content p.long-paragraph {
  text-align: justify;
  text-justify: inter-word;
}
```

### Pattern 5: Language Threading Through Pipeline
**Location:** `pipeline.py:26-50` (PipelineState, LessonState)
**What:** Add `language: str` to state dictionaries
**Why standard:** LangGraph Send API passes state to parallel workers

```python
# In PipelineState and LessonState
class PipelineState(TypedDict):
    ...
    language: str  # NEW

class LessonState(TypedDict):
    ...
    language: str  # NEW
```

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Translation key lookup | Custom dict traversal | `get_text()` with dot-notation | Already implemented, tested, cached |
| Template i18n | Pass translation function to templates | Pre-translate in renderer | Templates stay logic-free, easier to test |
| Language detection | Roll your own | Manual user selection (D-07) | Phase 1 decision — skip auto-detection |
| Text justification logic | JavaScript character counting | CSS classes + server-side threshold | Simpler, no JS overhead |
| Separate prompt per language | N prompt files | f-string substitution | Maintain single codebase |

## Runtime State Inventory

**None required for this phase.** Phase 2 is a code/config-only change with no stored data migration needs:

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None — terminology is computed at generation time | Code edit only |
| Live service config | None | N/A |
| OS-registered state | None | N/A |
| Secrets/env vars | None | N/A |
| Build artifacts | None | N/A |

**Backward compatibility:** Per D-15 through D-17, existing SCORM packages remain unchanged. New courses use new terminology automatically upon regeneration.

## Common Pitfalls

### Pitfall 1: Forgetting Language in Pipeline Threading
**What goes wrong:** Renderer receives language from pipeline, but assessment agent doesn't get it
**How to avoid:** Add `language` to both `PipelineState` and `LessonState`, verify all consumers receive it
**Warning signs:** English prompts in LLM traces despite Russian/Kazakh selection

### Pitfall 2: Template Using Hardcoded Strings
**What goes wrong:** Template shows "Learning Objectives" instead of "Цели обучения"
**How to avoid:** Audit every string in `lesson.html.j2`, ensure all come from renderer parameters
**Warning signs:** Visual inspection of generated SCORM packages shows English labels

### Pitfall 3: CSS Justification Breaking Layout
**What goes wrong:** Short headings or lists get justified, looks ugly
**How to avoid:** Apply `.long-paragraph` only to `<p>` tags with content >100 chars
**Warning signs:** Ragged text in short paragraphs or navigation elements

### Pitfall 4: Agent Prompts Still Using English Terms
**What goes wrong:** LLM generates "True/False" even though UI shows "Верно/Неверно"
**How to avoid:** Replace ALL educational terminology in system and user prompts with dynamic substitution
**Warning signs:** Assessment content has anglicisms despite localized UI

## Code Examples

### Terminology Section in YAML (New)
```yaml
# ru.yaml — add to existing file
terminology:
  learning_objective_prefix: "Обучающийся сможет"  # Replaces "Learner will be able to"
  module: "Модуль"
  lesson: "Урок"
  # Assessment types (reference to assessment.* keys)
  true_false_ref: "верно/неверно утверждения"
  matching_ref: "вопросы на сопоставление"
  mcq_ref: "вопросы с выбором ответа"
```

### Renderer UI String Preparation (New Pattern)
```python
# scorm/renderer.py — add new function

def _prepare_ui_strings(language: str) -> dict[str, str]:
    """Prepare all UI strings for template rendering.
    
    Args:
        language: Language code ('ru' or 'kk')
        
    Returns:
        Dictionary of translated UI strings for template
    """
    from scorm_agents.translations import get_text
    
    return {
        # Headings
        "learning_objectives_heading": get_text("ui.learning_objectives", lang=language),
        "knowledge_check_heading": get_text("ui.knowledge_check", lang=language),
        
        # Assessment labels
        "mcq_badge": get_text("assessment.single_choice", lang=language),
        "true_false_badge": get_text("assessment.true", lang=language) + "/" + 
                             get_text("assessment.false", lang=language),
        "matching_badge": get_text("assessment.matching", lang=language),
        
        # Navigation
        "nav_previous": get_text("ui.previous_lesson", lang=language),
        "nav_next": get_text("ui.next_lesson", lang=language),
        
        # Assessment UI
        "check_answers_btn": "Проверить ответы",  # Or add to YAML
        "correct_feedback": "✓ Верно!",
        "incorrect_feedback": "✗ Неверно.",
        "score_label": get_text("assessment.score", lang=language),
        "select_placeholder": "Выберите...",  # For matching dropdown
    }
```

### Template Parameter Usage (Modified)
```html+jinja
<!-- lesson.html.j2 — replace hardcoded strings -->

<!-- BEFORE -->
<h2>Learning Objectives</h2>
<span class="q-badge tf">True / False</span>
<a class="nav-link" href="{{ prev_file }}">← Previous Lesson</a>

<!-- AFTER -->
<h2>{{ learning_objectives_heading }}</h2>
<span class="q-badge tf">{{ true_false_badge }}</span>
<a class="nav-link" href="{{ prev_file }}">← {{ nav_previous }}</a>
```

### Assessment Agent Dynamic Prompt (Modified)
```python
# assessment/agent.py — modified generate_lesson_assessment()

async def generate_lesson_assessment(
    settings: Settings,
    lesson_content: LessonContent,
    language: str = "ru",  # NEW parameter
    callbacks: list | None = None,
) -> LessonAssessment:
    
    from scorm_agents.translations import get_text
    
    # Get terminology for this language
    mcq_label = get_text("assessment.single_choice", lang=language)
    tf_label = get_text("assessment.true", lang=language) + "/" + \
               get_text("assessment.false", lang=language)
    matching_label = get_text("assessment.matching", lang=language)
    
    user_prompt = f"""Create assessment questions for this lesson.

**Lesson**: {lesson_content.title}

**Content**:
{lesson_content.content[:8000]}

Generate:
- 3-5 {mcq_label} questions (4 options each, exactly ONE correct)
- 2-3 {tf_label} statements  
- 1 {matching_label} question (4-6 pairs)

Output format (JSON only):
{ASSESSMENT_SCHEMA}"""
```

### Architect Agent Terminology (Modified)
```python
# architect/agent.py — modified SYSTEM_PROMPT sections

# BEFORE: "Learning objectives for each lesson (what the learner will know/do)"
# AFTER: Dynamic substitution

# In build_system_prompt(), add:
from scorm_agents.translations import get_text

objectives_desc = get_text("terminology.objectives_description", lang=language)
# YAML: objectives_description: "цели обучения для каждого урока (что обучающийся будет знать/уметь)"

prompt = SYSTEM_PROMPT.replace(
    "Learning objectives for each lesson (what the learner will know/do)",
    objectives_desc
)
```

## Environment Availability

**SKIPPED (no external dependencies)** — Phase 2 requires no new tools, services, or runtimes beyond existing project infrastructure:
- Translation system already exists (Phase 1)
- vLLM endpoints already configured
- Jinja2 already a dependency
- No external translation APIs needed (per project constraints)

## Validation Architecture

### Dimension 8: Domain-Specific
**What makes this feature work?**
- Accurate Russian/Kazakh educational terminology
- Consistent application across UI, prompts, and generated content
- No anglicisms in user-facing output

**How to verify correctness?**
1. **YAML validation:** All terminology keys present in both ru.yaml and kk.yaml
2. **Template inspection:** Generated HTML contains native terms, not English
3. **LLM prompt verification:** Langfuse traces show localized terminology in prompts
4. **Generated content check:** Assessment questions use localized question types
5. **Visual review:** Course navigation and labels display native language

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.x + pytest-asyncio |
| Config file | `pyproject.toml` (existing) |
| Quick run command | `pytest tests/test_terminology.py -x -v` |
| Full suite command | `pytest tests/ -v --tb=short` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| TERM-01 | True/False labels localized | unit | `pytest tests/test_terminology.py::test_true_false_labels -x` | ❌ Wave 0 |
| TERM-07 | Russian glossary complete | unit | `pytest tests/test_terminology.py::test_ru_terminology_complete -x` | ❌ Wave 0 |
| TERM-08 | Kazakh glossary complete | unit | `pytest tests/test_terminology.py::test_kk_terminology_complete -x` | ❌ Wave 0 |
| TERM-09 | Assessment prompts use glossary | integration | `pytest tests/test_terminology.py::test_assessment_prompt_localization -x` | ❌ Wave 0 |
| TERM-10 | Architect prompts use glossary | integration | `pytest tests/test_terminology.py::test_architect_prompt_localization -x` | ❌ Wave 0 |
| TERM-11 | UI template strings localized | unit | `pytest tests/test_terminology.py::test_template_ui_strings -x` | ❌ Wave 0 |
| D-18-20 | Smart justification CSS works | unit | `pytest tests/test_terminology.py::test_smart_justification_css -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_terminology.py -x -k "test_terminology"`
- **Per wave merge:** `pytest tests/ -v --tb=short`
- **Phase gate:** Full suite green + visual inspection of generated SCORM package

### Wave 0 Gaps
- [ ] `tests/test_terminology.py` — covers TERM-01 through TERM-11
- [ ] `tests/fixtures/terminology.yaml` — expected terminology mappings for validation
- [ ] CSS justification test — verify `.long-paragraph` class behavior

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Separate translation files per language | Unified YAML with dot-notation | Phase 1 (2026-03-31) | Simpler maintenance, caching |
| Hardcoded English in templates | Pre-translated strings via renderer | Phase 2 (now) | Full localization |
| Static agent prompts | Dynamic f-string substitution | Phase 2 (now) | Language-agnostic agents |
| Always left-aligned text | Smart justification (100+ char threshold) | Phase 2 (now) | Better typography for Cyrillic |

## Sources

### Primary (HIGH confidence)
- `src/scorm_agents/translations/__init__.py` — Translation loader implementation
- `src/scorm_agents/translations/ru.yaml` — Russian strings (verified existing keys)
- `src/scorm_agents/translations/kk.yaml` — Kazakh strings (verified existing keys)
- `src/scorm_agents/scorm/renderer.py` — Renderer patterns for data preparation
- `src/scorm_agents/assessment/agent.py` — Current prompt structure
- `src/scorm_agents/architect/agent.py` — Current SYSTEM_PROMPT
- `src/scorm_agents/pipeline.py` — State definitions for language threading

### Secondary (MEDIUM confidence)
- `.planning/phases/02-terminology-anglicism-removal/02-CONTEXT.md` — User decisions
- `.planning/REQUIREMENTS.md` — TERM-01 through TERM-11 requirements

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — Existing infrastructure well-understood
- Architecture: HIGH — Clear patterns from Phase 1
- Pitfalls: MEDIUM — Some edge cases in prompt substitution may emerge
- Test coverage: LOW — No existing terminology tests, must create from scratch

**Research date:** 2026-03-31
**Valid until:** 30 days (stable domain — i18n patterns don't change rapidly)

---

## RESEARCH COMPLETE

**Phase:** 2 — Terminology & Anglicism Removal
**Confidence:** HIGH

### Key Findings
1. **Translation infrastructure ready:** Phase 1 delivered `get_text()` with caching, dot-notation, and fallback — extend with `terminology:` section
2. **Clear modification points:** 8 files identified (YAML ×2, renderer, template, CSS, agents ×2, pipeline)
3. **Pre-translation pattern:** Renderer prepares UI strings, templates receive translated values (no logic in Jinja2)
4. **Dynamic prompt construction:** f-string substitution for agent prompts — single codebase, runtime language
5. **Smart justification:** CSS class-based approach with 100-character threshold

### File Created
`.planning/phases/02-terminology-anglicism-removal/02-RESEARCH.md`

### Ready for Planning
Research complete. Planner can now create PLAN.md files with confidence in the approach.
