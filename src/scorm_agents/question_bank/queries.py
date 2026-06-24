"""SQL query constants for Question Bank database operations."""

from __future__ import annotations

# ── Schema Creation SQL ───────────────────────────────────────────────

# Schema statements in proper execution order (tables first, then indexes, then inserts)
SCHEMA_STATEMENTS = [
    # Main questions table with all QBANK-03 metadata
    """
    CREATE TABLE IF NOT EXISTS questions (
        question_id       TEXT PRIMARY KEY,
        lesson_id         TEXT NOT NULL,
        module_id         TEXT NOT NULL,
        course_id         TEXT NOT NULL,
        question_type     TEXT NOT NULL CHECK (question_type IN ('mcq', 'true_false', 'matching')),
        difficulty        TEXT NOT NULL CHECK (difficulty IN ('easy', 'medium', 'hard')),
        quality_score     REAL NOT NULL CHECK (quality_score >= 0 AND quality_score <= 5),
        question_text     TEXT NOT NULL,
        correct_answer    TEXT NOT NULL,
        created_at        TEXT NOT NULL,
        used_in_tests     INTEGER NOT NULL DEFAULT 0,
        generation_pass   INTEGER NOT NULL DEFAULT 1 CHECK (generation_pass IN (1, 2, 3))
    )
    """,
    # MCQ options table (child of questions)
    """
    CREATE TABLE IF NOT EXISTS mcq_options (
        option_id         TEXT PRIMARY KEY,
        question_id       TEXT NOT NULL REFERENCES questions(question_id) ON DELETE CASCADE,
        option_text       TEXT NOT NULL,
        is_correct        INTEGER NOT NULL DEFAULT 0,
        display_order     INTEGER NOT NULL DEFAULT 0
    )
    """,
    # Matching pairs table (child of questions)
    """
    CREATE TABLE IF NOT EXISTS matching_pairs (
        pair_id           TEXT PRIMARY KEY,
        question_id       TEXT NOT NULL REFERENCES questions(question_id) ON DELETE CASCADE,
        left_text         TEXT NOT NULL,
        right_text        TEXT NOT NULL,
        display_order     INTEGER NOT NULL DEFAULT 0
    )
    """,
    # schema_version table for migration tracking
    """
    CREATE TABLE IF NOT EXISTS schema_version (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        version INTEGER NOT NULL DEFAULT 0
    )
    """,
    # Indexes per D-02
    "CREATE INDEX IF NOT EXISTS idx_questions_lesson ON questions(lesson_id)",
    "CREATE INDEX IF NOT EXISTS idx_questions_module ON questions(module_id)",
    "CREATE INDEX IF NOT EXISTS idx_questions_type ON questions(question_type)",
    "CREATE INDEX IF NOT EXISTS idx_questions_difficulty ON questions(difficulty)",
    "CREATE INDEX IF NOT EXISTS idx_questions_module_type ON questions(module_id, question_type)",
    "CREATE INDEX IF NOT EXISTS idx_mcq_options_question ON mcq_options(question_id)",
    "CREATE INDEX IF NOT EXISTS idx_matching_pairs_question ON matching_pairs(question_id)",
    # Insert initial version row (no dependencies on other tables)
    "INSERT OR IGNORE INTO schema_version (id, version) VALUES (1, 0)",
]

# Keep SCHEMA_SQL for backward compatibility and executescript usage
SCHEMA_SQL = ";".join(SCHEMA_STATEMENTS) + ";"

# ── Query Templates ─────────────────────────────────────────────────

# Questions table queries
INSERT_QUESTION = """
    INSERT INTO questions (
        question_id, lesson_id, module_id, course_id, question_type,
        difficulty, quality_score, question_text, correct_answer,
        created_at, used_in_tests, generation_pass, language
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""

SELECT_QUESTION_BY_ID = """
    SELECT * FROM questions WHERE question_id = ?
"""

SELECT_QUESTIONS_BY_LESSON = """
    SELECT * FROM questions WHERE lesson_id = ? ORDER BY created_at DESC
