"""Pipeline package — LangGraph orchestration with module sub-graph support.

This package provides the pipeline infrastructure for course generation:
- pipeline.py (parent module): Main entry points and legacy graph (backward compatible)
- states.py: Extended state types with Question Bank tracking
- module_graph.py: Module-level sub-graph for parallel lessons → sequential tests

Per D-09: Module as sub-graph pattern enables sequential coordination without
breaking existing parallel lesson processing.

Usage:
    from scorm_agents.pipeline import ModuleState, module_graph
    from scorm_agents.pipeline import process_course_with_modules  # From parent module
"""

from __future__ import annotations

from scorm_agents.pipeline.core import (
    process_course_with_modules,
    run_pipeline,
)
from scorm_agents.pipeline.module_graph import (
    build_module_graph,
    distribute_module_lessons,
    generate_module_questions,
    generate_module_test,
    module_graph,
    process_lesson_for_module,
)
from scorm_agents.pipeline.states import (
    LessonInfo,
    LessonState,
    ModuleState,
    PipelineState,
    QuestionBankState,
)

__all__ = [
    # Main entry points (from core.py, formerly pipeline.py)
    "run_pipeline",
    "process_course_with_modules",
    # Module sub-graph components (new in 05-03)
    "ModuleState",
    "LessonInfo",
    "module_graph",
    "build_module_graph",
    "distribute_module_lessons",
    "process_lesson_for_module",
    "generate_module_questions",
    "generate_module_test",
    # Extended states (from states.py)
    "LessonState",
    "PipelineState",
    "QuestionBankState",
]
