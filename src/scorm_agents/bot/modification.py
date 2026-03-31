"""LLM-powered structure modification agent."""

from __future__ import annotations

import json
import re
from typing import Callable

from scorm_agents.architect.schema import CourseStructure
from scorm_agents.clients.llm import create_llm
from scorm_agents.config import Settings

MODIFICATION_PROMPT = """\
You are a Course Structure Modifier. Apply user modification requests to an existing course structure.

## Input Structure (JSON)
{current_structure}

## User Request
{modification_request}

## Rules
1. Return COMPLETE modified structure as valid JSON
2. Do NOT omit any modules or lessons not explicitly removed
3. Add new items in logical positions (after referenced items)
4. Renumber modules sequentially after any insertions/removals
5. For renames, preserve all lessons and objectives
6. Maximum 3 modules, 8 lessons per module (unless user explicitly requests more)

## Output Format
Return ONLY a JSON code block:

```json
{{
  "title": "...",
  "description": "...",
  "modules": [...]
}}
```

No additional commentary.
"""


async def modify_structure(
    settings: Settings,
    current_structure: CourseStructure,
    modification_request: str,
    on_message: Callable[[str], None] | None = None,
) -> CourseStructure:
    """Apply natural language modification request to course structure.

    Uses an LLM to interpret the user's modification request and apply it
    to the existing course structure. The LLM understands natural language
    instructions like "Add a module on emergency procedures" or "Remove section 2".

    Args:
        settings: Application settings with LLM configuration.
        current_structure: The existing course structure to modify.
        modification_request: Natural language description of changes to make.
        on_message: Optional callback for progress updates.

    Returns:
        Modified CourseStructure reflecting the requested changes.

    Raises:
        ValueError: If the LLM response cannot be parsed into a valid structure.
    """
    llm = create_llm(settings)

    prompt = MODIFICATION_PROMPT.format(
        current_structure=current_structure.to_json(),
        modification_request=modification_request,
    )

    if on_message:
        on_message("🤖 Processing modification request...")

    response = await llm.ainvoke(prompt)
    response_text = response.content if hasattr(response, "content") else str(response)

    # Parse JSON from response (reuse architect/agent.py pattern)
    match = re.search(r"```json\s*\n(.*?)\n\s*```", response_text, re.DOTALL)
    if match:
        json_str = match.group(1)
    else:
        match = re.search(r"\{[\s\S]*\}", response_text)
        if match:
            json_str = match.group(0)
        else:
            raise ValueError("Could not find JSON in modification response")

    # Validate and return
    try:
        return CourseStructure.from_json(json_str)
    except (json.JSONDecodeError, KeyError) as e:
        raise ValueError(f"Failed to parse modified structure: {e}")
