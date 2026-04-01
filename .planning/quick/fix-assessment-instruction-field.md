# Quick Task: Fix Assessment Prompt Missing 'instruction' Field

## Trigger
KeyError: 'instruction' in assessment/schema.py:81 during course generation

## Problem
The JSON schema requires an `instruction` field for matching questions, but the prompt didn't tell the LLM to include it. The prompt only said "1 matching question (4-6 pairs)" without mentioning the required instruction field.

## Fix Applied
Updated `src/scorm_agents/assessment/agent.py` lines 77-85:

**Before:**
```
Generate:
- 3-5 {mcq_label} questions (4 options each, exactly ONE correct answer)
- 2-3 {tf_label} (clear true/false statements about the content, with is_true as boolean true/false)
- 1 {matching_label} (4-6 pairs of related concepts)
```

**After:**
```
Generate:
- 3-5 {mcq_label} questions (4 options each, exactly ONE correct answer)
- 2-3 {tf_label} (clear true/false statements about the content, with is_true as boolean true/false)
- 1 {matching_label} with:
  - "instruction": brief description of what to match (e.g., "Match terms with their definitions")
  - "pairs": 4-6 pairs of related concepts with "left" and "right" values
```

Also updated the IMPORTANT section to clarify that matching must have `instruction` field.

## Verification
- [x] Prompt now explicitly describes instruction field requirement
- [x] JSON schema requirement matches prompt description
- [x] No KeyError should occur when LLM follows updated prompt

## Result
Fix should resolve KeyError: 'instruction' crash during assessment generation.
