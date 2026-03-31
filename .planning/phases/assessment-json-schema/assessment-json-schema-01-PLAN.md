---
phase: assessment-json-schema
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - src/scorm_agents/assessment/schema.py
  - src/scorm_agents/assessment/agent.py
  - src/scorm_agents/clients/llm.py
autonomous: true
requirements:
  - JSON-01
  - JSON-02
  - JSON-03
  - JSON-04
must_haves:
  truths:
    - Assessment agent generates 100% valid JSON output
    - No manual JSON parsing required
    - No retry loops needed for JSON validation
    - vLLM guided_json enforces schema at model level
  artifacts:
    - path: src/scorm_agents/assessment/schema.py
      provides: ASSESSMENT_JSON_SCHEMA dict with proper JSON Schema structure
      min_lines: 20
      contains: "ASSESSMENT_JSON_SCHEMA"
    - path: src/scorm_agents/clients/llm.py
      provides: create_llm with guided_json parameter support
      min_lines: 50
      contains: "guided_json"
    - path: src/scorm_agents/assessment/agent.py
      provides: generate_lesson_assessment using structured outputs
      min_lines: 200
      pattern: "extra_body.*guided_json"
  key_links:
    - from: agent.py
      to: llm.py
      via: create_llm with guided_json parameter
      pattern: "guided_json=ASSESSMENT_JSON_SCHEMA"
    - from: agent.py
      to: schema.py
      via: ASSESSMENT_JSON_SCHEMA import
      pattern: "from.*schema.*import.*ASSESSMENT_JSON_SCHEMA"
---

<objective>
Implement vLLM-guided JSON Schema structured outputs for the assessment agent to guarantee 100% valid JSON and eliminate manual parsing errors.

Purpose: The assessment agent currently suffers from "Invalid \escape" errors and requires manual JSON parsing with retry loops. vLLM's native guided_json feature can enforce schema compliance at the model level, completely eliminating these issues.

Output: 
1. ASSESSMENT_JSON_SCHEMA — Proper JSON Schema object for assessment structure
2. create_llm enhancement — Support for guided_json via extra_body parameter
3. Refactored generate_lesson_assessment — Uses structured outputs, no manual parsing
4. Removed legacy code — _parse_assessment_json, manual error handling, retry logic
</objective>

<execution_context>
@.planning/ROADMAP.md
@.planning/PROJECT.md
@.planning/STATE.md
</execution_context>

<context>
Current pain points in src/scorm_agents/assessment/agent.py:
- ASSESSMENT_SCHEMA is a string with example JSON (not a real JSON Schema)
- _parse_assessment_json manually parses dict into dataclasses with error-prone logic
- _validate_assessment checks structural constraints but runs AFTER parsing
- generate_lesson_assessment has retry loops (2 attempts) for JSON errors
- "Invalid \escape" errors occur during json.loads()

vLLM's guided_json approach:
- Pass schema via extra_body={"guided_json": schema_dict}
- LLM generates output guaranteed to match schema
- No manual parsing needed — response.content is valid JSON
- Use with_structured_output() or direct extra_body parameter

From src/scorm_agents/clients/llm.py:
- create_llm already uses extra_body for chat_template_kwargs
- Can extend to support guided_json parameter

Schema structure to convert:
```
ASSESSMENT_SCHEMA (current string example):
{
  "mcq": [{"question": "...", "options": [...], "explanation": "..."}],
  "true_false": [{"statement": "...", "is_true": true, "explanation": "..."}],
  "matching": [{"instruction": "...", "pairs": [{"left": "...", "right": "..."}]}]
}
```

