## graphify

This project has a graphify knowledge graph at graphify-out/.

Rules:
- Before answering architecture or codebase questions, read graphify-out/GRAPH_REPORT.md for god nodes and community structure
- If graphify-out/wiki/index.md exists, navigate it instead of reading raw files
- After modifying code files in this session, run `graphify update .` to keep the graph current (AST-only, no API cost)


Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.

# Repository Guidelines

## Project Structure & Module Organization
Core application code lives in `src/scorm_agents/`. Key areas are `architect/`, `writer/`, `assessment/`, `ingestion/`, `pipeline/`, `scorm/`, and `bot/`. Tests live in `tests/`, with focused subpackages such as `tests/scorm/`, `tests/pipeline/`, `tests/question_bank/`, and `tests/e2e/`. Runtime assets and deployment files live under `deploy/`, while historical process material has been moved to `archive/gsd/`.

## Build, Test, and Development Commands
Use `uv` for all local work.

- `uv sync` installs runtime dependencies.
- `uv sync --group dev` installs pytest tooling.
- `uv run pytest` runs the default test suite.
- `uv run pytest tests/test_scorm_packaging.py -v` runs the packaging smoke test.
- `uv run pytest tests/test_e2e_pipeline.py -v -m e2e` runs live end-to-end coverage.
- `uv run scorm-agents health` checks the configured vLLM services.
- `uv run scorm-agents create --docs ./docs --output ./output` runs the full generation pipeline.

## Coding Style & Naming Conventions
Target Python 3.12+ and keep full type annotations on public functions. Use 4-space indentation, `snake_case` for modules/functions/variables, `PascalCase` for classes, and uppercase module constants. Prefer explicit imports such as `from scorm_agents.bot.db import get_or_create_user`. Use double quotes for user-facing strings. Keep comments short and focused on why.

## Testing Guidelines
Pytest and `pytest-asyncio` are the test stack. Name files `test_*.py` and keep new tests near the feature area they cover. Mark tests requiring live infrastructure with `@pytest.mark.e2e` or `@pytest.mark.evaluation`. After boundary changes, verify the real import path, for example: `uv run python -c "from scorm_agents.bot.pipeline_runner import run_pipeline_job; print('OK')"`.

## Commit & Pull Request Guidelines
Recent history uses conventional, scoped subjects such as `docs(phase-08): ...` and `test(08-01): ...`. Follow that pattern: `<type>(<scope>): <imperative summary>`. PRs should describe user-visible impact, list validation steps, link the relevant issue or phase, and include screenshots only for UI or rendered-course changes.

## Configuration & Safety
Configuration comes from `.env` with `SCORM_` and `SCORM_TELEGRAM_` prefixes. Keep processing on-premise through the configured vLLM endpoints, and do not commit secrets, generated databases, or local output ZIPs.



Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

**These guidelines are working if:** fewer unnecessary changes in diffs, fewer rewrites due to overcomplication, and clarifying questions come before implementation rather than after mistakes.

---

## 5. Pipeline & State Threading Bugs (Project-Specific)

These patterns were discovered through debugging and must be checked proactively.

### 5.1 Prompt Heuristics vs. User Constraints

**Anti-pattern:** A system prompt contains a hardcoded heuristic ("aim for N-M items") that silently overrides an explicit user-provided constraint passed at runtime.

**Rule:** When a user constraint (e.g. `num_sections`, `max_tokens`, `target_count`) is injected into a prompt, scan the base prompt for any competing heuristic ranges. The LLM will silently prefer the heuristic. **Remove or narrow the heuristic, and make the constraint emphatic** ("EXACTLY N — hard requirement, no exceptions").

**How to detect quickly:** Search the system prompt string for numeric ranges (`N-M`, `up to N`, `at least N`) ands ask: "does the user's constraint contradict any of these?" If yes, the constraint loses.

---

### 5.2 Context Field Threading in Multi-Stage Pipelines

**Anti-pattern:** A field (e.g. `course_title`, `language`, `user_id`) is present at the top-level state but is not explicitly threaded into sub-graph states or `Send()` payloads. A wrong field is silently substituted (e.g. `module_title` used as `course_title`).

**Rule:** For every `Send()` call and every sub-graph `State` TypedDict:
1. List all fields the downstream node needs.
2. Verify each field is explicitly populated — never rely on implicit inheritance.
3. If a field is missing from the TypedDict, add it **and** populate it at every call site before testing.

