from pathlib import Path
from pydantic_settings import BaseSettings

# 项目根目录 (session-tracker/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent


class Settings(BaseSettings):
    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = ""
    db_name: str = "session_tracker"

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    debug: bool = False

    cors_origins: list[str] = ["http://localhost:5173"]

    class Config:
        env_file = str(PROJECT_ROOT / ".env")
        env_file_encoding = "utf-8"


settings = Settings()
