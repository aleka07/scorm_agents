---
status: investigating
trigger: "KeyError: 'instruction' in assessment/schema.py:81 during course generation"
created: "2026-04-01"
updated: "2026-04-01"
---

## Current Focus
hypothesis: LLM is generating matching questions without the 'instruction' field that the schema requires
test: Examine schema.py agent.py to understand expected structure and prompt mismatch
expecting: Find why instruction field is missing despite being in JSON schema
next_action: Compare prompt instructions with JSON schema requirements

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

## Root Cause Analysis

**The Problem:**
1. JSON schema requires `instruction` field for matching questions (required array)
2. Prompt does NOT tell LLM to include an `instruction` field
3. LLM generates matching questions with only `pairs`, missing `instruction`
4. Parser crashes with KeyError when trying to access data["instruction"]

**Why This Happens:**
- The prompt at lines 77-80 describes matching questions as "1 matching question (4-6 pairs)"
- But never mentions that each matching question needs an "instruction" field explaining what to match
- The LLM only outputs the pairs, not understanding it needs to provide instructions

## Resolution Options

**Option 1: Fix the Prompt (Recommended)**
Update the prompt to explicitly require the instruction field:
```
- 1 matching question with:
  - "instruction": brief description of what to match (e.g., "Match the terms with their definitions")
  - "pairs": 4-6 pairs of related concepts with "left" and "right" values
```

**Option 2: Make Field Optional**
Change schema to make instruction optional with default empty string, but this loses the instructional context for matching questions.

## Recommended Fix
Apply Option 1 - update the prompt in assessment/agent.py to explicitly mention the instruction field requirement.
