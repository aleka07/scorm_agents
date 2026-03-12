---
phase: 4-hotfix
plan: 2
wave: 1
---

# Plan 4h.2: Increase Reranker top-K and Wire Settings

## Objective
Make the writer agent use the configurable `reranker_top_n` from settings (currently
hardcoded as `top_n=10`) and increase the default to 20. With fat chunks (~1024 tokens each),
20 chunks = ~20K tokens of context — well within Qwen 122B's 131K window but rich enough
to generate dense educational content with real code examples and detailed explanations.

## Context
- `src/scorm_agents/writer/agent.py` — Writer agent with `_retrieve_and_rerank()` (hardcoded `top_n=10`)
- `src/scorm_agents/config.py` — `reranker_top_n: int = 10` (already exists but unused by writer)

## Tasks

<task type="auto">
  <name>Wire reranker_top_n from settings and increase default to 20</name>
  <files>src/scorm_agents/writer/agent.py, src/scorm_agents/config.py</files>
  <action>
    1. In `config.py`: Change `reranker_top_n: int = 10` → `reranker_top_n: int = 20`

    2. In `writer/agent.py`, function `_retrieve_and_rerank()`:
       - Add `settings` is already a parameter — use `settings.reranker_top_n` instead of
         the hardcoded `top_n=10` in the `reranker.rerank()` call (line ~115)
       - This is a one-line change: `top_n=10` → `top_n=settings.reranker_top_n`

    3. Verify the setting is overridable via `SCORM_RERANKER_TOP_N` env var.
  </action>
  <verify>
    ```bash
    cd /home/gx10-5/projects/scorm_agents
    uv run python -c "
from scorm_agents.config import Settings
s = Settings()
print(f'reranker_top_n = {s.reranker_top_n}')
assert s.reranker_top_n == 20, f'Expected 20, got {s.reranker_top_n}'
print('✅ Default is 20')
"
    ```
  </verify>
  <done>
    - `reranker_top_n` default is 20 in `config.py`
    - `_retrieve_and_rerank()` uses `settings.reranker_top_n` instead of hardcoded `10`
    - Overridable via `SCORM_RERANKER_TOP_N` environment variable
  </done>
</task>

<task type="checkpoint:human-verify">
  <name>E2E validation: run pipeline and compare lesson quality</name>
  <files>output/ (generated SCORM ZIP)</files>
  <action>
    Run the full pipeline on the same `docs/` folder that was used before and compare the
    generated lesson content quality:
    1. `uv run scorm-agents create --docs ./docs/ --output ./output_hotfix/ --langfuse`
    2. Open the generated HTML lessons and verify:
       - Content is dense and specific (not abstract/generic)
       - Code examples from source documents are present
       - Sections are well-structured with concrete explanations
    3. Check Langfuse traces to see the sources passed to the writer LLM — they should
       be 20 fat chunks, not 10 tiny ones
  </action>
  <verify>User reviews the generated lesson HTML and confirms content quality is improved.</verify>
  <done>
    - Generated lessons contain specific code examples and detailed explanations
    - User confirms quality improvement over previous run
    - Langfuse trace shows 20 meaningful source chunks in writer prompt
  </done>
</task>

## Success Criteria
- [ ] Writer agent uses configurable `reranker_top_n` (default 20) from settings
- [ ] Generated lesson content is noticeably richer with code examples and specific details
- [ ] Langfuse traces show fat, contextualized source chunks in the writer prompt
