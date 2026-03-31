---
phase: 02-terminology-anglicism-removal
plan: 04
wave: 3
subsystem: testing
status: completed
completed_at: "2026-03-31"
depends_on:
  - 02-02
  - 02-03
requires:
  - TERM-07
  - TERM-08
  - TERM-09
  - TERM-10
  - TERM-11
tags: [testing, terminology, i18n, tdd]
tech-stack:
  added:
    - pytest fixtures for terminology validation
    - yaml-based test expectations
  patterns:
    - TDD: RED-GREEN-REFACTOR for test suite
    - Dot-notation translation key access
    - Model field introspection for Pydantic
key-files:
  created:
    - tests/fixtures/expected_terminology.yaml
    - tests/test_terminology.py
  modified:
    - src/scorm_agents/bot/handlers/syllabus.py (verified)
    - src/scorm_agents/bot/handlers/registration.py (verified)
decisions:
  - Existing bot-to-pipeline language flow was already correct (no changes needed)
  - Test fixture pattern: YAML-based expectations for terminology validation
  - Use model_fields for Pydantic introspection (not __init__ signature)
metrics:
  duration: "2h"
  tasks_completed: 3
  tests_added: 19
  test_coverage: "TERM-01 through TERM-11, D-18 through D-20"
---

# Phase 02 Plan 04: Test Suite and Bot Integration Summary

**Test Suite and Bot Integration** — Create comprehensive test suite verifying all terminology requirements, ensure bot correctly passes language selection to pipeline, and validate end-to-end localization flow.

## What Was Built

### 1. Test Fixtures (tests/fixtures/expected_terminology.yaml)
- **Source of truth** for required terminology mappings
- Contains 19 `required_keys` that MUST exist in ru.yaml and kk.yaml
- Contains `expected_values.ru` and `expected_values.kk` for verified terminology
- Used by test suite to validate actual YAML files

### 2. Comprehensive Test Suite (tests/test_terminology.py)
- **19 tests** covering all TERM requirements
- **5 test classes** organized by concern:

| Class | Tests | Coverage |
|-------|-------|----------|
| TestTerminologyGlossary | 8 | TERM-01 through TERM-08 |
| TestRendererLocalization | 3 | TERM-11 UI strings |
| TestSmartJustification | 3 | D-18 through D-20 |
| TestAgentPromptLocalization | 2 | TERM-09, TERM-10 |
| TestBotLanguageIntegration | 3 | Bot-to-pipeline flow |

### 3. Bot Integration Verification
- Verified `SyllabusConfig` model has `language` field with default "ru"
- Verified `get_syllabus_config()` returns config with language
- Verified `pipeline_runner.py` passes language to `run_architect()` and `run_pipeline()`
- No code changes needed — integration was already correct

## Key Implementation Details

### Terminology Tests (TERM-01 through TERM-06)
```python
def test_true_false_localization(self):
    """TERM-01: True/False replaced with native terms."""
    ru_tf = get_text("terminology.true_false", lang="ru")
    kk_tf = get_text("terminology.true_false", lang="kk")
    
    assert "верно" in ru_tf.lower() or "неверно" in ru_tf.lower()
    assert "дұрыс" in kk_tf.lower() or "қате" in kk_tf.lower()
    # Should NOT contain English
    assert "true" not in ru_tf.lower()
    assert "false" not in ru_tf.lower()
```

### Smart Justification Tests (D-18 through D-20)
```python
def test_long_paragraph_gets_class(self):
    """Paragraphs >= 100 chars get long-paragraph class."""
    long_text = "This is a very long paragraph..."  # 100+ chars
    html = f"<p>{long_text}</p>"
    result = _apply_smart_justification(html)
    
    assert 'class="long-paragraph"' in result
```

### Agent Function Signature Tests (TERM-09, TERM-10)
```python
def test_assessment_agent_accepts_language_param(self):
    """Assessment agent function signature includes language."""
    from scorm_agents.assessment.agent import generate_lesson_assessment
    import inspect
    
    sig = inspect.signature(generate_lesson_assessment)
    assert "language" in sig.parameters
    assert sig.parameters["language"].default == "ru"
```

## Test Results

```
$ uv run pytest tests/test_terminology.py -x --tb=short -q
.....................                                                      [100%]
19 passed in 5.54s
```

All tests pass, verifying:
- ✅ Russian terminology complete (19 keys, Cyrillic content)
- ✅ Kazakh terminology complete (19 keys, Cyrillic content)
- ✅ No anglicisms in terminology keys
- ✅ UI strings localized in renderer
- ✅ Smart justification applies CSS classes correctly
- ✅ Agent functions accept language parameter
- ✅ Bot passes language to pipeline

## Deviations from Plan

**None** — plan executed exactly as written.

Minor test implementation adjustment:
- Used `SyllabusConfig.model_fields` instead of `inspect.signature()` for Pydantic model introspection (pattern correction)
- Used `@pytest.mark.asyncio` decorator for async test method

## Known Stubs

None. All terminology keys are fully implemented in ru.yaml and kk.yaml.

## Commit History

| Hash | Message |
|------|---------|
| 9405c40 | test(02-04): add expected_terminology.yaml fixture |
| 8960f7d | test(02-04): add comprehensive terminology test suite |

## Self-Check: PASSED

- [x] tests/fixtures/expected_terminology.yaml exists
- [x] tests/test_terminology.py exists with 19 tests
- [x] All 19 tests pass
- [x] TERM-01 through TERM-11 covered
- [x] Bot language flow verified
- [x] Commits recorded

## Next Steps

Phase 02 is now complete with all 4 plans:
- 02-01: Terminology Glossary and Smart Justification CSS
- 02-02: Renderer UI String Localization
- 02-03: Agent Prompt Localization and Pipeline Language Threading
- 02-04: Test Suite and Bot Integration (this plan)

Ready for Phase 03: Small Document Handling.
