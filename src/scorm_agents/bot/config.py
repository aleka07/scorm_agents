"""Bot-specific configuration extending the base Settings pattern (ADR-009)."""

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
    )

    # Bot token from @BotFather
    bot_token: str = ""

    # Telegram user IDs allowed to use admin commands (comma-separated)
    admin_ids: list[int] = []

    # Path for the SQLite database
    db_path: str = "./data/bot.db"

    # Number of free pipeline runs per user
    max_free_runs: int = 1


def get_bot_settings() -> BotSettings:
    """Create and return a BotSettings instance."""
    return BotSettings()
