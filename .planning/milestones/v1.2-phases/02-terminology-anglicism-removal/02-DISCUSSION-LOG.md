# Phase 2: Terminology & Anglicism Removal - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-31
**Phase:** 02-terminology-anglicism-removal
**Areas discussed:** Glossary Format, Template Internationalization, Prompt Engineering, Schema Naming, Backward Compatibility, Text Alignment

---

## Glossary Format & Location

| Option | Description | Selected |
|--------|-------------|----------|
| Extend existing ru.yaml/kk.yaml | Add terminology: section to existing translation files | ✓ |
| Separate terminology files | Create terminology_ru.yaml and terminology_kk.yaml | |

**User's choice:** Extend existing YAML files
**Notes:** User prefers unified location for all translations, avoiding fragmentation

---

## Template Internationalization

| Option | Description | Selected |
|--------|-------------|----------|
| Pre-translated strings | Renderer translates before passing to template | ✓ |
| Translation function in template | Pass t() function to Jinja2 | |

**User's choice:** Pre-translated strings (Variant B)
**Notes:** Initially user said "тут я не знаю честно" (I honestly don't know here). Recommended Variant B based on existing code patterns. User agreed: "Да, делай Вариант B"

---

## Prompt Engineering Strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Dynamic prompts | Substitute terms at runtime in code | ✓ |
| Static multilingual prompts | Separate prompt files per language | |

**User's choice:** Dynamic prompts
**Notes:** More flexible, single codebase

---

## Schema & Class Naming

| Option | Description | Selected |
|--------|-------------|----------|
| English class names | Keep TrueFalseQuestion, MatchingQuestion | ✓ |
| Localized class names | Rename to Russian/Kazakh equivalents | |

**User's choice:** Keep English class names
**Notes:** Internal implementation detail, doesn't affect user-visible output

---

## Backward Compatibility

| Option | Description | Selected |
|--------|-------------|----------|
| New courses only | Existing packages remain unchanged | ✓ |
| Regeneration option | Provide migration for old courses | |

**User's choice:** New courses only
**Notes:** Standard practice — don't touch working courses

---

## Text Alignment (Enlik Feedback)

| Option | Description | Selected |
|--------|-------------|----------|
| Smart justification | Long paragraphs justify, short stay left | ✓ |
| All justified | All paragraphs text-align: justify | |
| No change | Keep left-aligned as current | |

**User's choice:** Smart justification (long >100 chars justify)
**Notes:** Feedback from Enlik about text justification in SCORM templates. User chose middle ground.

---

## the agent's Discretion

None — user made explicit choices for all areas.

---

## Deferred Ideas

None — discussion stayed within Phase 2 scope.

---

## Additional Context

**Language:** Discussion conducted in Russian at user's request ("так, давай вопосы на русском")

**External Feedback:** Enlik provided feedback about text justification in paragraphs — captured as D-18 through D-20

**Key Decisions Summary:**
- 20 decisions captured (D-01 through D-20)
- 3 major architectural choices (glossary location, template i18n, prompt strategy)
- 1 UX enhancement from external feedback (smart text justification)

