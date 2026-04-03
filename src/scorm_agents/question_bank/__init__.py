"""Question Bank package exports."""

from __future__ import annotations

from scorm_agents.question_bank.db import (
    delete_question,
    get_db_path,
    get_matching_pairs,
    get_mcq_options,
    get_question_count_by_lesson,
    get_question_count_by_module,
    get_questions_by_lesson,
    get_questions_by_module,
    increment_usage_counter,
    init_db,
    save_mcq_options,
    save_matching_pairs,
    save_question,
)
from scorm_agents.question_bank.migrations import MIGRATIONS, run_migrations
from scorm_agents.question_bank.schema import (
    Difficulty,
    MCQOption,
    MatchingPair,
    Question,
    QuestionType,
)
from scorm_agents.question_bank.selection import (
    calculate_final_test_quotas,
    deduplicate_exact,
    get_seed,
    select_final_questions,
    select_module_questions,
    stratified_select,
)

__all__ = [
    # Schema
    "Question",
    "MCQOption",
    "MatchingPair",
    "QuestionType",
    "Difficulty",
    # Database
    "init_db",
    "get_db_path",
    "save_question",
    "save_mcq_options",
    "save_matching_pairs",
    "get_questions_by_lesson",
    "get_questions_by_module",
    "get_mcq_options",
    "get_matching_pairs",
    "increment_usage_counter",
    "delete_question",
    "get_question_count_by_lesson",
    "get_question_count_by_module",
    # Migrations
    "run_migrations",
    "MIGRATIONS",
    # Selection
    "stratified_select",
    "deduplicate_exact",
    "get_seed",
    "calculate_final_test_quotas",
    "select_module_questions",
    "select_final_questions",
]
