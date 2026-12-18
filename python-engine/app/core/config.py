from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
import os


class Settings(BaseSettings):
    app_name: str = "Dynamic OMR Evaluation System"
    app_version: str = "0.1.0"
    env: str = "development"
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    app_token: str = ""
    data_dir: str = ""

    model_config = SettingsConfigDict(env_prefix="OMR_", case_sensitive=False)

    @property
    def resolved_data_dir(self) -> Path:
        base = self.data_dir or str(Path(os.environ.get("LOCALAPPDATA", Path.home())) / "OMREvaluation")
        p = Path(base)
        for sub in ["database", "Exams", "Backups", "Logs", "Temp", "Config"]:
            (p / sub).mkdir(parents=True, exist_ok=True)
        return p

    @property
    def database_path(self) -> Path:
        return self.resolved_data_dir / "database" / "omr.db"

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.database_path.as_posix()}"


settings = Settings()
