from functools import lru_cache
from pathlib import Path

from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

# Find the directory where this config file lives
_config_dir = Path(__file__).parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_config_dir / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM Configuration
    qwen_api_key: str = Field(alias="QWEN_API_KEY")
    qwen_base_url: str = Field(alias="QWEN_BASE_URL")
    qwen_model_flash: str = Field(default="qwen3.5-flash", alias="QWEN_MODEL_FLASH")

    # Flow 4 Service URL (for Flow 2/3 to call)
    flow4_service_url: str = Field(
        default="http://localhost:7999/api/flows/avatar",
        alias="FLOW4_SERVICE_URL"
    )

    # CRM API base URL (used by Flow 2 to search products via pgvector)
    crm_api_url: str = Field(
        default="http://localhost:3001",
        alias="CRM_API_URL",
    )

    # LangSmith Observability
    langsmith_tracing: bool = Field(default=False, alias="LANGSMITH_TRACING")
    langsmith_api_key: str = Field(alias="LANGSMITH_API_KEY")
    langsmith_project: str = Field(alias="LANGSMITH_PROJECT")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    try:
        return Settings() #type: ignore
    except ValidationError as exc:
        message = f"Invalid environment configuration: {exc}"
        raise RuntimeError(message) from exc
