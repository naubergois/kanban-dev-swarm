from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    deepseek_api_key: str = ""
    llm_model: str = "deepseek-chat"

    kanban_file: Path = Path("./kanban.yaml")
    workspace_dir: Path = Path("./workspace")
    chroma_dir: Path = Path("./data/chroma")

    ruflo_mcp_url: str = ""
    ruflo_enabled: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
