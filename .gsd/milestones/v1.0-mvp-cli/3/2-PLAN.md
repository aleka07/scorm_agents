---
phase: 3
plan: 2
wave: 1
---

# Plan 3.2: Architect Agent (LangGraph ReAct)

## Objective
Build the core Architect Agent using LangGraph's `create_react_agent`. This agent explores ingested documents via the tools from Plan 3.1, then generates a course structure (modules → lessons → learning objectives).

## Context
- .gsd/SPEC.md (REQ-09, REQ-10, REQ-11)
- .gsd/phases/3/RESEARCH.md (LangGraph patterns)
- src/scorm_agents/architect/tools.py (retrieval tools from Plan 3.1)
- src/scorm_agents/architect/schema.py (CourseStructure from Plan 3.1)
- src/scorm_agents/clients/llm.py (`create_llm()`)
- src/scorm_agents/config.py (`Settings`)

## Tasks

<task type="auto">
  <name>Architect Agent core</name>
  <files>src/scorm_agents/architect/agent.py</files>
  <action>
    Create `agent.py` with the Architect Agent:

    ```python
    async def run_architect(
        settings: Settings,
        on_message: Callable[[str], None] | None = None,
    ) -> CourseStructure:
    ```

    Implementation:
    1. Create LLM via `create_llm(settings)` — no thinking mode needed for this agent
    2. Create tools via `create_architect_tools(settings)`
    3. Build agent via `create_react_agent(model=llm, tools=tools, prompt=SYSTEM_PROMPT)`
    4. Invoke agent with a user message asking it to explore the documents and propose a course structure
    5. Parse the agent's final response into `CourseStructure`

    **SYSTEM_PROMPT** — Must instruct the agent to:
    - First call `list_documents()` to see what's available
    - Then call `get_document_summary()` and `get_document_toc()` for each document
    - Use `search_documents()` for specific topics if needed
    - Design a course structure with modules, lessons, and learning objectives
    - Output the structure as JSON matching `CourseStructure` schema
    - Write in the SAME LANGUAGE as the source documents

    **Output parsing**:
    - Extract JSON from the agent's final message (look for ```json block or raw JSON)
    - Parse into `CourseStructure.from_json()`
    - If parsing fails, raise descriptive error

    **on_message callback**: Called with each intermediate agent message/tool call for CLI progress display

    WHY `create_react_agent` instead of custom graph: SPEC says "ReAct agent", prebuilt handles tool loop automatically, simpler code.
    WHY not `with_structured_output`: ReAct agent needs to reason through tools first before outputting structure. Structured output at the end doesn't play well with tool-calling loop. Parse JSON from final message instead.
  </action>
  <verify>python -c "from scorm_agents.architect.agent import run_architect; print('OK')"</verify>
  <done>Agent function importable; system prompt includes all tool usage instructions; output parsed to CourseStructure</done>
</task>

<task type="auto">
  <name>Update architect package exports</name>
  <files>src/scorm_agents/architect/__init__.py</files>
  <action>
    Update `__init__.py` to export:
    - `CourseStructure`, `Module`, `Lesson`, `LearningObjective` from schema
    - `create_architect_tools` from tools
    - `run_architect` from agent
  </action>
  <verify>python -c "from scorm_agents.architect import run_architect, CourseStructure; print('OK')"</verify>
  <done>All public API importable from package</done>
</task>

## Success Criteria
- [ ] `run_architect()` creates a ReAct agent with all 4 tools
- [ ] System prompt guides the agent through document exploration workflow
- [ ] Agent output is parsed into `CourseStructure`
- [ ] `on_message` callback receives agent progress updates
