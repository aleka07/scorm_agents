---
phase: 1
plan: 1
wave: 1
---

# Plan 1.1: Heading Prepend + Chunk Size Fix

## Objective
Fix the two ingestion-side defects that cause ~80% of retrieval precision loss:
1. Remote path (`docling_client.py`) skips heading prepend — chunks go into ChromaDB without structural context
2. `chunk_max_tokens=2048` produces chunks too large for precise embedding retrieval (proven to work at 512)

## Context
- .gsd/SPEC.md
- .gsd/phases/1/RESEARCH.md
- src/scorm_agents/ingestion/docling_client.py
- src/scorm_agents/ingestion/chunker.py
- src/scorm_agents/config.py

## Tasks

<task type="auto">
  <name>Prepend headings in remote path (_fetch_result)</name>
  <files>src/scorm_agents/ingestion/docling_client.py</files>
  <action>
    In `DoclingServeClient._fetch_result()`, around line 175, the chunk text is `item.get("text", "")`.
    Change it to prepend headings BEFORE storing in DocumentChunk, matching the local path's `contextualize()` behavior:

    ```python
    headings = item.get("headings") or []
    raw_text = item.get("text", "")
    # Prepend heading hierarchy to match local chunker's contextualize() output
    if headings:
        prefix = " > ".join(headings)
        text = f"{prefix}\n\n{raw_text}"
    else:
        text = raw_text
    ```

    The `DocumentChunk` should receive this prepended `text`, and `headings=headings` stays as-is.

    - Do NOT change the local path (`chunker.py`) — it already uses `contextualize()`
    - Do NOT change the `headings` field — it should still store the raw headings list for metadata
    - The format MUST be `" > ".join(headings)` + `"\n\n"` + text — matching Docling's `contextualize()` output
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.docling_client import DoclingServeClient; print('import OK')"</verify>
  <done>_fetch_result() prepends headings to chunk text using " > " separator, matching local path behavior</done>
</task>

<task type="auto">
  <name>Reduce chunk_max_tokens from 2048 to 512</name>
  <files>src/scorm_agents/config.py, src/scorm_agents/ingestion/chunker.py</files>
  <action>
    1. In `config.py` line 43: change `chunk_max_tokens: int = 2048` → `chunk_max_tokens: int = 512`
    2. In `chunker.py` line 23: change `max_tokens: int = 1024` → `max_tokens: int = 512`
       (This is the function's default parameter — the pipeline always passes the config value, but the default should match for parity)

    - Do NOT add any new config fields
    - The SCORM_CHUNK_MAX_TOKENS env var override continues to work because we're only changing the default
  </action>
  <verify>uv run python -c "from scorm_agents.config import get_settings; s = get_settings(); assert s.chunk_max_tokens == 512, f'Expected 512, got {s.chunk_max_tokens}'; print('chunk_max_tokens OK:', s.chunk_max_tokens)"</verify>
  <done>config.py defaults to 512; chunker.py function default matches at 512</done>
</task>

## Success Criteria
- [ ] `_fetch_result()` prepends headings in `" > "` format before storing in DocumentChunk
- [ ] `config.py:chunk_max_tokens` defaults to `512`
- [ ] `chunker.py:chunk_document()` default `max_tokens` parameter is `512`
- [ ] Both import checks pass without error
