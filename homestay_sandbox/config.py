from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    app_name: str = "Homestay Support Sandbox"
    database_path: str = os.getenv("SANDBOX_DB_PATH", "homestay_sandbox.db")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-5-mini")
    slack_bot_token: str = os.getenv("SLACK_BOT_TOKEN", "")
    slack_signing_secret: str = os.getenv("SLACK_SIGNING_SECRET", "")


def get_settings() -> Settings:
    return Settings()
