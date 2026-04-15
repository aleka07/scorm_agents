"""Pydantic models for bot database entities."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class User(BaseModel):
    """Telegram user record."""

    id: int  # Telegram user_id
    phone: str | None = None
    full_name: str
    language_code: str | None = None
    registered_at: datetime
    free_runs_used: int = 0


class Course(BaseModel):
    """Course generation record."""

    id: int
    user_id: int
    title: str
    status: str = "pending"  # pending | generating | completed | failed
    created_at: datetime
    completed_at: datetime | None = None
    zip_path: str | None = None


class Job(BaseModel):
    """Pipeline job record for the task queue."""

    id: int
    user_id: int
    status: str = "queued"  # queued | processing | completed | failed
    docs_dir: str  # temp path to uploaded files
    title: str | None = None
    zip_path: str | None = None
    error_message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    # Guidance workflow fields
    user_guidance: str | None = None  # Raw guidance text from user
    proposed_structure: str | None = None  # JSON string of CourseStructure
    structure_approved: bool = False  # True if user approved
    structure_iteration: int = 0  # Modification round counter (0-3)
    setup_message_id: int | None = None  # Telegram message_id for setup/progress


class PendingUpload(BaseModel):
    """File uploaded by user, persisted until course creation."""

    id: int
    user_id: int
    file_name: str
    file_path: str
    uploaded_at: datetime


class SyllabusConfig(BaseModel):
    """Per-user syllabus configuration (course duration + section count + language)."""

    id: int
    user_id: int
    course_hours: float = 2.0
    num_sections: int = 3
    language: str = "ru"  # 'ru' or 'kk'
    created_at: datetime


class Conversation(BaseModel):
    """Single conversation message for LLM memory."""

    id: int
    user_id: int
    role: str  # user | assistant | system
    content: str
    created_at: datetime