Target JSON Schema (for guided_json):
```json
{
  "type": "object",
  "properties": {
    "mcq": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "question": {"type": "string"},
          "options": {
            "type": "array",
            "items": {
              "type": "object",
              "properties": {
                "text": {"type": "string"},
                "is_correct": {"type": "boolean"}
              },
              "required": ["text", "is_correct"]
            },
            "minItems": 2,
            "maxItems": 4
          },
          "explanation": {"type": "string"}
        },
        "required": ["question", "options"]
      },
      "minItems": 3,
      "maxItems": 5
    },
    "true_false": {...},
    "matching": {...}
  },
  "required": ["mcq", "true_false", "matching"]
}
```
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Create proper ASSESSMENT_JSON_SCHEMA</name>
  <files>src/scorm_agents/assessment/schema.py</files>
  <behavior>
    - Test: ASSESSMENT_JSON_SCHEMA is a valid JSON Schema (type: object)
    - Test: Schema has properties for mcq, true_false, matching
    - Test: MCQ items have required fields: question, options (array of 2-4 items)
    - Test: Each option has required fields: text (string), is_correct (boolean)
    - Test: True/False items have required fields: statement (string), is_true (boolean)
    - Test: Matching items have required fields: instruction (string), pairs (array)
    - Test: Each pair has required fields: left (string), right (string)
    - Test: JSON Schema passes jsonschema.validate() if available
  </behavior>
  <action>
    Convert the ASSESSMENT_SCHEMA string from agent.py into a proper JSON Schema object ASSESSMENT_JSON_SCHEMA in schema.py.
    
    Requirements:
    - Define as Python dict at module level (not a string)
    - Include type constraints ("type": "object", "type": "array", etc.)
    - Include "required" arrays for all objects
    - Set minItems/maxItems for arrays (MCQ: 3-5 questions, 2-4 options, T/F: 2-3, Matching: 1 with 4-6 pairs)
    - Import at top of agent.py to replace ASSESSMENT_SCHEMA
    - Keep backward compatibility — export both if needed during transition
    
    Structure:
    ```python
    ASSESSMENT_JSON_SCHEMA = {
        "type": "object",
        "properties": {
            "mcq": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "question": {"type": "string"},
                        "options": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "text": {"type": "string"},
                                    "is_correct": {"type": "boolean"}
                                },
                                "required": ["text", "is_correct"]
                            },
                            "minItems": 2,
                            "maxItems": 4
                        },
                        "explanation": {"type": "string"}
                    },
                    "required": ["question", "options"]
                },
                "minItems": 3,
                "maxItems": 5
            },
            "true_false": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "statement": {"type": "string"},
                        "is_true": {"type": "boolean"},
                        "explanation": {"type": "string"}
                    },
                    "required": ["statement", "is_true"]
                },
                "minItems": 2,
                "maxItems": 3
            },
            "matching": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "instruction": {"type": "string"},
                        "pairs": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "left": {"type": "string"},
                                    "right": {"type": "string"}
                                },
                                "required": ["left", "right"]
                            },
                            "minItems": 4,
                            "maxItems": 6
                        }
                    },
                    "required": ["instruction", "pairs"]
                },
                "minItems": 1,
                "maxItems": 1
            }
        },
        "required": ["mcq", "true_false", "matching"]
    }
    ```
  </action>
  <verify>
    <automated>cd /home/gx10-5/projects/scorm_agents && python -c "
from scorm_agents.assessment.schema import ASSESSMENT_JSON_SCHEMA
import json

# Verify it's a dict
assert isinstance(ASSESSMENT_JSON_SCHEMA, dict), 'Must be a dict'

# Verify structure
assert ASSESSMENT_JSON_SCHEMA.get('type') == 'object', 'Root must be object'
assert 'properties' in ASSESSMENT_JSON_SCHEMA, 'Must have properties'
props = ASSESSMENT_JSON_SCHEMA['properties']
assert 'mcq' in props, 'Must have mcq'
assert 'true_false' in props, 'Must have true_false'
assert 'matching' in props, 'Must have matching'

# Verify MCQ structure
mcq = props['mcq']
assert mcq.get('type') == 'array', 'MCQ must be array'
assert 'items' in mcq, 'MCQ must have items'
assert 'minItems' in mcq and 'maxItems' in mcq, 'MCQ must have min/max items'

