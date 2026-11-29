from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    """Application runtime configuration resolved from environment variables."""

    app_name: str = "CarePulse Smart Clinic API"
    version: str = "1.0.0"
    db_path: str = os.getenv("CAREPULSE_DB_PATH", "carepulse.db")
    seed_on_startup: bool = os.getenv("CAREPULSE_SEED", "true").lower() == "true"
