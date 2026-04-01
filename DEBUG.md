---
status: resolved
trigger: "KeyError: 'instruction' in assessment/schema.py:81 during course generation"
created: "2026-04-01"
updated: "2026-04-01"
---

## Current Focus
status: ✅ RESOLVED
fix: Updated assessment prompt to include 'instruction' field requirement
commit: 1876aea

## Symptoms
expected: Course generation should complete successfully with assessment creation
actual: KeyError: 'instruction' at schema.py:81 during process_lesson task
errors: |
  KeyError: 'instruction'
  File "src/scorm_agents/assessment/schema.py", line 81, in from_dict
    instruction=data["instruction"],
  During task with name 'process_lesson'

## Evidence
- checked: assessment/schema.py MatchingQuestion class
  found: from_dict() requires data["instruction"] as mandatory field (line 81)
  implication: No default value or null handling for missing instruction

- checked: assessment/schema.py JSON schema (lines 188-212)
  found: matching.items.properties includes "instruction" with type "string"
  found: matching.items.required includes ["instruction", "pairs"]
  implication: Schema demands instruction field but LLM might not be providing it

- checked: assessment/agent.py prompt (lines 77-85)
  found: Prompt says "- 1 {matching_label} (4-6 pairs of related concepts)"
  found: No mention of 'instruction' field in the prompt description
  implication: LLM doesn't know it needs to provide an instruction field

## Eliminated
- hypothesis: Schema doesn't require instruction field
  evidence: JSON schema clearly marks instruction as required (line 208)
  status: ELIMINATED

## Root Cause
JSON schema requires `instruction` field for matching questions, but the prompt didn't tell the LLM to include it. The LLM generated matching questions with only `pairs`, causing KeyError during parsing.

## Resolution Applied

**Fix:** Updated `src/scorm_agents/assessment/agent.py` lines 77-87

**Before:**
```
- 1 {matching_label} (4-6 pairs of related concepts)
```

**After:**
```
- 1 {matching_label} with:
  - "instruction": brief description of what to match (e.g., "Match terms with their definitions")
  - "pairs": 4-6 pairs of related concepts with "left" and "right" values
```

Also updated IMPORTANT section to clarify matching must have `instruction` field.

## Verification
- [x] Prompt now explicitly describes instruction field requirement
- [x] JSON schema requirement matches prompt description  
- [x] Fix committed as 1876aea
