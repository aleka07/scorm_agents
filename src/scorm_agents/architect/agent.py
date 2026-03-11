"""Architect Agent — LangGraph ReAct agent for interactive course design."""

from __future__ import annotations

import json
import re
from typing import Callable

from langchain_core.messages import HumanMessage
from langgraph.prebuilt import create_react_agent

from scorm_agents.architect.schema import CourseStructure
from scorm_agents.architect.tools import create_architect_tools
from scorm_agents.clients.llm import create_llm
from scorm_agents.config import Settings

SYSTEM_PROMPT = """\
You are a Course Architect. Your job is to explore a collection of ingested \
documents and design a structured course based on their content.

## Workflow

1. Call `list_documents()` to see all available documents.
2. For EACH document, call `get_document_summary(doc_id)` and \
`get_document_toc(doc_id)` to understand its content and structure.
3. If you need more detail on specific topics, use `search_documents(query)`.
4. Based on your analysis, design a course structure with:
   - A descriptive course **title**
   - A brief course **description**
   - Logical **modules** (topic groups)
   - **Lessons** within each module (concrete learning units)
   - **Learning objectives** for each lesson (what the learner will know/do)

## Rules

- Structure the course logically — from fundamental to advanced topics.
- Each lesson should cover a focused, self-contained topic.
- Learning objectives must be specific and measurable (use action verbs).
- Write ALL text in the SAME LANGUAGE as the source documents.
- Aim for 3-8 lessons per module, 2-5 modules total (adjust to content).
- Base everything on the actual document content — do not invent topics.

## Output

After your analysis, output the course structure as a JSON code block:

```json
{
  "title": "Course Title",
  "description": "Brief course description",
  "modules": [
    {
      "title": "Module 1 Title",
      "lessons": [
        {
          "title": "Lesson Title",
          "description": "Brief lesson description",
          "objectives": [
            {"text": "Learner will be able to ..."}
          ]
        }
      ]
    }
  ]
}
```

Output ONLY the JSON block as your final answer — no additional commentary.
"""


async def run_architect(
    settings: Settings,
    on_message: Callable[[str], None] | None = None,
    doc_ids: list[str] | None = None,
    callbacks: list | None = None,
) -> CourseStructure:
    """Run the Architect Agent to explore documents and propose a course structure.

    Args:
        settings: Application settings.
        on_message: Optional callback for progress updates (called with each
            intermediate agent message for CLI display).
        doc_ids: Optional list of doc_ids to scope tools to.

    Returns:
        Proposed CourseStructure.

    Raises:
        ValueError: If the agent output cannot be parsed into a CourseStructure.
    """
    llm = create_llm(settings, callbacks=callbacks)
    tools = create_architect_tools(settings, doc_ids=doc_ids)

    agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=SYSTEM_PROMPT,
    )

    config = {"callbacks": callbacks} if callbacks else {}
    result = await agent.ainvoke(
        {"messages": [HumanMessage(content="Explore the documents and design a course structure.")]},
        config=config,
    )

    # Extract messages and call on_message for progress
    messages = result.get("messages", [])
    for msg in messages:
        if on_message and hasattr(msg, "content") and msg.content:
            # Show tool calls and intermediate reasoning
            role = getattr(msg, "type", "unknown")
            if role == "ai" and hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    on_message(f"🔧 Calling {tc['name']}({_summarize_args(tc.get('args', {}))})")
            elif role == "tool":
                preview = str(msg.content)[:200]
                on_message(f"  ↳ {preview}...")

    # Parse the final AI message for JSON
    final_message = messages[-1].content if messages else ""
    return _parse_course_structure(final_message)


def _parse_course_structure(text: str) -> CourseStructure:
    """Extract and parse CourseStructure JSON from agent output.

    Looks for a ```json code block first, then tries raw JSON parsing.
    """
    # Try to find ```json ... ``` block
    match = re.search(r"```json\s*\n(.*?)\n\s*```", text, re.DOTALL)
    if match:
        json_str = match.group(1)
    else:
        # Try to find raw JSON object
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            json_str = match.group(0)
        else:
            raise ValueError(
                f"Could not find JSON in agent output. "
                f"Last 500 chars: {text[-500:]}"
            )

    try:
        return CourseStructure.from_json(json_str)
    except (json.JSONDecodeError, KeyError) as e:
        raise ValueError(f"Failed to parse course structure JSON: {e}") from e


def _summarize_args(args: dict) -> str:
    """Create a short summary of tool call arguments for display."""
    parts = []
    for k, v in args.items():
        s = str(v)
        if len(s) > 40:
            s = s[:40] + "…"
        parts.append(f"{k}={s!r}")
    return ", ".join(parts)
