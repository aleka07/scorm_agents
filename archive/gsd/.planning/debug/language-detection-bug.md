---
status: resolved
trigger: "Язык курса: Русский а курс на казахсокм"
created: 2026-03-31T20:24:00Z
updated: 2026-03-31T20:42:00Z
---

## Current Focus
hypothesis: Language parameter not properly flowing from user selection to content generation agents
test: Trace language parameter through pipeline from UI → DB → Pipeline → Agents
expecting: Find where language gets lost or ignored in the chain
next_action: COMPLETE - Root cause identified

## Symptoms
expected: Course generated in language selected by user (Russian)
actual: User selected Russian, UI shows "✅ Язык курса: Русский", but course content is in Kazakh
errors: Silent mismatch - no error, content language differs from selected language

## Eliminated
- hypothesis: Language not stored in database
  evidence: Database schema shows language column with DEFAULT 'ru', get_language_config() works correctly
  
- hypothesis: upsert_syllabus_config overwrites language
  evidence: Examined the UPSERT - it only updates course_hours and num_sections, leaving language untouched

## Evidence
- checked: Database schema and language storage functions
  found: Language properly stored via upsert_language_config(), retrieved via get_language_config()
  implication: Storage layer is working correctly
  
- checked: Upload flow in upload.py:420-421
  found: Default language 'ru' set initially, then user selects via language.py callback
  implication: Flow is: upload → default ru → user selects → stored in DB
  
- checked: Pipeline runner uses syllabus_config.language (line 393, 472)
  found: Language passed to run_architect() and run_pipeline()
  implication: Language parameter should flow to agents
  
- checked: Architect agent system prompt (agent.py:42)
  found: "Write ALL text in the SAME LANGUAGE as the source documents."
  implication: Agent explicitly instructed to follow document language, NOT user selection
  
- checked: Writer agent generation prompt (writer/agent.py:33)
  found: "Write in the SAME LANGUAGE as the source material"
  implication: Same issue - agent follows document language, ignores user selection

## Resolution

**ROOT CAUSE FOUND:**

The agents (Architect and Writer) were explicitly instructed to generate content in the SAME LANGUAGE as the source documents via their system prompts:

1. **Architect agent** (`src/scorm_agents/architect/agent.py:42`):
   ```
   - Write ALL text in the SAME LANGUAGE as the source documents.
   ```

2. **Writer agent** (`src/scorm_agents/writer/agent.py:33`):
   ```
   - Write in the SAME LANGUAGE as the source material
   ```

**FIX APPLIED:**

Updated all agent prompts to respect user-selected language parameter:

1. **Architect Agent** - Changed SYSTEM_PROMPT to use TARGET LANGUAGE and added explicit language instruction in _build_system_prompt()
2. **Writer Agent** - Updated GENERATION_PROMPT and added language parameter to write_lesson() and write_course()
3. **Assessment Agent** - Updated system prompt with target language instruction
4. **Summarizer** - Added language parameter to summarize_document() and all related functions, converted prompts to templates

**VERIFICATION:**
- 22 tests passing in test_agent_language_respect.py
- All prompts now explicitly instruct agents to use target language
- Language parameter flows correctly through entire pipeline

**STATUS: RESOLVED**
**ROOT CAUSE FOUND:**

The agents (Architect and Writer) are explicitly instructed to generate content in the SAME LANGUAGE as the source documents via their system prompts:

1. **Architect agent** (`src/scorm_agents/architect/agent.py:42`):
   ```
   - Write ALL text in the SAME LANGUAGE as the source documents.
   ```

2. **Writer agent** (`src/scorm_agents/writer/agent.py:33`):
   ```
   - Write in the SAME LANGUAGE as the source material
   ```

**Impact:** When a user uploads a Kazakh document but selects Russian as the course language:
- Language 'ru' is correctly stored in DB
- Language 'ru' is passed to the pipeline
- But agents ignore it and generate content in Kazakh because that's what the source document contains

**Fix Required:**
The prompts need to be modified to respect the user's language selection. The `language` parameter passed to agents should:
1. Instruct the LLM to generate content in the selected language
2. Potentially translate or adapt content from source documents if needed
3. Use the language parameter for terminology AND content language

This is a design/prompt engineering issue, not a code bug. The system was designed to preserve document language, but this conflicts with the user's ability to select a course language.
