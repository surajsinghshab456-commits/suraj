from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent
PROJECT_ROOT = BASE_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "LoanWise AI"
    ENVIRONMENT: str = "development"
    SECRET_KEY: str = "loanwise-dev-secret-key-change-in-production-9f8e7d6c5b4a"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    ALGORITHM: str = "HS256"

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'loanwise.db').as_posix()}"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    CORS_ORIGIN_REGEX: str = r"https://.*\.vercel\.app"
    AUTO_SEED_ON_EMPTY: bool = True

    ML_MODEL_PATH: str = str(PROJECT_ROOT / "ml" / "models" / "credit_risk_model.joblib")
    ML_METADATA_PATH: str = str(PROJECT_ROOT / "ml" / "evaluation" / "model_metrics.json")

    # Optional SMTP email settings (in-app notifications are always active)
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "noreply@loanwise-ai.edu"

    # Auth rate limiting
    AUTH_RATE_LIMIT_MAX_REQUESTS: int = 20
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = 60

    @property
    def effective_database_url(self) -> str:
        url = (self.DATABASE_URL or "").strip()
        # Normalize Render/Heroku-style PostgreSQL URLs for SQLAlchemy 2.x + psycopg2
        if url.startswith("postgres://"):
            return "postgresql+psycopg2://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg2://" + url[len("postgresql://") :]
        return url

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip().rstrip("/") for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
