"""Configuration using pydantic BaseSettings."""
from pydantic import BaseSettings


class Settings(BaseSettings):
    OPENAI_API_KEY: str | None = None
    MODEL_IDS: str | None = None
    INDEX_PATHS: str | None = None


settings = Settings()
