"""Application settings, read from environment variables."""

from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


def read_secret(path: Path) -> SecretStr:
    """Read one secret from a file, such as /run/secrets/<name>."""
    return SecretStr(path.read_text(encoding="utf-8").strip())


class Settings(BaseSettings):
    """Settings for the API. Each field reads the env var APP_<FIELD_NAME>."""

    model_config = SettingsConfigDict(env_prefix="APP_", extra="ignore")

    app_name: str = "todo-api"
    shows_api_docs: bool = False
    database_host: str = "db"
    database_port: int = 5432
    database_name: str = "todo"
    database_user: str = "todo"
    database_password_file: Path = Path("/run/secrets/db_password")
