"""Bot-specific configuration extending the base Settings pattern (ADR-009)."""

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class BotSettings(BaseSettings):
    """Telegram bot settings loaded from environment / .env file.

    All settings use the SCORM_TELEGRAM_ prefix,
    e.g. SCORM_TELEGRAM_BOT_TOKEN.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="SCORM_TELEGRAM_",
        case_sensitive=False,
        extra="ignore",
    )

    # Bot token from @BotFather
    bot_token: str = ""

    # Telegram user IDs allowed to use admin commands (comma-separated)
    admin_ids: list[int] = []

    @field_validator("admin_ids", mode="before")
    @classmethod
    def _parse_admin_ids(cls, v: object) -> list[int]:
        if isinstance(v, str):
            return [int(x.strip()) for x in v.split(",") if x.strip()]
        return v  # type: ignore[return-value]

    # Path for the SQLite database
    db_path: str = "./data/bot.db"

    # Number of free pipeline runs per user
    max_free_runs: int = 1

    # LLM connection for conversational agent
    llm_base_url: str = "http://192.168.8.7:8000/v1"
    llm_model: str = "/root/.cache/huggingface/hub/Qwen3.5-122B-A10B-NVFP4"
    llm_timeout: float = 120.0  # shorter than pipeline — chat should be snappy

    # Conversation tuning
    conversation_history_limit: int = 20  # last N messages for context
    stream_edit_interval: float = 1.5  # seconds between Telegram message edits

    # Queue / upload settings
    queue_workers: int = 1  # concurrent pipeline jobs (keep at 1 to prevent vLLM collapse)
    upload_dir: str = "./data/uploads"  # temp storage for uploaded documents


def get_bot_settings() -> BotSettings:
    """Create and return a BotSettings instance."""
    return BotSettings()