# Verify it's valid JSON when serialized
json.dumps(ASSESSMENT_JSON_SCHEMA)
print('✓ ASSESSMENT_JSON_SCHEMA is valid')
"
    </automated>
  </verify>
  <done>ASSESSMENT_JSON_SCHEMA defined as proper JSON Schema dict in schema.py with all required fields and constraints</done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Add guided_json support to create_llm</name>
  <files>src/scorm_agents/clients/llm.py</files>
  <behavior>
    - Test: create_llm accepts guided_json parameter
    - Test: When guided_json provided, it's included in extra_body
    - Test: guided_json coexists with chat_template_kwargs
    - Test: Without guided_json, extra_body only has chat_template_kwargs
    - Test: Existing calls without guided_json continue to work
  </behavior>
  <action>
    Modify create_llm in src/scorm_agents/clients/llm.py to support guided_json parameter.
    
    Requirements:
    - Add guided_json: dict | None = None parameter to create_llm signature
    - Build extra_body dict that includes both chat_template_kwargs AND guided_json when provided
    - Merge logic: start with chat_template_kwargs, add guided_json if provided
    - Pass merged extra_body to ChatOpenAI constructor
    
    Implementation:
    ```python
    def create_llm(
        settings: Settings,
        callbacks: list | None = None,
        guided_json: dict | None = None,  # NEW PARAMETER
        **overrides,
    ) -> ChatOpenAI:
        # ... existing code ...
        
        # Build extra_body
        extra_body = {
            "chat_template_kwargs": {
                "enable_thinking": enable_thinking,
            }
        }
        
        # Add guided_json if provided
        if guided_json is not None:
            extra_body["guided_json"] = guided_json
        
        return ChatOpenAI(
            # ... other params ...
            extra_body=extra_body,
            **overrides,
        )
    ```
    
    Edge cases:
    - guided_json=None (default) — only chat_template_kwargs in extra_body
    - guided_json={} — include empty guided_json (valid but unusual)
    - Future: may add other guided_* parameters (guided_regex, guided_choice, etc.)
  </action>
  <verify>
    <automated>cd /home/gx10-5/projects/scorm_agents && python -c "
from scorm_agents.clients.llm import create_llm
from scorm_agents.config import get_settings

settings = get_settings()

# Test 1: Without guided_json
llm1 = create_llm(settings)
assert hasattr(llm1, 'extra_body'), 'LLM must have extra_body'
assert 'chat_template_kwargs' in llm1.extra_body, 'Must have chat_template_kwargs'
assert 'guided_json' not in llm1.extra_body, 'Should not have guided_json when not provided'

# Test 2: With guided_json
test_schema = {'type': 'object', 'properties': {'test': {'type': 'string'}}}
llm2 = create_llm(settings, guided_json=test_schema)
assert 'guided_json' in llm2.extra_body, 'Must have guided_json when provided'
assert llm2.extra_body['guided_json'] == test_schema, 'guided_json must match input'
assert 'chat_template_kwargs' in llm2.extra_body, 'Must still have chat_template_kwargs'

print('✓ create_llm guided_json support works')
"
    </automated>
  </verify>
  <done>create_llm accepts guided_json parameter and includes it in extra_body when provided</done>
</task>

<task type="auto" tdd="true">
  <name>Task 3: Refactor generate_lesson_assessment with guided_json</name>
  <files>src/scorm_agents/assessment/agent.py</files>
  <behavior>
    - Test: generate_lesson_assessment uses create_llm with guided_json=ASSESSMENT_JSON_SCHEMA
    - Test: Response is parsed directly with json.loads() — no manual field extraction
    - Test: Response dict converts to LessonAssessment via from_dict()
    - Test: No retry loops — single LLM call
    - Test: No _parse_assessment_json call — deleted function
    - Test: _retry_prompt function also removed
    - Test: Assessment validation still runs (_validate_assessment) but no JSON retry
    - Test: On validation issues, log warning but return assessment (no retry for structure)
    - Test: Generate 3-5 MCQs, 2-3 T/F, 1 matching as per prompt requirements
  </behavior>
  <action>
    Refactor generate_lesson_assessment in agent.py to use guided_json structured outputs.
    
    Changes needed:
    
    1. Update imports:
    - Import ASSESSMENT_JSON_SCHEMA from schema (replacing ASSESSMENT_SCHEMA string)
    - Keep imports for LessonAssessment, validation, etc.
    
    2. Create LLM with guided_json:
    ```python
    llm = create_llm(settings, guided_json=ASSESSMENT_JSON_SCHEMA, callbacks=callbacks)
    ```
    
    3. Simplified prompt — no schema example needed:
    ```python
    user_prompt = f\"\"\"Create assessment questions for this lesson.

**Lesson**: {lesson_content.title}

**Content**:
{lesson_content.content[:8000]}

Generate:
- 3-5 {mcq_label} questions (4 options each, exactly ONE correct answer)
- 2-3 {tf_label} (clear true/false statements about the content)
- 1 {matching_label} (4-6 pairs of related concepts)

Use the following terminology:
- For true/false questions: Use \"{get_text('assessment.true', lang=language)}\" and \"{get_text('assessment.false', lang=language)}\" as answer labels
- For multiple choice: Label options as A, B, C, D
- For matching: Use letters (A, B, C...) for left column and numbers (1, 2, 3...) for right column

Output valid JSON matching the schema.\"\"\"
    ```
    
    4. Single invocation — no retry loop:
    ```python
    response = await llm.ainvoke(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        config={"callbacks": callbacks} if callbacks else {}
    )
    
    # Parse guaranteed-valid JSON
    data = json.loads(response.content)
    assessment = LessonAssessment.from_dict({"lesson_title": lesson_content.title, **data})
    
    # Validate structure (but don't retry — JSON is guaranteed valid by vLLM)
    issues = _validate_assessment(assessment)
    if issues:
        logger.warning("Assessment validation issues for '%s': %s", lesson_content.title, issues)
    
    return assessment
    ```
    
    5. Delete obsolete code:
    - Remove ASSESSMENT_SCHEMA string constant (moved to ASSESSMENT_JSON_SCHEMA in schema.py)
    - Remove _parse_assessment_json() function entirely
    - Remove _retry_prompt() function entirely
    - Remove retry_async decorator usage for assessment generation
    - Remove manual markdown fence stripping (not needed with guided_json)
    - Remove the for attempt in range(2) retry loop
    - Remove fallback empty assessment creation in error handler
    
    6. Keep _validate_assessment:
    - Still useful to catch logic errors (wrong number of correct MCQ answers)
    - But don't retry — just log and return
    - Consider if validation should be stricter (raise exception vs log warning)
  </action>
  <verify>
    <automated>cd /home/gx10-5/projects/scorm_agents && python -c "
