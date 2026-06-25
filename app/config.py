from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # مستقیم بهش گفتیم فقط SQLite!
    DATABASE_URL: str = "sqlite+aiosqlite:///./logitrack.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    SECRET_KEY: str = "super-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    APP_NAME: str = "LogiTrack"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    REPORTS_DIR: str = "./reports"

    model_config = SettingsConfigDict(extra="ignore")

@lru_cache()
def get_settings() -> Settings:
    return Settings()

settings = get_settings()