"""

SELECT_QUESTIONS_BY_MODULE = """
    SELECT * FROM questions WHERE module_id = ? ORDER BY created_at DESC
"""

SELECT_QUESTIONS_BY_MODULE_LANG = """
    SELECT * FROM questions WHERE module_id = ? AND language = ? ORDER BY created_at DESC
"""

SELECT_QUESTIONS_BY_MODULE_TYPE = """
    SELECT * FROM questions WHERE module_id = ? AND question_type = ? ORDER BY created_at DESC
"""

SELECT_QUESTIONS_BY_MODULE_TYPE_LANG = """
    SELECT * FROM questions WHERE module_id = ? AND question_type = ? AND language = ? ORDER BY created_at DESC
"""

# Course-scoped variants. The question bank is a single persistent DB shared
# across jobs, and module_id is generic ("module_0", ...) and reused by every
# course — so test selection MUST also filter by course_id to avoid pulling in
# questions that belong to a different course.
SELECT_QUESTIONS_BY_MODULE_COURSE = """
    SELECT * FROM questions WHERE module_id = ? AND course_id = ? ORDER BY created_at DESC
"""

SELECT_QUESTIONS_BY_MODULE_COURSE_LANG = """
    SELECT * FROM questions WHERE module_id = ? AND course_id = ? AND language = ? ORDER BY created_at DESC
"""

SELECT_QUESTIONS_BY_MODULE_COURSE_TYPE = """
    SELECT * FROM questions WHERE module_id = ? AND course_id = ? AND question_type = ? ORDER BY created_at DESC
"""

SELECT_QUESTIONS_BY_MODULE_COURSE_TYPE_LANG = """
    SELECT * FROM questions WHERE module_id = ? AND course_id = ? AND question_type = ? AND language = ? ORDER BY created_at DESC
"""

UPDATE_QUESTION_USAGE = """
    UPDATE questions SET used_in_tests = used_in_tests + 1 WHERE question_id = ?
"""

DELETE_QUESTION = """
    DELETE FROM questions WHERE question_id = ?
"""

# MCQ options table queries
INSERT_MCQ_OPTION = """
    INSERT INTO mcq_options (option_id, question_id, option_text, is_correct, display_order)
    VALUES (?, ?, ?, ?, ?)
"""

SELECT_MCQ_OPTIONS_BY_QUESTION = """
    SELECT * FROM mcq_options WHERE question_id = ? ORDER BY display_order
"""

DELETE_MCQ_OPTIONS_BY_QUESTION = """
    DELETE FROM mcq_options WHERE question_id = ?
"""

# Matching pairs table queries
INSERT_MATCHING_PAIR = """
    INSERT INTO matching_pairs (pair_id, question_id, left_text, right_text, display_order)
    VALUES (?, ?, ?, ?, ?)
"""

SELECT_MATCHING_PAIRS_BY_QUESTION = """
    SELECT * FROM matching_pairs WHERE question_id = ? ORDER BY display_order
"""

DELETE_MATCHING_PAIRS_BY_QUESTION = """
    DELETE FROM matching_pairs WHERE question_id = ?
"""

# Schema version queries
GET_SCHEMA_VERSION = """
    SELECT version FROM schema_version WHERE id = 1
"""

SET_SCHEMA_VERSION = """
    INSERT INTO schema_version (id, version) VALUES (1, ?)
    ON CONFLICT(id) DO UPDATE SET version = ?
"""

CHECK_SCHEMA_VERSION_TABLE = """
    SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'
"""

# Statistics and utility queries
COUNT_QUESTIONS_BY_LESSON = """
    SELECT COUNT(*) FROM questions WHERE lesson_id = ?
"""

COUNT_QUESTIONS_BY_MODULE = """
    SELECT COUNT(*) FROM questions WHERE module_id = ?
"""

COUNT_QUESTIONS_BY_MODULE_TYPE = """
    SELECT COUNT(*) FROM questions WHERE module_id = ? AND question_type = ?
"""
