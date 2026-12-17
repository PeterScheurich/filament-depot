"""Application configuration, read from environment variables.

Settings an installation typically wants to change live in
a `.env` file or in the docker-compose environment (E-38), not in code.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Runtime configuration for one installation."""

    data_dir: Path
    database_path: Path

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.database_path}"


def load_settings() -> Settings:
    data_dir = Path(os.environ.get("FILAMENT_DATA_DIR", "./data")).resolve()
    data_dir.mkdir(parents=True, exist_ok=True)
    database_path = data_dir / "filament.db"
    return Settings(data_dir=data_dir, database_path=database_path)


settings = load_settings()
