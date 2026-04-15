# Plan 4.1 Summary: Schema + Architect Prompt

## What Was Done
1. Added `relevant_headings: list[str] = field(default_factory=list)` to `Lesson` dataclass in `schema.py`
2. Updated `_from_dict()` to parse `relevant_headings` with `[]` default (backward compatible)
3. Updated `SYSTEM_PROMPT` JSON example to include `relevant_headings` field
4. Added explanatory text about `relevant_headings` after `source_doc_ids` explanation

## Files Changed
- `src/scorm_agents/architect/schema.py` — 2 additions
- `src/scorm_agents/architect/agent.py` — JSON example + explanation text

## Verification
- `Lesson(title='X').relevant_headings == []` ✅
- `SYSTEM_PROMPT` contains `relevant_headings` ✅
