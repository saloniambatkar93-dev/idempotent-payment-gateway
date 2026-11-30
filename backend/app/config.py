"""Application settings, read from environment variables (see .env.example)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str
    REDIS_URL: str = "redis://localhost:6379/0"
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    # Idempotency / simulation knobs
    IDEMPOTENCY_CACHE_TTL_SECONDS: int = 86400
    PROCESSING_DELAY_SECONDS: float = 1.0   # fake "bank" latency
    SIMULATED_FAILURE_RATE: float = 0.0     # 0.0-1.0 random failures

    # Optional admin account created at startup
    ADMIN_EMAIL: str = ""
    ADMIN_PASSWORD: str = ""


settings = Settings()
