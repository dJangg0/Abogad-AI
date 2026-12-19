from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Environment variables win, then backend/.env, then the repo-root .env that `make setup` creates.
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5442/abogad_ai"

    embedding_provider: Literal["local_bge_m3"] = "local_bge_m3"
    embedding_device: str = ""  # blank = auto (mps / cuda / cpu)

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    cors_origins: str = "http://localhost:5180,http://localhost:5173"


@lru_cache
def get_settings() -> Settings:
    return Settings()