**How to detect quickly:** Grep for the field name in the `Send()` payload dict. If it's absent or points to a different variable, it's a threading bug.

---

### 5.3 Silent Fallbacks That Mask Empty Output

**Anti-pattern:** A pipeline step returns a valid-looking empty/minimal result instead of raising an error when it has no data. Downstream steps silently produce empty content (empty modules, blank pages, zero questions).

**Rule:** When a step has no data to return (no chunks retrieved, no questions generated, no content found), it must:
- Log a **WARNING** with enough context to diagnose (which lesson, which doc_ids, which query).
- Return an empty result only if downstream can meaningfully handle it.
- Never silently substitute a placeholder like `"*No content found*"` without a warning log.

---

### 5.4 Config Reset on Re-Entry

**Anti-pattern:** An initialization handler unconditionally writes defaults to DB on every invocation, overwriting a user's explicitly saved configuration.

**Rule:** Before writing any default config: check if a record already exists. Only insert defaults if no record is present (`INSERT OR IGNORE` in SQL, or read-then-write in application code). Never use `UPSERT` with hardcoded defaults for user-controlled settings.

---

### 5.5 External Service Client Hardcoding Internal IDs

**Anti-pattern:** An external service client (HTTP, gRPC, etc.) that returns processed objects computes their IDs internally (e.g. `doc_id = Path(filename).stem`) instead of accepting the caller-provided ID. The caller uses a different ID strategy (e.g. `path_hash`) for storage and retrieval — creating a silent mismatch where stored objects are never found at query time.

**Rule:** Any client that creates or maps objects from an external service must accept the canonical ID from the caller, not derive it from the filename or response payload. The caller owns the ID strategy; the client just propagates it.

**How to detect quickly:** Search the client's response-parsing method for `Path(...).stem`, `os.path.splitext`, or any local ID derivation. If found, it must accept an explicit `id` parameter from the caller instead.

---

### 5.6 Metadata Filter Returns Zero Results — No Fallback

**Anti-pattern:** A vector store query applies a metadata filter (e.g. `where: {doc_id: ...}`) to narrow results. When the filter matches nothing (ID mismatch, stale data, wrong strategy), the function returns `[]` immediately — silently producing "No content found" downstream, with no indication that the filter itself was the problem.

**Rule:** When a metadata-filtered query returns 0 results, retry the query **without the filter** and log a WARNING with the original filter value. Never let a zero-result filtered query and a zero-result unfiltered query be indistinguishable — the warning makes the mismatch visible in logs.

**How to detect quickly:** Grep for `where=where` in retrieval functions. Check: is there a branch handling `len(results) == 0 and where is not None`? If not, the fallback is missing.

---

## 6. How to Debug These Bugs Faster

When a pipeline produces wrong quantity or empty output, check in this order:

0. **Verify ID consistency across pipeline stages** — grep all places where objects are stored (e.g. `store.add_chunks`) and all places where they are queried (e.g. `where` filter). The ID used at storage must be produced by the exact same strategy as the ID used at query time. Any external service client that constructs IDs internally is a likely culprit.

1. **Check the system prompt** for hardcoded numeric constraints that conflict with runtime parameters.
2. **Grep `Send()` payload** for fields used by downstream nodes — verify none are aliased to wrong variables.
3. **Check TypedDict definitions** — if a field is missing from a state schema, it was never threaded through.
4. **Check initialization handlers** for unconditional default writes that could reset user config.
5. **Check for silent empty returns** — search for `return []`, `return ""`, `content = ""` patterns near retrieval or generation calls.
6. **Check metadata filters** — when a `where` filter is applied but results are empty, verify the ID used in the filter was produced by the same strategy as at index time. Add a fallback retry without the filter if a mismatch is plausible.

> This file is updated after each debugging session. See `/update-agents-md` workflow for the update process.

## graphify

This project has a graphify knowledge graph at graphify-out/.

Rules:
- Before answering architecture or codebase questions, read graphify-out/GRAPH_REPORT.md for god nodes and community structure
- If graphify-out/wiki/index.md exists, navigate it instead of reading raw files
- After modifying code files in this session, run `graphify update .` to keep the graph current (AST-only, no API cost)
