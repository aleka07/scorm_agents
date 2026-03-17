"""Course structure data model — dataclasses for the Architect Agent output."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml


@dataclass
class LearningObjective:
    """A single learning objective for a lesson."""

    text: str


@dataclass
class Lesson:
    """A lesson within a module."""

    title: str
    objectives: list[LearningObjective] = field(default_factory=list)
    description: str = ""
    source_doc_ids: list[str] = field(default_factory=list)
    relevant_headings: list[str] = field(default_factory=list)


@dataclass
class Module:
    """A module containing multiple lessons."""

    title: str
    lessons: list[Lesson] = field(default_factory=list)


@dataclass
class CourseStructure:
    """Complete course structure — modules → lessons → learning objectives.

    Produced by the Architect Agent or loaded from YAML config.
    """

    title: str
    description: str = ""
    modules: list[Module] = field(default_factory=list)

    # -- Serialization ---------------------------------------------------------

    def to_json(self) -> str:
        """Serialize to JSON string."""
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, data: str) -> CourseStructure:
        """Deserialize from a JSON string."""
        raw = json.loads(data)
        return cls._from_dict(raw)

    @classmethod
    def from_yaml(cls, path: Path) -> CourseStructure:
        """Load course structure from a YAML config file.

        Supports two formats:

        **Simple (SPEC format)**::

            title: "Course Title"
            mastery_score: 70
            lessons:
              - "Lesson 1 title"
              - "Lesson 2 title"

        **Full (with modules)**::

            title: "Course Title"
            description: "..."
            modules:
              - title: "Module 1"
                lessons:
                  - title: "Lesson 1"
                    objectives:
                      - text: "Objective 1"
        """
        with open(path) as f:
            raw = yaml.safe_load(f)

        # Simple format: flat list of lesson titles → single module
        if "lessons" in raw and isinstance(raw["lessons"], list):
            first = raw["lessons"][0] if raw["lessons"] else None
            if isinstance(first, str):
                lessons = [
                    Lesson(title=t) for t in raw["lessons"]
                ]
                return cls(
                    title=raw.get("title", "Untitled Course"),
                    description=raw.get("description", ""),
                    modules=[Module(title=raw.get("title", "Untitled"), lessons=lessons)],
                )

        return cls._from_dict(raw)

    # -- Internal helpers ------------------------------------------------------

    @classmethod
    def _from_dict(cls, raw: dict) -> CourseStructure:
        """Build a CourseStructure from a plain dict."""
        modules = []
        for m in raw.get("modules", []):
            lessons = []
            for l in m.get("lessons", []):
                objs = [
                    LearningObjective(text=o) if isinstance(o, str)
                    else LearningObjective(**o)
                    for o in l.get("objectives", [])
                ]
                lessons.append(
                    Lesson(
                        title=l.get("title", ""),
                        objectives=objs,
                        description=l.get("description", ""),
                        source_doc_ids=l.get("source_doc_ids", []),
                        relevant_headings=l.get("relevant_headings", []),
                    )
                )
            modules.append(Module(title=m.get("title", ""), lessons=lessons))

        return cls(
            title=raw.get("title", ""),
            description=raw.get("description", ""),
            modules=modules,
        )
