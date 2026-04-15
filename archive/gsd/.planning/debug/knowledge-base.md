# GSD Debug Knowledge Base

Resolved debug sessions. Used by `gsd-debugger` to surface known-pattern hypotheses at the start of new investigations.

---

## assessment-schema-typeerror — TypeError when parsing assessment with string instead of dict
- **Date:** 2026-04-01
- **Error patterns:** TypeError, string indices must be integers, assessment, schema, from_dict, matching, lesson assessment
- **Root cause:** LLM produces valid JSON where 'matching' array contains strings instead of objects. from_dict() methods assume schema-compliant data and don't validate types before accessing dict keys.
- **Fix:** Add defensive type checking to all from_dict() methods to return None for malformed data, filter out None values in LessonAssessment.from_dict(), and log warnings with the actual malformed data.
- **Files changed:** src/scorm_agents/assessment/schema.py, tests/test_assessment_schema_defensive.py
---