import inspect
from scorm_agents.assessment import agent

# Verify _parse_assessment_json is removed
assert not hasattr(agent, '_parse_assessment_json'), '_parse_assessment_json should be removed'

# Verify _retry_prompt is removed
assert not hasattr(agent, '_retry_prompt'), '_retry_prompt should be removed'

# Verify generate_lesson_assessment signature unchanged (backward compat)
sig = inspect.signature(agent.generate_lesson_assessment)
params = list(sig.parameters.keys())
assert 'settings' in params, 'Must have settings param'
assert 'lesson_content' in params, 'Must have lesson_content param'
assert 'language' in params, 'Must have language param'
assert 'callbacks' in params, 'Must have callbacks param'

# Verify ASSESSMENT_SCHEMA string is gone
source = inspect.getsource(agent)
assert 'ASSESSMENT_SCHEMA' not in source or 'ASSESSMENT_JSON_SCHEMA' in source, 'Should use ASSESSMENT_JSON_SCHEMA'

# Verify no retry loop pattern
assert 'for attempt in range' not in source, 'Should not have retry loop'

# Verify guided_json usage
assert 'guided_json' in source, 'Must use guided_json parameter'

print('✓ generate_lesson_assessment refactored correctly')
"
    </automated>
  </verify>
  <done>generate_lesson_assessment uses guided_json, no manual parsing, no retry loops, removed obsolete functions</done>
</task>

</tasks>

<verification>
Before committing, verify:

1. **Schema completeness**: ASSESSMENT_JSON_SCHEMA has all required fields and constraints
2. **LLM client**: create_llm properly merges guided_json into extra_body
3. **Agent refactor**: All obsolete code removed (_parse_assessment_json, _retry_prompt, retry loop)
4. **Imports**: agent.py imports ASSESSMENT_JSON_SCHEMA from schema.py
5. **Backward compatibility**: generate_lesson_assessment signature unchanged
6. **No regressions**: Tests for other agents still pass (architect, writer)
</verification>

<success_criteria>
- [ ] ASSESSMENT_JSON_SCHEMA defined in schema.py as proper JSON Schema dict
- [ ] create_llm accepts and passes guided_json via extra_body
- [ ] generate_lesson_assessment uses guided_json parameter
- [ ] _parse_assessment_json function deleted
- [ ] _retry_prompt function deleted
- [ ] No retry loops in generate_lesson_assessment
- [ ] Manual markdown fence stripping removed
- [ ] All verification tests pass
- [ ] No mock tests — real assessment generation tested if vLLM available
</success_criteria>

<output>
After completion, create `.planning/phases/assessment-json-schema/assessment-json-schema-01-SUMMARY.md` with:
- Summary of changes made
- Before/after code comparison
- Test results
- Any follow-up tasks or notes
</output>
