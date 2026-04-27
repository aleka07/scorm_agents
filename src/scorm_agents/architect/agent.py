"""Architect Agent — LangGraph ReAct agent for interactive course design."""

from __future__ import annotations

import json
import re
from typing import Callable

from langchain_core.messages import HumanMessage
from langgraph.errors import GraphRecursionError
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
3. Use `get_chapter_text(doc_id, chapter_title)` to read chapters that are \
important for course design. This is especially useful for documents with \
few chapters or when you need to understand the full scope of a topic.
4. Use `search_documents(query)` to find specific information across documents \
or to compare how different documents cover the same topic.
5. Based on your analysis, design a course structure with:
   - A descriptive course **title**
   - A brief course **description**
   - Logical **modules** (topic groups)
   - **Lessons** within each module (concrete learning units)
   - **Learning objectives** for each lesson (what the learner will know/do)

## Rules

- Structure the course logically — from fundamental to advanced topics.
- Each lesson should cover a focused, self-contained topic.
- Learning objectives must be specific and measurable (use action verbs).
- Write ALL text in the TARGET LANGUAGE specified by the user (ru for Russian, kk for Kazakh).
- If source documents are in a different language, TRANSLATE and ADAPT the content to the target language.
- Use proper terminology from the terminology glossary for the target language.
- Aim for 3-8 lessons per module. The number of modules is determined by the content scope and any user constraints below.
- Base everything on the actual document content — do not invent topics.
- Use a mix of `get_chapter_text()` and `search_documents()` to understand the material thoroughly.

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
          ],
          "source_doc_ids": ["doc-stem-1"],
          "relevant_headings": ["Chapter 3: Topic Name", "3.2 Subtopic"]
        }
      ]
    }
  ]
}
```

For each lesson, optionally include `source_doc_ids` — a list of document IDs \
(stem names from `list_documents()`) indicating which document(s) this lesson \
draws from. If a lesson uses all documents, use an empty array `[]`.

For each lesson, optionally include `relevant_headings` — a list of heading titles \
from the document TOC that are most relevant to this lesson's topic. These help the \
Writer Agent focus its search on the right sections. Use headings exactly as they \
appear in `get_document_toc()` output. If unsure, use an empty array `[]`.

Output ONLY the JSON block as your final answer — no additional commentary.
"""


def build_system_prompt(
    goals: list[str] | None = None,
    *,
    course_hours: float | None = None,
    num_sections: int | None = None,
) -> str:
    """Build the architect system prompt, optionally augmented with learning goals.

    Args:
        goals: Optional list of user-defined learning goals.
        course_hours: Optional target duration in hours.
        num_sections: Optional target number of modules/sections.

    Returns:
        The system prompt string (SYSTEM_PROMPT unchanged when no goals/constraints).
    """
    prompt = SYSTEM_PROMPT

    if goals:
        numbered = "\n".join(f"{i}. {g}" for i, g in enumerate(goals, 1))
        prompt += (
            "\n\n## User-Defined Learning Goals\n\n"
            "The user has specified the following learning goals for this course.\n"
            "You MUST prioritise these topics when structuring the course:\n\n"
            f"{numbered}\n\n"
            "Focus modules and lessons on content that directly addresses these goals.\n"
            "Filter out document content that is not relevant to these objectives."
        )

    if course_hours is not None or num_sections is not None:
        lines = ["\n\n## Course Constraints\n"]
        lines.append(
            "The user has specified the following constraints for this course:"
        )
        if course_hours is not None:
            lines.append(f"- Target course duration: {course_hours:g} hours")
        if num_sections is not None:
            lines.append(f"- Number of modules/sections: {num_sections}")
        lines.append("")
        if num_sections is not None:
            lines.append(
                f"You MUST structure the course to have EXACTLY {num_sections} modules. "
                f"This is a hard requirement — do not create more or fewer modules. "
                f"Every module must be a separate, meaningful topic group."
            )
        if course_hours is not None:
            lines.append(
                f"Distribute lessons across modules so the total course duration "
                f"is approximately {course_hours:g} hours."
            )
            lines.append(
                "Assume each lesson takes approximately 10-15 minutes of study time."
            )
        prompt += "\n".join(lines)

    return prompt


def _build_system_prompt(
    goals: list[str] | None = None,
    *,
    course_hours: float | None = None,
    num_sections: int | None = None,
    language: str = "en",
    guidance: str | None = None,
) -> str:
    """Build localized system prompt with terminology substitution.

    Args:
        goals: Optional list of user-defined learning goals.
        course_hours: Optional target duration in hours.
        num_sections: Optional target number of modules/sections.
        language: Language code for terminology ('en', 'ru', or 'kk').
        guidance: Optional user guidance for course structure.

    Returns:
        The localized system prompt string.
    """
    from scorm_agents.translations import get_language_name, get_text

    # Get terminology
    objectives_heading = get_text("terminology.learning_objectives", lang=language)
    learner_term = get_text("terminology.learner", lang=language)
    learner_able = get_text("terminology.learner_will_be_able", lang=language)
    module_term = get_text("terminology.module", lang=language)
    lesson_term = get_text("terminology.lesson", lang=language)

    # Build base prompt with goals/constraints using existing function
    prompt = build_system_prompt(
        goals, course_hours=course_hours, num_sections=num_sections
    )

    # Substitute terminology into the prompt
    prompt = prompt.replace(
        "Learning objectives for each lesson (what the learner will know/do)",
        f"{objectives_heading} for each {lesson_term} (what the {learner_term} will know/do)",
    )
    prompt = prompt.replace("Learner will be able to", learner_able)

    # Add guidance section if provided
    if guidance:
        prompt += (
            "\n\n## User Structure Guidance\n\n"
            "The user has provided the following structure guidance:\n"
            f"{guidance}\n\n"
            "Use this as a seed/recommendation, but adapt and improve based on document content. "
            "You are NOT required to follow this exactly — focus on creating the best educational structure."
        )

    # Add target language instruction
    lang_name = get_language_name(language)
    prompt += (
        f"\n\n## Target Language\n\n"
        f"CRITICAL: You MUST write ALL course content in **{language}** language ({lang_name}).\n"
        f"Every title, description, objective, and any other text MUST be in {lang_name}.\n"
        f"Not a single word in any other language is acceptable.\n"
        f"If source documents are in a different language, translate and adapt the content.\n"
        f"Use culturally-appropriate terminology and avoid anglicisms.\n"
        f"This is a zero-tolerance requirement — 100% of your output must be in {lang_name}."
    )

    return prompt


async def run_architect(
    settings: Settings,
    on_message: Callable[[str], None] | None = None,
    doc_ids: list[str] | None = None,
    callbacks: list | None = None,
    goals: list[str] | None = None,
    course_hours: float | None = None,
    num_sections: int | None = None,
    language: str = "en",
    guidance: str | None = None,
) -> CourseStructure:
    """Run the Architect Agent to explore documents and propose a course structure.

    Args:
        settings: Application settings.
        on_message: Optional callback for progress updates (called with each
            intermediate agent message for CLI display).
        doc_ids: Optional list of doc_ids to scope tools to.
        callbacks: Optional LangChain callbacks (e.g. Langfuse handler).
        goals: Optional user-defined learning goals to inject into the prompt.
        course_hours: Optional target duration in hours.
        num_sections: Optional target number of modules/sections.
        language: Language code for terminology substitution.
        guidance: Optional user guidance for course structure.

    Returns:
        Proposed CourseStructure.

    Raises:
        ValueError: If the agent output cannot be parsed into a CourseStructure.
    """
    llm = create_llm(settings, callbacks=callbacks)
    tools = create_architect_tools(settings, doc_ids=doc_ids)

    localized_prompt = _build_system_prompt(
        goals,
        course_hours=course_hours,
        num_sections=num_sections,
        language=language,
        guidance=guidance,
    )

    agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=localized_prompt,
    )

    # Build the human message — mention goals if provided
    if goals:
        human_content = f"Explore the documents and design a course structure focused on: {', '.join(goals)}"
    else:
        human_content = "Explore the documents and design a course structure."

    config = (
        {"callbacks": callbacks, "recursion_limit": settings.architect_recursion_limit}
        if callbacks
        else {"recursion_limit": settings.architect_recursion_limit}
    )
    try:
        result = await agent.ainvoke(
            {"messages": [HumanMessage(content=human_content)]},
            config=config,
        )
    except GraphRecursionError as e:
        raise ValueError(
            f"Architect exceeded iteration limit "
            f"({settings.architect_recursion_limit} steps). "
            f"The agent may be reading documents exhaustively. "
            f"Consider increasing architect_recursion_limit or "
            f"reviewing the agent's search strategy."
        ) from e

    # Extract messages and call on_message for progress
    messages = result.get("messages", [])
    for msg in messages:
        if on_message and hasattr(msg, "content") and msg.content:
            # Show tool calls and intermediate reasoning
            role = getattr(msg, "type", "unknown")
            if role == "ai" and hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    on_message(
                        f"🔧 Calling {tc['name']}({_summarize_args(tc.get('args', {}))})"
                    )
            elif role == "tool":
                preview = str(msg.content)[:200]
                on_message(f"  ↳ {preview}...")

    # Parse the final AI message for JSON
    final_message = messages[-1].content if messages else ""
    return _parse_course_structure(final_message)


def _sanitize_json(raw: str) -> str:
    """Fix common LLM JSON issues: trailing commas, comments, etc."""
    # Remove single-line comments (// ...)
    s = re.sub(r"//[^\n]*", "", raw)
    # Remove trailing commas before } or ]
    s = re.sub(r",\s*([}\]])", r"\1", s)
    return s


def _parse_course_structure(text: str) -> CourseStructure:
    """Extract and parse CourseStructure JSON from agent output.

    Looks for a ```json code block first, then tries raw JSON parsing.
    Sanitizes common LLM JSON quirks (trailing commas, comments).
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
                f"Could not find JSON in agent output. Last 500 chars: {text[-500:]}"
            )

    # Sanitize before parsing
    json_str = _sanitize_json(json_str)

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
