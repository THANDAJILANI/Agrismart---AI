from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    MONGODB_URI: str = ""
    MONGODB_DB_NAME: str = "agrismart_ai"
    JWT_SECRET: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    WEATHER_API_KEY: str = ""
    DATA_GOV_API_KEY: str = ""
    FRONTEND_URL: str = "http://localhost:5173"
    ENVIRONMENT: str = "development"
    MAX_UPLOAD_SIZE_BYTES: int = 8 * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
