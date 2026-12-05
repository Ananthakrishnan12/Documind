
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    openai_api_key: str
    openai_model: str = "gpt-4o-mini"

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_database: str = "documind_ai"

    redis_url: str = "redis://localhost:6379/0"
    redis_ttl: int = 3600

    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    celery_task_rate_limit: str = "30/m"

    max_file_size_mb: int = 20
    max_batch_size: int = 50
    rate_limit_single: str = "30/minute"
    rate_limit_batch: str = "5/minute"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
