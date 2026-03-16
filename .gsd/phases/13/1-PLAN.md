---
phase: 13
plan: 1
wave: 1
---

# Plan 13.1: Assessment Grounding + Docling Serve Cache Clear

## Objective
Two independent, low-risk changes: (1) Remove raw `source_chunks` from the assessment prompt so assessments are grounded 100% in the **generated lesson text** — no possibility of testing material that wasn't taught (ADR-040). (2) Add a `clear_converters()` method to `DoclingServeClient` and call it after the remote conversion loop to prevent OOM on Docling Serve (ADR-043).

## Context
- .gsd/phases/13/RESEARCH.md (Task 13.1 + Task 13.4 findings)
- src/scorm_agents/assessment/agent.py (lines 141-157: source_chunks in prompt)
- src/scorm_agents/ingestion/docling_client.py (DoclingServeClient — no cache clear method)
- src/scorm_agents/ingestion/pipeline.py (lines 137-163: remote conversion loop)

## Tasks

<task type="auto">
  <name>Remove source_chunks from assessment prompt (ADR-040)</name>
  <files>src/scorm_agents/assessment/agent.py</files>
  <action>
    In `generate_lesson_assessment()` (lines 130-226):

    1. **System prompt** (line 141): Change:
       `"Create questions based ONLY on the provided lesson content and source material."`
       → `"Create questions based ONLY on the provided lesson content."`

    2. **Remove source_text construction** (lines 145-147): Delete these 3 lines entirely:
       ```python
       source_text = "\n\n".join(
           f"[Source {i+1}]: {chunk}" for i, chunk in enumerate(lesson_content.source_chunks)
       ) if lesson_content.source_chunks else "(No source chunks available)"
       ```

    3. **Remove Source Material block from user_prompt** (lines 156-157): Delete:
       ```python
       **Source Material**:
       {source_text}
       ```

    4. **Update docstring** (line 138): Change "Questions are grounded in lesson content and source chunks." → "Questions are grounded in lesson content."

    DO NOT remove the `source_chunks` field from `LessonContent` — it's still populated for audit/traceability.
  </action>
  <verify>
    grep -n "source_chunks\|Source Material\|source material" src/scorm_agents/assessment/agent.py
    # Should show 0 matches in the prompt area. Only the import of LessonContent (which has a source_chunks field) may appear.
  </verify>
  <done>Assessment prompt contains only lesson title + content[:8000]. No source_chunks or "Source Material" in assessment LLM context.</done>
</task>

<task type="auto">
  <name>Add Docling Serve cache clear after batch conversion (ADR-043)</name>
  <files>
    src/scorm_agents/ingestion/docling_client.py
    src/scorm_agents/ingestion/pipeline.py
  </files>
  <action>
    1. In `docling_client.py`, add a new method to `DoclingServeClient`:
       ```python
       async def clear_converters(self) -> None:
           """Clear Docling Serve converter cache to prevent OOM (ADR-043)."""
           try:
               resp = await self._client.get("/v1/clear/converters")
               resp.raise_for_status()
               logger.info("Docling Serve converter cache cleared")
           except Exception as exc:
               logger.warning("Failed to clear Docling Serve cache: %s", exc)
       ```
       Wrap in try/except — cache clear is non-critical; failure should not abort ingestion.

    2. In `ingestion/pipeline.py`, inside the `if use_remote:` block (line 137), after the for-loop ends (after line 163, still inside the `async with`), add:
       ```python
       # Clear GPU cache to prevent OOM (ADR-043)
       await client.clear_converters()
       ```
  </action>
  <verify>
    grep -n "clear_converters" src/scorm_agents/ingestion/docling_client.py src/scorm_agents/ingestion/pipeline.py
    # Should show the method definition in docling_client.py and the call in pipeline.py
  </verify>
  <done>`clear_converters()` method exists on DoclingServeClient. Pipeline calls it after remote batch conversion.</done>
</task>

## Success Criteria
- [ ] Assessment prompt does NOT contain source_chunks — only lesson content
- [ ] System prompt says "lesson content" not "lesson content and source material"
- [ ] `DoclingServeClient.clear_converters()` method exists with try/except
- [ ] `ingest_documents()` calls `client.clear_converters()` after remote conversion loop
