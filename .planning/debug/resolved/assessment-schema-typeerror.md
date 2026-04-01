---
status: resolved
trigger: "TypeError: string indices must be integers, not 'str' at assessment/schema.py:81 during course generation"
created: 2026-04-01T00:00:00Z
updated: 2026-04-01T10:25:00Z
---

## Current Focus

status: ✅ RESOLVED
fix: Added defensive type checking to all from_dict() methods in assessment schema

## Symptoms

expected: Assessment generation should parse LLM output and create LessonAssessment object successfully

actual: TypeError crash when parsing matching questions - data is treated as dict but is actually a string

errors: |
  TypeError: string indices must be integers, not 'str'
  File "src/scorm_agents/assessment/schema.py", line 81, in from_dict
    instruction=data["instruction"],
  File "src/scorm_agents/assessment/schema.py", line 111, in from_dict
    matching=[MatchingQuestion.from_dict(q) for q in data.get("matching", [])],
  During task with name 'process_lesson'

reproduction: Generate course with assessment - happens during assessment generation phase after content generation

started: Started recently - likely related to recent changes in assessment prompt or JSON schema

## Eliminated

- hypothesis: KeyError on 'instruction' field
  evidence: Previous fix 1876aea addressed this, but current error is TypeError about string indices, not KeyError
  timestamp: 2026-04-01

## Evidence

- timestamp: 2026-04-01T10:15:00Z
  checked: assessment/schema.py line 81 in MatchingQuestion.from_dict
  found: instruction=data["instruction"] assumes data is a dict, but error indicates data is a string
  implication: One of the items in the matching array is a string, not a dict with 'instruction' key

- timestamp: 2026-04-01T10:16:00Z
  checked: assessment/schema.py line 111 in LessonAssessment.from_dict
  found: matching=[MatchingQuestion.from_dict(q) for q in data.get("matching", [])] iterates over array items
  implication: The LLM is producing valid JSON but with wrong structure - matching array contains strings instead of objects

- timestamp: 2026-04-01T10:17:00Z
  checked: assessment/agent.py _validate_assessment function
  found: Validation only runs AFTER from_dict() succeeds, checking logic (correct answers, duplicates) not structure
  implication: No pre-validation of LLM output structure before parsing into objects

- timestamp: 2026-04-01T10:18:00Z
  checked: JSON schema ASSESSMENT_JSON_SCHEMA
  found: Schema correctly defines matching as array of objects with instruction and pairs required
  implication: vLLM guided_json is not reliably enforcing the schema, or LLM is bypassing constraints

## Resolution

root_cause: The LLM produces valid JSON where the 'matching' array contains a string instead of an object. The from_dict() methods assume schema-compliant data and don't validate types before accessing dict keys. When a string is passed to MatchingQuestion.from_dict(), accessing data["instruction"] fails with TypeError because strings don't support string keys.

fix: Added defensive type checking to all from_dict() methods:
1. Check if data is a dict before accessing keys
2. Return None for malformed data with detailed warning logs
3. Filter out None values in LessonAssessment.from_dict()
4. Log warnings when questions are filtered out

verification: 
- [x] All 10 defensive parsing tests pass
- [x] String input returns None instead of crashing
- [x] Valid data works normally
- [x] Mixed valid/invalid data filters correctly
- [x] Error messages include actual malformed data for debugging

files_changed:
- src/scorm_agents/assessment/schema.py (added logging import, updated all from_dict methods)
- tests/test_assessment_schema_defensive.py (new test file with 10 tests)
