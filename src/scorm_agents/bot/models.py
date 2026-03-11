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


class Conversation(BaseModel):
    """Single conversation message for LLM memory."""

    id: int
    user_id: int
    role: str  # user | assistant | system
    content: str
    created_at: datetime
